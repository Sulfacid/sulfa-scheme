from __future__ import annotations
from . import DataType, SelfEvaluating
from ..streams import InputStream, OutputStream, FileInputStream, FileOutputStream
from ..exception import TypeMismatch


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

    @staticmethod
    def ensure_input(val: DataType) -> InputPort:
        if not isinstance(val, InputPort):
            raise TypeMismatch("input port", val)
        return val

    @staticmethod
    def ensure_file_input(val: DataType) -> InputPort:
        if not isinstance(val, InputPort) or not isinstance(val.stream, FileInputStream):
            raise TypeMismatch("file input port", val)
        return val


class OutputPort(SelfEvaluating):
    TYPENAME = "port"

    def __init__(self, stream: OutputStream):
        self.stream = stream

    def render(self) -> str:
        return "#<output-port>"

    @staticmethod
    def ensure_output(val: DataType) -> OutputPort:
        if not isinstance(val, OutputPort):
            raise TypeMismatch("output port", val)
        return val

    @staticmethod
    def ensure_file_output(val: DataType) -> OutputPort:
        if not isinstance(val, OutputPort) or not isinstance(val.stream, FileOutputStream):
            raise TypeMismatch("file input port", val)
        return val