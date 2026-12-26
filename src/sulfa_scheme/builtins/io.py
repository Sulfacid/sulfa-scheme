from . import builtin_proc
from ..datatypes import DataType, Unspecified
from ..datatypes.invokable import NativeProcedure
from ..evaluator.core import make_seq_transition, Transition, ApplyCtrl, start_dynamic_wind
from ..datatypes.boolean import Boolean
from ..datatypes.io import InputPort, OutputPort, EofObject
from ..datatypes.text import Character, String
from ..reader import read_one, read_all
from ..streams import FileInputStream, FileOutputStream
from ..environment import Environment
from ..io_context import (
    current_input, current_output,
    get_current_input, set_current_input,
    get_current_output, set_current_output,
)



@builtin_proc("input-port?", 1, 1, display_params=("obj",), doc=
    "Return `#t` if `obj` is an input port, otherwise return `#f`.")
def _builtin_is_input_port(env, op) -> Boolean:
    return Boolean(isinstance(op, InputPort))

@builtin_proc("output-port?", 1, 1, display_params=("obj",), doc=
    "Return `#t` if `obj` is an output port, otherwise return `#f`.")
def _builtin_is_output_port(env, op) -> Boolean:
    return Boolean(isinstance(op, OutputPort))

@builtin_proc("current-input-port", 0, 0, display_params=(), doc=
    "Return the current default input port.")
def _builtin_current_input(env) -> InputPort:
    return current_input()

@builtin_proc("current-output-port", 0, 0, display_params=(), doc=
    "Return the current default output port.")
def _builtin_current_output(env) -> OutputPort:
    return current_output()

@builtin_proc("read", 0, 1, display_params=("[port]",), doc=
    "Read the next datum from `port` and return it.\n"
    "If `port` is omitted, use the current input port.\n"
    "Return the end-of-file object if the port is at end of file.")
def _builtin_read(env, port=None) -> DataType:
    if port is None:
        port = current_input()
    return read_one(InputPort.ensure_input(port).stream)

@builtin_proc("read-char", 0, 1, display_params=("[port]",), doc=
    "Read and return the next character from `port`.\n"
    "If `port` is omitted, use the current input port.\n"
    "Return the end-of-file object if the port is at end of file.")
def _builtin_read_char(env, port=None) -> Character | EofObject:
    if port is None:
        port = current_input()
    res = InputPort.ensure_input(port).stream.read_char()
    if res is None:
        return EofObject()
    return Character(res)

@builtin_proc("peek-char", 0, 1, display_params=("[port]",), doc=
    "Return the next character from `port` without consuming it.\n"
    "If `port` is omitted, use the current input port.\n"
    "Return the end-of-file object if the port is at end of file.")
def _builtin_peek_char(env, port=None) -> Character | EofObject:
    if port is None:
        port = current_input()
    res = InputPort.ensure_input(port).stream.peek_char()
    if res is None:
        return EofObject()
    return Character(res)

@builtin_proc("eof-object?", 1, 1, display_params=("obj",), doc=
    "Return `#t` if `obj` is the end-of-file object, otherwise return `#f`.")
def _builtin_is_eof(env, op) -> Boolean:
    return Boolean(isinstance(op, EofObject))

@builtin_proc("char-ready?", 0, 1, display_params=("[port]",), doc=
    "Return `#t` if a character is ready to be read from `port`, otherwise return `#f`.\n"
    "If `port` is omitted, use the current input port.\n"
    "If the port is at end of file, return `#t`.")
def _builtin_is_char_ready(env, port=None) -> Boolean:
    if port is None:
        port = current_input()
    return Boolean(InputPort.ensure_input(port).stream.ready())

@builtin_proc("write", 1, 2, display_params=("obj", "[port]"), doc=
    "Write a representation of `obj` to `port` that can be read back as an `equal?` object.\n"
    "Strings are written in double quotes and characters in `#\\` notation.\n"
    "If `port` is omitted, use the current output port.\n"
    "Returns an unspecified value.")
def _builtin_write(env, obj, port=None) -> Unspecified:
    if port is None:
        port = current_output()
    OutputPort.ensure_output(port).stream.write_str(obj.render())
    return Unspecified()

@builtin_proc("write-char", 1, 2, display_params=("char", "[port]"), doc=
    "Write `char` to `port`.\n"
    "If `port` is omitted, use the current output port.\n"
    "Returns an unspecified value.")
def _builtin_write_char(env, char, port=None) -> Unspecified:
    if port is None:
        port = current_output()
    OutputPort.ensure_output(port).stream.write_str(Character.ensure_char(char).val)
    return Unspecified()

@builtin_proc("display", 1, 2, display_params=("obj", "[port]"), doc=
    "Write a representation of `obj` to `port` for human readers.\n"
    "Strings are written without double quotes, and characters are written as themselves.\n"
    "If `port` is omitted, use the current output port.\n"
    "Returns an unspecified value.")
def _builtin_display(env, obj, port=None) -> Unspecified:
    if port is None:
        port = current_output()
    OutputPort.ensure_output(port).stream.write_str(obj.display())
    return Unspecified()

@builtin_proc("newline", 0, 1, display_params=("[port]",), doc=
    "Write a newline character to `port`.\n"
    "If `port` is omitted, use the current output port.\n"
    "Returns an unspecified value.")
def _builtin_newline(env, port=None) -> Unspecified:
    if port is None:
        port = current_output()
    OutputPort.ensure_output(port).stream.write_str("\n")
    return Unspecified()

