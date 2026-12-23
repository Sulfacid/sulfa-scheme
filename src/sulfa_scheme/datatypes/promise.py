from . import DataType, SelfEvaluating
from ..evaluator import KontFrame, Transition, ValueCtrl, EvalCtrl
from ..exception import TypeMismatch, InvalidValue
from ..environment import Environment


class _ForceFrame(KontFrame):
    def __init__(self, promise):
        self.promise = promise

    def resume(self, value):
        self.promise.complete_force(value)
        return Transition(ValueCtrl(value), ())


class Promise(SelfEvaluating):
    def __init__(self, env: Environment, expr: DataType):
        self.env = env
        self.expr: DataType = expr
        self.cached: DataType | None = None
        self.forcing = False

    def render(self):
        return f"#<promise {'not forced' if self.cached is None else 'forced'}>"

    def force(self) -> Transition:
        if self.cached is not None:
            return Transition(ValueCtrl(self.cached), ())
        if self.forcing:
            raise InvalidValue("recursive force")
        self.forcing = True
        return Transition(EvalCtrl(self.env, self.expr), (_ForceFrame(self), ))

    def _complete_force(self, value: DataType):
        self.cached = value
        self.forcing = False

    @staticmethod
    def ensure_promise(val: DataType) -> Promise:
        if not isinstance(val, Promise):
            raise TypeMismatch("promise", val)
        return val
