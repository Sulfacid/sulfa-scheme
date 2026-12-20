from __future__ import annotations
from .environment import Environment
from .exception import NATIVE_ERRORS, translate_native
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
        try:
            while True:
                while isinstance(result, TailCall):
                    if result.has_hook:
                        frames.append(result)
                    result = result.next()
                if not frames:
                    return result
                result = frames.pop().on_return(result)
        except NATIVE_ERRORS as exc:
            raise translate_native(exc) from exc
    except BaseException:
        for frame in reversed(frames):
            frame.on_error()
        raise


def scheme_evaluate(env: Environment, val: DataType) -> DataType:
    try:
        return trampoline(val.evaluate(env))
    except NATIVE_ERRORS as exc:
        raise translate_native(exc) from exc


def scheme_apply(env: Environment, procedure: DataType, args: list[DataType]) -> DataType:
    try:
        return trampoline(procedure.apply(env, args))
    except NATIVE_ERRORS as exc:
        raise translate_native(exc) from exc


def scheme_evaluate_seq(env: Environment, lst: list[DataType], empty_val: DataType) -> DataType | TailCall:
    if not lst:
        return empty_val
    for e in lst[:-1]:
        scheme_evaluate(env, e)
    return TailEval(env, lst[-1])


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

