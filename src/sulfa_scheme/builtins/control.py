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


@builtin_proc("exit", 0, 0, display_params=(), doc=
    "Terminate the process with exit status 0.")
def _builtin_exit(env) -> Unspecified:
    sys.exit(0)
    return Unspecified()

@builtin_proc("procedure?", 1, 1, display_params=("obj",), doc=
    "Return `#t` if `obj` is a procedure, otherwise return `#f`.")
def _builtin_is_procedure(env, op) -> Boolean:
    return Boolean(isinstance(op, Procedure))


@builtin_proc("apply", 2, None, returns_transition=True, display_params=("proc", "arg", "...", "args-list"), doc=
    "Call `proc` with the arguments obtained by combining `arg ...` with the elements of `args-list`.\n"
    "`args-list` must be a proper list.\n"
    "The call is a tail call.")
def _builtin_apply(env, *ops) -> Transition:
    proc = ops[0]
    args = list(ops[1:-1]) + list_to_python_list(ensure_list(ops[-1], nullable=True))
    return Transition(ApplyCtrl(env, proc, tuple(args)), ())

@builtin_proc("eval", 1, 1, returns_transition=True, display_params=("expression",), doc=
    "Evaluate `expression` in the current environment and return its value.")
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

@builtin_proc("map", 2, None, returns_transition=True, display_params=("proc", "list", "..."), doc=
    "Apply `proc` element-wise to the elements of `list ...` and return a list of the results.\n"
    "`proc` must accept as many arguments as there are lists.\n"
    "All lists must have the same length.")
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

@builtin_proc("for-each", 2, None, returns_transition=True, display_params=("proc", "list", "..."), doc=
    "Apply `proc` to the corresponding elements of `list ...` in order.\n"
    "`proc` must accept as many arguments as there are lists.\n"
    "All lists must have the same length.\n"
    "Returns an unspecified value.")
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


@builtin_proc("force", 1, 1, returns_transition=True, display_params=("promise",), doc=
    "If `promise` has already been forced, return its cached value.\n"
    "Otherwise evaluate the delayed expression stored in `promise`, cache the result, and return it.\n"
    "It is an error if `promise` is not a promise.")
def _builtin_force(env, promise) -> Transition:
    return Promise.ensure_promise(promise).force()


class _CallCCCtrl(Control):
    def __init__(self, env: Environment, proc: DataType):
        self.env = env
        self.proc = proc

    def execute(self, machine):
        continuation = Continuation(machine.snapshot_kont(), trace.snapshot(), winds.snapshot())
        return Transition(ApplyCtrl(self.env, self.proc, (continuation, )), ())


@builtin_proc("call-with-current-continuation", 1, 1, returns_transition=True, aliases=("call/cc", ), display_params=("proc",), doc=
    "Call `proc` with the current continuation as its sole argument.\n"
    "The current continuation is packaged as a procedure that, when called,\n"
    "resumes the computation that was in progress when this procedure was called.\n"
    "Return the value returned by `proc`, or the value passed to the continuation if it is invoked first.")
def _builtin_callcc(env, proc) -> Transition:
    return Transition(_CallCCCtrl(env, proc), ())


@builtin_proc("dynamic-wind", 3, 3, returns_transition=True, display_params=("before", "thunk", "after"), doc=
    "Call `thunk` with no arguments and return its value.\n"
    "`before` is called with no arguments whenever control enters the dynamic extent of the call,\n"
    "and `after` is called with no arguments whenever control exits it.\n"
    "The dynamic extent begins before `thunk` is called,\n"
    "and ends after `thunk` returns or control escapes from it.")
def _builtin_dynamic_wind(env, before, thunk, after) -> Transition:
    return start_dynamic_wind(env, before, ApplyCtrl(env, thunk, ()), after)


class _CallWithValuesFrame(KontFrame):
    def __init__(self, env, consumer):
        self.env = env
        self.consumer = consumer

    def accept(self, values):
        return Transition(ApplyCtrl(self.env, self.consumer, values), ())


@builtin_proc("values", 0, None, returns_transition=True, display_params=("obj", "..."), doc=
    "Deliver the arguments to the current continuation as multiple values.\n"
    "`(values obj)` is equivalent to `obj`.")
def _builtin_values(env, *vals) -> Transition:
    return Transition.values(tuple(vals))


@builtin_proc("call-with-values", 2, 2, returns_transition=True, display_params=("producer", "consumer"), doc=
    "Call `producer` with no arguments, then call `consumer` with the values it returned as arguments.\n"
    "Return the values returned by `consumer`.")
def _builtin_call_with_values(env, producer, consumer):
    return Transition(
        ApplyCtrl(env, producer, ()),
        (_CallWithValuesFrame(env, consumer),),
    )