@builtin_proc("open-input-file", 1, 1, display_params=("filename",), doc=
    "Open the file named by `filename` for reading and return an input port.\n"
    "It is an error if the file cannot be opened.")
def _builtin_open_input_file(env, filename) -> InputPort:
    return InputPort(FileInputStream(String.ensure_string(filename).content()))

@builtin_proc("open-output-file", 1, 1, display_params=("filename",), doc=
    "Open the file named by `filename` for writing and return an output port.\n"
    "It is an error if the file cannot be opened.")
def _builtin_open_output_file(env, filename) -> OutputPort:
    return OutputPort(FileOutputStream(String.ensure_string(filename).content()))

@builtin_proc("close-input-port", 1, 1, display_params=("port",), doc=
    "Close the file input port `port`.\n"
    "It is an error if `port` is not a file input port.\n"
    "Returns an unspecified value.")
def _builtin_close_input_port(env, port) -> Unspecified:
    port = InputPort.ensure_file_input(port)
    port.stream.close()
    return Unspecified()

@builtin_proc("close-output-port", 1, 1, display_params=("port",), doc=
    "Close the file output port `port`.\n"
    "It is an error if `port` is not a file output port.\n"
    "Returns an unspecified value.")
def _builtin_close_output_port(env, port) -> Unspecified:
    port = OutputPort.ensure_file_output(port)
    port.stream.close()
    return Unspecified()


def _noop(env) -> Unspecified:
    return Unspecified()


def _close_port(port: InputPort | OutputPort) -> Unspecified:
    port.stream.close()
    return Unspecified()


@builtin_proc("call-with-input-file", 2, 2, returns_transition=True, display_params=("filename", "proc"), doc=
    "Open the file named by `filename` for reading,\n"
    "and call `proc` with the resulting input port as its argument.\n"
    "The port is closed when the call returns or escapes.\n"
    "Return the value returned by `proc`.")
def _builtin_call_with_input_file(env, filename, proc) -> Transition:
    port = _builtin_open_input_file(env, filename)
    return start_dynamic_wind(
        env,
        NativeProcedure("call-with-input-file-before", _noop),
        ApplyCtrl(env, proc, (port, )),
        NativeProcedure("call-with-input-file-after", lambda _env: _close_port(port)),
    )

@builtin_proc("call-with-output-file", 2, 2, returns_transition=True, display_params=("filename", "proc"), doc=
    "Open the file named by `filename` for writing,\n"
    "and call `proc` with the resulting output port as its argument.\n"
    "The port is closed when the call returns or escapes.\n"
    "Return the value returned by `proc`.")
def _builtin_call_with_output_file(env, filename, proc) -> Transition:
    port = _builtin_open_output_file(env, filename)
    return start_dynamic_wind(
        env,
        NativeProcedure("call-with-output-file-before", _noop),
        ApplyCtrl(env, proc, (port, )),
        NativeProcedure("call-with-output-file-after", lambda _env: _close_port(port)),
    )

@builtin_proc("with-input-from-file", 2, 2, returns_transition=True, display_params=("filename", "thunk"), doc=
    "Open the file named by `filename` for reading and call `thunk` with no arguments.\n"
    "During the call, the current input port is set to the opened port.\n"
    "When the call returns or escapes, the previous input port is restored and the opened port is closed.\n"
    "Return the value returned by `thunk`.")
def _builtin_with_input_from_file(env, filename, thunk) -> Transition:
    port = _builtin_open_input_file(env, filename)
    saved_input: list[InputPort | None] = [None]

    def before(_env) -> Unspecified:
        saved_input[0] = get_current_input()
        set_current_input(port)
        return Unspecified()

    def after(_env) -> Unspecified:
        set_current_input(saved_input[0])
        return _close_port(port)

    return start_dynamic_wind(
        env,
        NativeProcedure("with-input-from-file-before", before),
        ApplyCtrl(env, thunk, ()),
        NativeProcedure("with-input-from-file-after", after),
    )

@builtin_proc("with-output-to-file", 2, 2, returns_transition=True, display_params=("filename", "thunk"), doc=
    "Open the file named by `filename` for writing and call `thunk` with no arguments.\n"
    "During the call, the current output port is set to the opened port.\n"
    "When the call returns or escapes,\n"
    "the previous output port is restored and the opened port is closed.\n"
    "Return the value returned by `thunk`.")
def _builtin_with_output_to_file(env, filename, thunk) -> Transition:
    port = _builtin_open_output_file(env, filename)
    saved_output: list[OutputPort | None] = [None]

    def before(_env) -> Unspecified:
        saved_output[0] = get_current_output()
        set_current_output(port)
        return Unspecified()

    def after(_env) -> Unspecified:
        set_current_output(saved_output[0])
        return _close_port(port)

    return start_dynamic_wind(
        env,
        NativeProcedure("with-output-to-file-before", before),
        ApplyCtrl(env, thunk, ()),
        NativeProcedure("with-output-to-file-after", after),
    )

@builtin_proc("load", 1, 1, returns_transition=True, display_params=("filename",), doc=
    "Read and evaluate the expressions in the file named by `filename` in the top-level environment.\n"
    "Returns an unspecified value.")
def _builtin_load(env: Environment, filename) -> Transition:
    stream = FileInputStream(String.ensure_string(filename).content())
    try:
        exprs = read_all(stream)
    finally:
        stream.close()
    target_env = env.scope_top()
    return make_seq_transition(
        target_env,
        tuple(exprs) + (Unspecified(),),
        Unspecified()
    )
