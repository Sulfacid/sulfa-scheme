from . import SelfEvaluating
from ..streams import InputStream, OutputStream


class EofObject(SelfEvaluating):
    TYPENAME = "eof"
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def render(self) -> str:
        return "#<eof>"

    def eqv_key(self) -> tuple:
        return ("eof",)


class InputPort(SelfEvaluating):
    TYPENAME = "port"

    def __init__(self, stream: InputStream):
        self.stream = stream

    def render(self) -> str:
        return "#<input-port>"


class OutputPort(SelfEvaluating):
    TYPENAME = "port"

    def __init__(self, stream: OutputStream):
        self.stream = stream

    def render(self) -> str:
        return "#<output-port>"