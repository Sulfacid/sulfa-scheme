from .datatypes.io import InputPort, OutputPort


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

def get_current_input() -> InputPort | None:
    return _current_input.get()

def set_current_input(port: InputPort | None) -> None:
    _current_input.set(port)

def get_current_output() -> OutputPort | None:
    return _current_output.get()

def set_current_output(port: OutputPort | None) -> None:
    _current_output.set(port)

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
