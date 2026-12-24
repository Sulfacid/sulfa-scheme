from . import DataType, SelfEvaluating
from ..evaluator.core import KontFrame, Transition, EvalCtrl
from ..exception import TypeMismatch, InvalidValue
from ..environment import Environment


class _ForceFrame(KontFrame):
    def __init__(self, promise: Promise):
        self.promise = promise

    def resume(self, value):
        self.promise.complete_force(value)
        return Transition.value(value)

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

    def force(self) -> Transition:
        if self.cached is not None:
            return Transition.value(self.cached)
        if self.forcing:
            raise InvalidValue("recursive force")
        self.forcing = True
        return Transition(EvalCtrl(self.env, self.expr), (_ForceFrame(self), ))

    def complete_force(self, value: DataType):
        self.cached = value
        self.forcing = False

    def abort_force(self):
        self.cached = None
        self.forcing = False

    @staticmethod
    def ensure_promise(val: DataType) -> Promise:
        if not isinstance(val, Promise):
            raise TypeMismatch("promise", val)
        return val
