from ..environment import Environment
from ..exception import NotCallable


class DataType:
    TYPENAME: str = ""

    def render(self) -> str:
        raise NotImplementedError

    def _render_with(self, visited: set) -> str:
        return self.render()

    def display(self) -> str:
        return self.render()

    def evaluate(self, env: Environment) -> DataType:
        raise NotImplementedError

    def _evaluate_operator(self, env: Environment) -> DataType:
        return scheme_evaluate(env, self)

    def eqv_key(self) -> tuple:
        return ("obj", id(self))

    def eq_key(self) -> tuple:
        return ("obj", id(self))

    def equal(self, other: DataType) -> bool:
        return self._do_equal(other, set())

    def _do_equal(self, other: DataType, seen: set[tuple[int, int]]) -> bool:
        return self is other

    def call(self, env: Environment, operands: list[DataType]) -> DataType:
        raise NotCallable(self)

    def apply(self, env: Environment, arguments: list[DataType]) -> DataType:
        raise NotCallable(self)


class SelfEvaluating(DataType):
    def evaluate(self, env):
        return self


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


def scheme_eqv_key(val: DataType) -> tuple:
    return val.eqv_key()


def scheme_eqv(val1: DataType, val2: DataType) -> bool:
    return scheme_eqv_key(val1) == scheme_eqv_key(val2)


def scheme_eq_key(val: DataType) -> tuple:
    return val.eq_key()


def scheme_eq(val1: DataType, val2: DataType) -> bool:
    return scheme_eq_key(val1) == scheme_eq_key(val2)


def scheme_equal(val1: DataType, val2: DataType) -> bool:
    return val1.equal(val2)


def scheme_evaluate(env: Environment, val: DataType) -> DataType:
    return val.evaluate(env)


def scheme_render(val: DataType) -> str:
    return val.render()


def scheme_display(val: DataType) -> str:
    return val.display()


def scheme_apply(env: Environment, procedure: DataType, args: list[DataType]) -> DataType:
    return procedure.apply(env, args)


def scheme_evaluate_seq(env: Environment, lst: list[DataType], empty_val: DataType=Unspecified()) -> DataType:
    if not lst:
        return empty_val
    return [scheme_evaluate(env, e) for e in lst][-1]
