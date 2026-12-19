from __future__ import annotations
from .environment import Environment
from typing import TYPE_CHECKING


if TYPE_CHECKING:
    from .datatypes import DataType


class TailCall:
    has_hook = False

    def next(self):
        raise NotImplementedError

    def on_return(self, value):
        return value

    def on_error(self):
        pass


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
    frames = []
    try:
        while True:
            while isinstance(result, TailCall):
                if result.has_hook:
                    frames.append(result)
                result = result.next()
            if not frames:
                return result
            result = frames.pop().on_return(result)
    except BaseException:
        for frame in reversed(frames):
            frame.on_error()
        raise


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

