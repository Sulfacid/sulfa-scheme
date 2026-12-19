from . import DataType, SelfEvaluating
from ..evaluator import TailCall, TailEval
from ..exception import TypeMismatch, InvalidValue
from ..environment import Environment


class _TailForce(TailCall):
    has_hook = True

    def __init__(self, promise):
        self.promise = promise

    def next(self):
        return TailEval(self.promise.env, self.promise.expr)

    def on_return(self, value):
        self.promise.complete_force(value)
        return value

    def on_error(self):
        self.promise.abort_force()


class Promise(SelfEvaluating):
    def __init__(self, env: Environment, expr: DataType):
        self.env = env
        self.expr: DataType = expr
        self.cached: DataType | None = None
        self.forcing = False

    def render(self):
        return f"#<promise {'not forced' if self.cached is None else 'forced'}>"

    def force(self) -> DataType | TailCall:
        if self.cached is not None:
            return self.cached
        if self.forcing:
            raise InvalidValue("recursive force")
        self.forcing = True
        return _TailForce(self)

    def complete_force(self, value: DataType):
        self.cached = value
        self.forcing = False

    def abort_force(self):
        self.forcing = False

    @staticmethod
    def ensure_promise(val: DataType) -> Promise:
        if not isinstance(val, Promise):
            raise TypeMismatch("promise", val)
        return val
