from __future__ import annotations
from . import DataType, SelfEvaluating, Unspecified
from .invokable import NativeProcedure
from ..evaluator.core import KontFrame, Transition, EvalCtrl, Control, start_dynamic_wind
from ..exception import TypeMismatch, InvalidValue
from ..environment import Environment


class _ForceFrame(KontFrame):
    def __init__(self, promise: Promise):
        self.promise = promise

    def resume(self, value):
        return self.accept((value, ))

    def accept(self, values):
        self.promise.complete_force(values)
        return Transition.values(values)


class _ForceEvalCtrl(Control):
    def __init__(self, promise: Promise):
        self.promise = promise

    def execute(self, machine):
        return Transition(
            EvalCtrl(self.promise.env, self.promise.expr),
            (_ForceFrame(self.promise), ),
        )


class Promise(SelfEvaluating):
    def __init__(self, env: Environment, expr: DataType):
        self.env = env
        self.expr: DataType = expr
        self.cached: tuple[DataType, ...] | None = None
        self.forcing = False

    def render(self):
        return f"#<promise {'not forced' if self.cached is None else 'forced'}>"

    def force(self) -> Transition:
        if self.cached is not None:
            return Transition.values(self.cached)
        if self.forcing:
            raise InvalidValue("recursive force")
        before = NativeProcedure("promise-force-before", lambda _env: self._begin_force())
        after = NativeProcedure("promise-force-after", lambda _env: self._end_force())
        return start_dynamic_wind(self.env, before, _ForceEvalCtrl(self), after)

    def _begin_force(self) -> Unspecified:
        self.forcing = True
        return Unspecified()

    def _end_force(self) -> Unspecified:
        self.forcing = False
        return Unspecified()

    def complete_force(self, values: tuple[DataType, ...]):
        self.cached = values
        self.forcing = False

    @staticmethod
    def ensure_promise(val: DataType) -> Promise:
        if not isinstance(val, Promise):
            raise TypeMismatch("promise", val)
        return val
