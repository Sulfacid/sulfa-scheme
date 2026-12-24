from __future__ import annotations
from .environment import Environment
from .exception import NATIVE_ERRORS, translate_native


from typing import TYPE_CHECKING, Sequence
from dataclasses import dataclass


if TYPE_CHECKING:
    from .datatypes import DataType


class KontFrame:
    def resume(self, value: DataType) -> Transition:
        raise NotImplementedError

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
        if not self.seq:
            return Transition.value(value)
        nxt, rst = self.seq[0], self.seq[1:]
        return Transition(
            EvalCtrl(self.env, nxt), 
            (SeqFrame(self.env, rst), ) if rst else ()
        )


class Control:
    def execute(self) -> Transition:
        raise NotImplementedError


class ValueCtrl(Control):
    def __init__(self, value: DataType):
        self.value = value


class EvalCtrl(Control):
    def __init__(self, env: Environment, expr: DataType):
        self.env = env
        self.expr = expr

    def execute(self):
        return self.expr.evaluate(self.env)


class ResolveOpCtrl(Control):
    def __init__(self, env: Environment, expr: DataType):
        self.env = env
        self.expr = expr

    def execute(self):
        return self.expr.resolve_operator(self.env)


class InvokeCtrl(Control):
    def __init__(self, env: Environment, operator: DataType, operands: tuple[DataType, ...]):
        self.env = env
        self.operator = operator
        self.operands = operands

    def execute(self):
        return self.operator.invoke(self.env, self.operands)


class ApplyCtrl(Control):
    def __init__(self, env: Environment, operator: DataType, arguments: tuple[DataType, ...]):
        self.env = env
        self.operator = operator
        self.arguments = arguments
    
    def execute(self):
        return self.operator.apply(self.env, self.arguments)


@dataclass
class Transition:
    control: Control
    kontframes: tuple[KontFrame, ...]

    @classmethod
    def value(cls, val: DataType):
        return Transition(ValueCtrl(val), ())

    @classmethod
    def eval(cls, env: Environment, expr: DataType):
        return Transition(EvalCtrl(env, expr), ())

def make_seq_transition(env: Environment, seq: Sequence[DataType], empty_val: DataType) -> Transition:
    if seq:
        return Transition(EvalCtrl(env, seq[0]), (SeqFrame(env, tuple(seq[1:])), ))
    return Transition.value(empty_val)

def cek_machine(control: Control) -> DataType:
    kont: list[KontFrame] = []
    try:
        try:
            while True:
                if isinstance(control, ValueCtrl):
                    if not kont:
                        break
                    frame = kont[-1]
                    transition = frame.resume(control.value)
                    kont.pop()
                else:
                    transition = control.execute()
                kont.extend(transition.kontframes)
                control = transition.control
            return control.value
        except BaseException:
            for kf in reversed(kont):
                kf.on_error()
            raise
    except NATIVE_ERRORS as exc:
        raise translate_native(exc) from exc


def scheme_evaluate(env: Environment, expr: DataType) -> DataType:
    return cek_machine(EvalCtrl(env, expr))


def scheme_render(val: DataType) -> str:
    try:
        return val.render()
    except NATIVE_ERRORS as exc:
        raise translate_native(exc) from exc


def scheme_display(val: DataType) -> str:
    try:
        return val.display()
    except NATIVE_ERRORS as exc:
        raise translate_native(exc) from exc

