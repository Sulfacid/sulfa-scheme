from ..environment import Environment
from ..exception import NotCallable


class DataType:
    TYPENAME: str = ""

    def _render(self) -> str:
        raise NotImplementedError

    def _render_with(self, visited: set) -> str:
        return self._render()

    def _evaluate(self, env: Environment) -> DataType:
        raise NotImplementedError

    def _evaluate_operator(self, env: Environment) -> DataType:
        return self._evaluate(env)

    def _eqv_key(self) -> tuple:
        return ("obj", id(self))

    def _call(self, env, operands: list[DataType]) -> DataType:
        raise NotCallable(self)

    def _apply(self, env, arguments: list[DataType]) -> DataType:
        raise NotCallable(self)


class SelfEvaluating(DataType):
    def _evaluate(self, env):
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

    def _render(self):
        return "#<unspecified>"


def eqv_key(val: DataType) -> tuple:
    return val._eqv_key()


def eqv(val1: DataType, val2: DataType) -> bool:
    return eqv_key(val1) == eqv_key(val2)


def evaluate_seq(env: Environment, lst: list[DataType], empty_val: DataType=Unspecified()) -> DataType:
    if not lst:
        return empty_val
    return [e._evaluate(env) for e in lst][-1]