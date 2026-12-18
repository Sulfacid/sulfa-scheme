from . import builtin_proc
from ..datatypes import DataType
from ..datatypes.io import InputPort, OutputPort, EofObject
from ..datatypes.text import Character
from ..reader import read_one
from ..streams import StdInputStream, StdOutputStream


_current_input: InputPort = InputPort(StdInputStream())
_current_output: OutputPort = OutputPort(StdOutputStream())


@builtin_proc("current-input-port", 0, 0)
def _builtin_current_input(env) -> InputPort:
    return _current_input

@builtin_proc("current-output-port", 0, 0)
def _builtin_current_output(env) -> OutputPort:
    return _current_output

@builtin_proc("read", 0, 1)
def _builtin_read(env, op: InputPort=_current_input) -> DataType:
    return read_one(op.stream)

@builtin_proc("read-char", 0, 1)
def _builtin_read_char(env, op: InputPort=_current_input) -> Character | EofObject:
    res = op.stream.read_char()
    if res is None:
        return EofObject()
    return Character(res)
