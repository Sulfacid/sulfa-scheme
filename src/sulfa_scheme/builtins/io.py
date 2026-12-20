from . import builtin_proc
from ..datatypes import DataType, Unspecified
from ..evaluator import scheme_evaluate_seq, scheme_apply, scheme_render, scheme_display, trampoline
from ..datatypes.boolean import Boolean
from ..datatypes.io import InputPort, OutputPort, EofObject
from ..datatypes.text import Character, String
from ..reader import read_one, read_all
from ..streams import StdInputStream, StdOutputStream, FileInputStream, FileOutputStream
from ..environment import Environment


from contextvars import ContextVar
from contextlib import contextmanager


_default_input = InputPort(StdInputStream())
_default_output = OutputPort(StdOutputStream())

_current_input: ContextVar[InputPort] = ContextVar("current_input", default=_default_input)
_current_output: ContextVar[OutputPort] = ContextVar("current_output", default=_default_output)

def current_input() -> InputPort:
    return _current_input.get()

def current_output() -> OutputPort:
    return _current_output.get()

def write_current_output(text: str) -> None:
    current_output().stream.write_str(text)

@contextmanager
def use_ports(input_port=None, output_port=None):
    tokens = []
    if input_port is not None:
        tokens.append((_current_input, _current_input.set(input_port)))
    if output_port is not None:
        tokens.append((_current_output, _current_output.set(output_port)))
    try:
        yield
    finally:
        for var, token in reversed(tokens):
            var.reset(token)


@builtin_proc("input-port?", 1, 1)
def _builtin_is_input_port(env, op) -> Boolean:
    return Boolean(isinstance(op, InputPort))

@builtin_proc("output-port?", 1, 1)
def _builtin_is_output_port(env, op) -> Boolean:
    return Boolean(isinstance(op, OutputPort))

@builtin_proc("current-input-port", 0, 0)
def _builtin_current_input(env) -> InputPort:
    return current_input()

@builtin_proc("current-output-port", 0, 0)
def _builtin_current_output(env) -> OutputPort:
    return current_output()

@builtin_proc("read", 0, 1)
def _builtin_read(env, port=None) -> DataType:
    if port is None:
        port = current_input()
    return read_one(InputPort.ensure_input(port).stream)

@builtin_proc("read-char", 0, 1)
def _builtin_read_char(env, port=None) -> Character | EofObject:
    if port is None:
        port = current_input()
    res = InputPort.ensure_input(port).stream.read_char()
    if res is None:
        return EofObject()
    return Character(res)

@builtin_proc("peek-char", 0, 1)
def _builtin_peek_char(env, port=None) -> Character | EofObject:
    if port is None:
        port = current_input()
    res = InputPort.ensure_input(port).stream.peek_char()
    if res is None:
        return EofObject()
    return Character(res)

@builtin_proc("eof-object?", 1, 1)
def _builtin_is_eof(env, op) -> Boolean:
    return Boolean(isinstance(op, EofObject))

@builtin_proc("char-ready?", 0, 1)
def _builtin_is_char_ready(env, port=None) -> Boolean:
    if port is None:
        port = current_input()
    return Boolean(InputPort.ensure_input(port).stream.ready())

@builtin_proc("write", 1, 2)
def _builtin_write(env, obj, port=None) -> Unspecified:
    if port is None:
        port = current_output()
    OutputPort.ensure_output(port).stream.write_str(scheme_render(obj))
    return Unspecified()

@builtin_proc("write-char", 1, 2)
def _builtin_write_char(env, char, port=None) -> Unspecified:
    if port is None:
        port = current_output()
    OutputPort.ensure_output(port).stream.write_str(Character.ensure_char(char).val)
    return Unspecified()

@builtin_proc("display", 1, 2)
def _builtin_display(env, obj, port=None) -> Unspecified:
    if port is None:
        port = current_output()
    OutputPort.ensure_output(port).stream.write_str(scheme_display(obj))
    return Unspecified()

@builtin_proc("newline", 0, 1)
def _builtin_newline(env, port=None) -> Unspecified:
    if port is None:
        port = current_output()
    OutputPort.ensure_output(port).stream.write_str("\n")
    return Unspecified()

@builtin_proc("open-input-file", 1, 1)
def _builtin_open_input_file(env, filename) -> InputPort:
    return InputPort(FileInputStream(String.ensure_string(filename).content()))

@builtin_proc("open-output-file", 1, 1)
def _builtin_open_output_file(env, filename) -> OutputPort:
    return OutputPort(FileOutputStream(String.ensure_string(filename).content()))

@builtin_proc("close-input-port", 1, 1)
def _builtin_close_input_port(env, port) -> Unspecified:
    port = InputPort.ensure_file_input(port)
    port.stream.close()
    return Unspecified()

@builtin_proc("close-output-port", 1, 1)
def _builtin_close_output_port(env, port) -> Unspecified:
    port = OutputPort.ensure_file_output(port)
    port.stream.close()
    return Unspecified()

@builtin_proc("call-with-input-file", 2, 2)
def _builtin_call_with_input_file(env, filename, proc) -> DataType:
    port = _builtin_open_input_file(env, filename)
    try:
        res = scheme_apply(env, proc, [port])
        return res
    finally:
        port.stream.close()

@builtin_proc("call-with-output-file", 2, 2)
def _builtin_call_with_output_file(env, filename, proc) -> DataType:
    port = _builtin_open_output_file(env, filename)
    try:
        res = scheme_apply(env, proc, [port])
        return res
    finally:
        port.stream.close()

@builtin_proc("with-input-from-file", 2, 2)
def _builtin_with_input_from_file(env, filename, thunk) -> DataType:
    port = _builtin_open_input_file(env, filename)
    token = _current_input.set(port)
    try:
        return scheme_apply(env, thunk, [])
    finally:
        _current_input.reset(token)
        port.stream.close()

@builtin_proc("with-output-to-file", 2, 2)
def _builtin_with_output_to_file(env, filename, thunk) -> DataType:
    port = _builtin_open_output_file(env, filename)
    token = _current_output.set(port)
    try:
        return scheme_apply(env, thunk, [])
    finally:
        _current_output.reset(token)
        port.stream.close()

def _root_env(env: Environment) -> Environment:
    while env.parent is not None:
        env = env.parent
    return env

@builtin_proc("load", 1, 1)
def _builtin_load(env, filename) -> Unspecified:
    stream = FileInputStream(String.ensure_string(filename).content())
    try:
        exprs = read_all(stream)
    finally:
        stream.close()
    target_env = _root_env(env)
    trampoline(scheme_evaluate_seq(target_env, exprs, Unspecified()))
    return Unspecified()
