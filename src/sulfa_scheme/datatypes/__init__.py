from __future__ import annotations
from ..environment import Environment
from ..exception import NotCallable
from ..evaluator.core import Transition
from typing import Sequence


class DataType:
    TYPENAME: str = ""

    def __repr__(self):
        return f"<{self.TYPENAME or 'unknown'} {self.render()}>"

    def render(self) -> str:
        raise NotImplementedError

    def _render_with(self, visited: set) -> str:
        return self.render()

    def display(self) -> str:
        return self.render()

    def evaluate(self, env: Environment) -> Transition:
        raise NotImplementedError

    def resolve_operator(self, env: Environment) -> Transition:
        return self.evaluate(env)

    def eqv_key(self) -> tuple:
        return ("obj", id(self))

    def eq_key(self) -> tuple:
        return ("obj", id(self))

    def equal(self, other: DataType) -> bool:
        return self._do_equal(other, set())

    def _do_equal(self, other: DataType, seen: set[tuple[int, int]]) -> bool:
        return self is other

    def invoke(self, env: Environment, operands: DataType) -> Transition:
        raise NotCallable(self)

    def apply(self, env: Environment, arguments: Sequence[DataType]) -> Transition:
        raise NotCallable(self)

    def help_info(self, name: str) -> str:
        return f"value: {self.render()}"


class SelfEvaluating(DataType):
    def evaluate(self, env):
        return Transition.one_value(self)


class Unspecified(SelfEvaluating):
    TYPENAME = "unspecified"
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if getattr(self, "_initialized", False):
            return
        self._initialized = True

    def render(self):
        return "#<unspecified>"


def eqv_key(val: DataType) -> tuple:
    return val.eqv_key()


def eqv(val1: DataType, val2: DataType) -> bool:
    return eqv_key(val1) == eqv_key(val2)


def eq_key(val: DataType) -> tuple:
    return val.eq_key()


def eq(val1: DataType, val2: DataType) -> bool:
    return eq_key(val1) == eq_key(val2)


def equal(val1: DataType, val2: DataType) -> bool:
    return val1.equal(val2)
