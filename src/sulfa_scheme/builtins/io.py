from . import builtin_proc
from ..exception import TypeMismatch
from ..datatypes import DataType, scheme_evaluate_seq, scheme_apply, scheme_render, scheme_display, Unspecified
from ..datatypes.boolean import Boolean
from ..datatypes.io import InputPort, OutputPort, EofObject
from ..datatypes.text import Character, String
from ..reader import read_one, read_all
from ..streams import StdInputStream, StdOutputStream, FileInputStream, FileOutputStream
from ..environment import Environment


_current_input: InputPort = InputPort(StdInputStream())
_current_output: OutputPort = OutputPort(StdOutputStream())


@builtin_proc("input-port?", 1, 1)
def _builtin_is_input_port(env, op) -> Boolean:
    return Boolean(isinstance(op, InputPort))

@builtin_proc("output-port?", 1, 1)
def _builtin_is_output_port(env, op) -> Boolean:
    return Boolean(isinstance(op, OutputPort))

@builtin_proc("current-input-port", 0, 0)
def _builtin_current_input(env) -> InputPort:
    return _current_input

@builtin_proc("current-output-port", 0, 0)
def _builtin_current_output(env) -> OutputPort:
    return _current_output

@builtin_proc("read", 0, 1)
def _builtin_read(env, port=None) -> DataType:
    if port is None:
        port = _current_input
    return read_one(InputPort.ensure_input(port).stream)

@builtin_proc("read-char", 0, 1)
def _builtin_read_char(env, port=None) -> Character | EofObject:
    if port is None:
        port = _current_input
    res = InputPort.ensure_input(port).stream.read_char()
    if res is None:
        return EofObject()
    return Character(res)

@builtin_proc("peek-char", 0, 1)
def _builtin_peek_char(env, port=None) -> Character | EofObject:
    if port is None:
        port = _current_input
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
        port = _current_input
    return Boolean(InputPort.ensure_input(port).stream.ready())

@builtin_proc("write", 1, 2)
def _builtin_write(env, obj, port=None) -> Unspecified:
    if port is None:
        port = _current_output
    OutputPort.ensure_output(port).stream.write_str(scheme_render(obj))
    return Unspecified()

@builtin_proc("write-char", 1, 2)
def _builtin_write_char(env, char, port=None) -> Unspecified:
    if port is None:
        port = _current_output
    OutputPort.ensure_output(port).stream.write_str(Character.ensure_char(char).val)
    return Unspecified()

@builtin_proc("display", 1, 2)
def _builtin_display(env, obj, port=None) -> Unspecified:
    if port is None:
        port = _current_output
    OutputPort.ensure_output(port).stream.write_str(scheme_display(obj))
    return Unspecified()

@builtin_proc("newline", 0, 1)
def _builtin_newline(env, port=None) -> Unspecified:
    if port is None:
        port = _current_output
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
    try:
        port = InputPort.ensure_input(port)
    except TypeMismatch:
        raise TypeMismatch("file input port", port)
    if not isinstance(port.stream, FileInputStream):
        raise TypeMismatch("file input port", port)
    port.stream.close()
    return Unspecified()

@builtin_proc("close-output-port", 1, 1)
def _builtin_close_output_port(env, port) -> Unspecified:
    try:
        port = OutputPort.ensure_output(port)
    except TypeMismatch:
        raise TypeMismatch("file output port", port)
    if not isinstance(port.stream, FileOutputStream):
        raise TypeMismatch("file output port", port)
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
    global _current_input
    old = _current_input
    port = _builtin_open_input_file(env, filename)
    _current_input = port
    try:
        return scheme_apply(env, thunk, [])
    finally:
        _current_input = old
        port.stream.close()

@builtin_proc("with-output-to-file", 2, 2)
def _builtin_with_output_to_file(env, filename, thunk) -> DataType:
    global _current_output
    old = _current_output
    port = _builtin_open_output_file(env, filename)
    _current_output = port
    try:
        return scheme_apply(env, thunk, [])
    finally:
        _current_output = old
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
    scheme_evaluate_seq(target_env, exprs)
    return Unspecified()
