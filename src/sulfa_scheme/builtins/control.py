from . import builtin_proc
from ..datatypes import DataType, Unspecified
from ..evaluator.core import Transition, Control, ApplyCtrl, KontFrame, start_dynamic_wind
from ..datatypes.boolean import Boolean
from ..datatypes.invokable import Procedure, Continuation
from ..datatypes.container import list_to_python_list, ensure_list, make_list, Nil
from ..datatypes.promise import Promise
from ..datatypes.convert import add_tags
from ..exception import InvalidValue
from ..environment import Environment
from .. import trace, winds


import sys


@builtin_proc("exit", 0, 0)
def _builtin_exit(env) -> Unspecified:
    sys.exit(0)
    return Unspecified()

@builtin_proc("procedure?", 1, 1)
def _builtin_is_procedure(env, op) -> Boolean:
    return Boolean(isinstance(op, Procedure))


@builtin_proc("apply", 2, None, returns_transition=True)
def _builtin_apply(env, *ops) -> Transition:
    proc = ops[0]
    args = list(ops[1:-1]) + list_to_python_list(ensure_list(ops[-1], nullable=True))
    return Transition(ApplyCtrl(env, proc, tuple(args)), ())

@builtin_proc("eval", 1, 1, returns_transition=True)
def _builtin_eval(env, op) -> Transition:
    return Transition.eval(env, add_tags(op, env.ambient_tags()))


class _MapFrame(KontFrame):
    def __init__(self, env: Environment, proc: DataType, done: tuple[DataType, ...], pending: tuple[tuple[DataType, ...], ...]):
        self.env = env
        self.proc = proc
        self.done = done
        self.pending = pending

    def resume(self, value):
        done = self.done + (value,)
        if self.pending:
            return Transition(
                ApplyCtrl(self.env, self.proc, self.pending[0]), 
                (_MapFrame(self.env, self.proc, done, self.pending[1:]), )
            )
        return Transition.one_value(make_list(done))

class _ForeachFrame(KontFrame):
    def __init__(self, env: Environment, proc: DataType, pending: tuple[tuple[DataType, ...], ...]):
        self.env = env
        self.proc = proc
        self.pending = pending

    def resume(self, value):
        return self.accept((value, ))

    def accept(self, values):
        if self.pending:
            return Transition(
                ApplyCtrl(self.env, self.proc, self.pending[0]), 
                (_ForeachFrame(self.env, self.proc, self.pending[1:]), )
            )
        return Transition.one_value(Unspecified())

@builtin_proc("map", 2, None, returns_transition=True)
def _builtin_map(env, proc, *ops) -> Transition:
    ops = [list_to_python_list(ensure_list(op, nullable=True)) for op in ops]
    num = len(ops[0])
    for op in ops:
        if len(op) != num:
            raise InvalidValue("all lists must be of equal length")
    pending = tuple(zip(*ops))
    if pending:
        return Transition(ApplyCtrl(env, proc, pending[0]), (_MapFrame(env, proc, (), pending[1:]), ))
    return Transition.one_value(Nil())

@builtin_proc("for-each", 2, None, returns_transition=True)
def _builtin_foreach(env, proc, *ops) -> Transition:
    ops = [list_to_python_list(ensure_list(op, nullable=True)) for op in ops]
    num = len(ops[0])
    for op in ops:
        if len(op) != num:
            raise InvalidValue("all lists must be of equal length")
    pending = tuple(zip(*ops))
    if pending:
        return Transition(ApplyCtrl(env, proc, pending[0]), (_ForeachFrame(env, proc, pending[1:]), ))
    return Transition.one_value(Unspecified())


@builtin_proc("force", 1, 1, returns_transition=True)
def _builtin_force(env, promise) -> Transition:
    return Promise.ensure_promise(promise).force()


class _CallCCCtrl(Control):
    def __init__(self, env: Environment, proc: DataType):
        self.env = env
        self.proc = proc

    def execute(self, machine):
        continuation = Continuation(machine.snapshot_kont(), trace.snapshot(), winds.snapshot())
        return Transition(ApplyCtrl(self.env, self.proc, (continuation, )), ())


@builtin_proc("call-with-current-continuation", 1, 1, returns_transition=True, aliases=("call/cc", ))
def _builtin_callcc(env, proc) -> Transition:
    return Transition(_CallCCCtrl(env, proc), ())


@builtin_proc("dynamic-wind", 3, 3, returns_transition=True)
def _builtin_dynamic_wind(env, before, thunk, after) -> Transition:
    return start_dynamic_wind(env, before, ApplyCtrl(env, thunk, ()), after)


class _CallWithValuesFrame(KontFrame):
    def __init__(self, env, consumer):
        self.env = env
        self.consumer = consumer

    def accept(self, values):
        return Transition(ApplyCtrl(self.env, self.consumer, values), ())


@builtin_proc("values", 0, None, returns_transition=True)
def _builtin_values(env, *vals) -> Transition:
    return Transition.values(tuple(vals))


@builtin_proc("call-with-values", 2, 2, returns_transition=True)
def _builtin_call_with_values(env, producer, consumer):
    return Transition(
        ApplyCtrl(env, producer, ()),
        (_CallWithValuesFrame(env, consumer),),
    )
