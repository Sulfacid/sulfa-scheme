from __future__ import annotations
from .environment import Environment
from typing import TYPE_CHECKING


if TYPE_CHECKING:
    from .datatypes import DataType


class TailCall:
    def next(self):
        raise NotImplementedError


class TailEval(TailCall):
    def __init__(self, env: Environment, expr: DataType):
        self.expr = expr
        self.env = env

    def next(self):
        return self.expr.evaluate(self.env)


class TailApply(TailCall):
    def __init__(self, env: Environment, proc: DataType, args: list[DataType]):
        self.proc = proc
        self.args = args
        self.env = env

    def next(self):
        return self.proc.apply(self.env, self.args)


def trampoline(result: DataType | TailCall):
    while isinstance(result, TailCall):
        result = result.next()
    return result


def scheme_evaluate(env: Environment, val: DataType) -> DataType:
    return trampoline(val.evaluate(env))


def scheme_apply(env: Environment, procedure: DataType, args: list[DataType]) -> DataType:
    return trampoline(procedure.apply(env, args))


def scheme_evaluate_seq(env: Environment, lst: list[DataType], empty_val: DataType) -> DataType | TailCall:
    if not lst:
        return empty_val
    for e in lst[:-1]:
        scheme_evaluate(env, e)
    return TailEval(env, lst[-1])


def scheme_render(val: DataType) -> str:
    return val.render()


def scheme_display(val: DataType) -> str:
    return val.display()

