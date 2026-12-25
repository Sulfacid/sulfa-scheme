from __future__ import annotations
from ..environment import Environment
from .. import winds
from ..exception import InvalidValue


from typing import TYPE_CHECKING, Sequence
from dataclasses import dataclass


if TYPE_CHECKING:
    from ..datatypes import DataType
    from ..datatypes.invokable import Continuation
    from .machine import Machine


class KontFrame:
    def resume(self, value: DataType) -> Transition:
        raise NotImplementedError

    def accept(self, values: tuple[DataType, ...]) -> Transition:
        if len(values) != 1:
            raise InvalidValue(f"expected 1 value, got {len(values)}")
        return self.resume(values[0])

    def on_error(self):
        pass


class OperatorFrame(KontFrame):
    def __init__(self, env: Environment, operands: tuple[DataType, ...], *, kind = "invoke"):
        self.env = env
        self.operands = operands
        self.kind = kind

    def resume(self, value):
        assert self.kind in ("invoke", "apply")
        if self.kind == "invoke":
            return Transition(InvokeCtrl(self.env, value, self.operands), ())
        else:
            return Transition(ApplyCtrl(self.env, value, self.operands), ())


class OperandsFrame(KontFrame):
    def __init__(self, env: Environment, operator: DataType, done: tuple[DataType, ...], pending: tuple[DataType, ...]):
        self.env = env
        self.operator = operator
        self.done = done
        self.pending = pending

    def resume(self, value):
        done = self.done + (value,)
        if self.pending:
            return Transition(
                EvalCtrl(self.env, self.pending[0]), 
                (OperandsFrame(self.env, self.operator, done, self.pending[1:]), )
            )
        return Transition(ApplyCtrl(self.env, self.operator, done), ())


class SeqFrame(KontFrame):
    def __init__(self, env: Environment, seq: tuple[DataType, ...]):
        self.env = env
        self.seq = seq

    def resume(self, value):
        return self.accept((value, ))

    def accept(self, values):
        if not self.seq:
            return Transition.values(values)
        nxt, rst = self.seq[0], self.seq[1:]
        return Transition(
            EvalCtrl(self.env, nxt), 
            (SeqFrame(self.env, rst), ) if rst else ()
        )


class WindBeforeFrame(KontFrame):
    def __init__(self, wind: winds.Wind, body: Control):
        self.wind = wind
        self.body = body

    def resume(self, value):
        return self.accept((value, ))

    def accept(self, values):
        winds.push(self.wind)
        return Transition(self.body, (WindBodyFrame(self.wind), ))


class WindBodyFrame(KontFrame):
    def __init__(self, wind: winds.Wind):
        self.wind = wind

    def resume(self, value):
        return self.accept((value, ))

    def accept(self, values):
        popped = winds.pop()
        assert popped is self.wind
        return Transition(
            ApplyCtrl(self.wind.env, self.wind.after, ()),
            (WindAfterFrame(values), ),
        )


class WindAfterFrame(KontFrame):
    def __init__(self, result: tuple[DataType, ...]):
        self.result = result

    def resume(self, value):
        return self.accept((value,))

    def accept(self, values):
        return Transition.values(self.result)


class _ContinueFrame(KontFrame):
    def __init__(self, control: Control):
        self.control = control

    def resume(self, value):
        return self.accept((value, ))

    def accept(self, values):
        return Transition(self.control, ())


class _EnterWindFrame(KontFrame):
    def __init__(self, wind: winds.Wind, control: Control):
        self.wind = wind
        self.control = control

    def resume(self, value):
        return self.accept((value, ))

    def accept(self, values):
        winds.push(self.wind)
        return Transition(self.control, ())


class Control:
    def execute(self, machine: Machine) -> Transition | DataType:
        raise NotImplementedError


class ValueCtrl(Control):
    def __init__(self, values: tuple[DataType, ...]):
        self.values = values

    @classmethod
    def one(cls, value: DataType):
        return cls((value,))

    def execute(self, machine):
        return machine.deliver(self.values)


class EvalCtrl(Control):
    def __init__(self, env: Environment, expr: DataType):
        self.env = env
        self.expr = expr

    def execute(self, machine):
        return self.expr.evaluate(self.env)


class ResolveOpCtrl(Control):
    def __init__(self, env: Environment, expr: DataType, *, source: DataType):
        self.env = env
        self.expr = expr
        self.source = source

    def execute(self, machine):
        return self.expr.resolve_operator(self.env)


class InvokeCtrl(Control):
    def __init__(self, env: Environment, operator: DataType, operands: tuple[DataType, ...]):
        self.env = env
        self.operator = operator
        self.operands = operands

    def execute(self, machine):
        return self.operator.invoke(self.env, self.operands)


class ApplyCtrl(Control):
    def __init__(self, env: Environment, operator: DataType, arguments: tuple[DataType, ...]):
        self.env = env
        self.operator = operator
        self.arguments = arguments
    
    def execute(self, machine):
        transition = self.operator.apply(self.env, self.arguments)
        machine.drop_trace_markers()
        return transition


class WindTravelCtrl(Control):
    def __init__(
        self,
        continuation: Continuation,
        values: tuple[DataType, ...],
        exits: tuple[winds.Wind, ...],
        enters: tuple[winds.Wind, ...],
    ):
        self.continuation = continuation
        self.values = values
        self.exits = exits
        self.enters = enters

    def execute(self, machine):
        if self.exits:
            wind = self.exits[0]
            assert winds.pop() is wind
            next_control = WindTravelCtrl(
                self.continuation, self.values,
                self.exits[1:], self.enters,
            )
            return Transition(
                ApplyCtrl(wind.env, wind.after, ()),
                (_ContinueFrame(next_control), ),
            )
        if self.enters:
            wind = self.enters[0]
            next_control = WindTravelCtrl(
                self.continuation, self.values,
                (), self.enters[1:],
            )
            return Transition(
                ApplyCtrl(wind.env, wind.before, ()),
                (_EnterWindFrame(wind, next_control), ),
            )
        machine.restore_kont(self.continuation)
        return Transition.values(self.values)


class WindUnwindCtrl(Control):
    def __init__(self, error: Exception, exits: tuple[winds.Wind, ...]):
        self.error = error
        self.exits = exits

    def execute(self, machine):
        if self.exits:
            wind = self.exits[0]
            assert winds.pop() is wind
            next_control = WindUnwindCtrl(self.error, self.exits[1:])
            return Transition(
                ApplyCtrl(wind.env, wind.after, ()),
                (_ContinueFrame(next_control), ),
            )
        raise self.error


@dataclass
class Transition:
    control: Control
    kontframes: tuple[KontFrame, ...]

    @classmethod
    def one_value(cls, val: DataType):
        return Transition(ValueCtrl.one(val), ())

    @classmethod
    def values(cls, vals: tuple[DataType, ...]):
        return Transition(ValueCtrl(vals), ())

    @classmethod
    def eval(cls, env: Environment, expr: DataType):
        return Transition(EvalCtrl(env, expr), ())


def make_seq_transition(env: Environment, seq: Sequence[DataType], empty_val: DataType) -> Transition:
    if not seq:
        return Transition.one_value(empty_val)
    rest = tuple(seq[1:])
    return Transition(EvalCtrl(env, seq[0]), (SeqFrame(env, rest), ) if rest else ())


def start_dynamic_wind(env: Environment, before: DataType, body: Control, after: DataType) -> Transition:
    wind = winds.Wind(env, before, after)
    return Transition(ApplyCtrl(env, before, ()), (WindBeforeFrame(wind, body), ))
