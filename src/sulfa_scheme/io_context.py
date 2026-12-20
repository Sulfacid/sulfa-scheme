from .datatypes.io import InputPort, OutputPort
from .streams import StdInputStream, StdOutputStream


from contextvars import ContextVar
from contextlib import contextmanager


_current_input: ContextVar[InputPort | None] = ContextVar("current_input", default=None)
_current_output: ContextVar[OutputPort | None] = ContextVar("current_output", default=None)

def current_input() -> InputPort:
    port = _current_input.get()
    if port is None:
        raise RuntimeError("no current input port: evaluate via Interpreter or use_ports()")
    return port

def current_output() -> OutputPort:
    port = _current_output.get()
    if port is None:
        raise RuntimeError("no current output port: evaluate via Interpreter or use_ports()")
    return port

def write_current_output(text: str) -> None:
    current_output().stream.write_str(text)

@contextmanager
def use_ports(input_port: InputPort | None=None, output_port: OutputPort | None=None):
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
