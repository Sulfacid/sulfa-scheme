from . import special_form, ensure_arity
from ..datatypes import DataType, Unspecified
from ..datatypes.container import list_to_python_list, ensure_list
from ..datatypes.text import Symbol
from ..datatypes.convert import add_tags
from ..datatypes.boolean import Boolean
from ..environment import Environment, IdentifierKey, TAG_GEN
from ..evaluator.core import Transition, KontFrame, EvalCtrl, make_seq_transition
from ..exception import InvalidForm


from typing import Sequence, cast


_NIS = tuple[IdentifierKey, DataType, DataType | None]
_NS = tuple[IdentifierKey, DataType | None]


class _DoInitFrame(KontFrame):
    def __init__(self, env: Environment, cur_key: IdentifierKey | None, cur_step: DataType | None, done: tuple[_NIS, ...], pending: tuple[_NIS, ...], 
                 test: DataType, loopbody: Sequence[DataType], tails: Sequence[DataType]):
        self.cur_key = cur_key
        self.cur_step = cur_step
        self.env = env
        self.done = done
        self.pending = pending
        self.test = test
        self.loopbody = loopbody
        self.tails = tails

    def resume(self, value):
        assert self.cur_key is not None
        done = self.done + ((self.cur_key, value, self.cur_step), )
        return self.next(done)

    def next(self, done: tuple[_NIS, ...]):
        if self.pending:
            nxt = self.pending[0]
            return Transition(
                EvalCtrl(self.env, nxt[1]),
                (_DoInitFrame(self.env, nxt[0], nxt[2], done, self.pending[1:], self.test, self.loopbody, self.tails), )
            )
        bound_env = Environment(self.env)
        namestep_groups = []
        for n, i, s in done:
            bound_env.bind(n, i, kind="value")
            namestep_groups.append((n, s))
        loop_frm = _DoLoopFrame(bound_env, self.env, tuple(namestep_groups), self.test, self.loopbody, self.tails)
        return Transition(EvalCtrl(bound_env, self.test), (loop_frm, ))


class _DoStepFrame(KontFrame):
    def __init__(self, env: Environment, base_env: Environment, cur_key: IdentifierKey | None, done: tuple[_NS, ...], pending: tuple[_NS, ...], namestep_groups: tuple[_NS, ...],
                 test: DataType, loopbody: Sequence[DataType], tails: Sequence[DataType]):
        self.env = env
        self.base_env = base_env
        self.cur_key = cur_key
        self.done = done
        self.pending = pending
        self.namestep_groups = namestep_groups
        self.test = test
        self.loopbody = loopbody
        self.tails = tails

    def resume(self, value):
        done: tuple[_NS, ...]
        if self.cur_key is not None:
            done = self.done + ((self.cur_key, value), )
        else:
            done = self.done
        pending = self.pending
        while pending:
            nxt = pending[0]
            pending = pending[1:]
            if nxt[1] is None:
                b = self.env.lookup(nxt[0])
                assert b is not None and b.kind == "value"
                done = done + cast(tuple[_NS, ...], ((nxt[0], b.value), ))
                continue
            return Transition(
                EvalCtrl(self.env, nxt[1]),
                (_DoStepFrame(self.env, self.base_env, nxt[0], done, pending, self.namestep_groups, self.test, self.loopbody, self.tails), )
            )
        new_env = Environment(self.base_env)
        for n, v in done:
            new_env.bind(n, v, kind="value")
        loop_frm = _DoLoopFrame(new_env, self.base_env, self.namestep_groups, self.test, self.loopbody, self.tails)
        return Transition(EvalCtrl(new_env, self.test), (loop_frm, ))
    

class _DoLoopFrame(KontFrame):
    def __init__(self, env: Environment, base_env: Environment, namestep_groups: tuple[_NS, ...], 
                 test: DataType, loopbody: Sequence[DataType], tails: Sequence[DataType]):
        self.env = env
        self.base_env = base_env
        self.namestep_groups = namestep_groups
        self.test = test
        self.loopbody = loopbody
        self.tails = tails

    def resume(self, value):
        if not Boolean.predicate(value):
            t = make_seq_transition(self.env, self.loopbody, Unspecified())
            return Transition(
                t.control,
                (_DoStepFrame(self.env, self.base_env, None, (), self.namestep_groups, self.namestep_groups, self.test, self.loopbody, self.tails), ) + t.kontframes
            )
        return make_seq_transition(self.env, self.tails, Unspecified())


@special_form("do", doc=
    "(do ((var init step) ...) (test expr ...) command ...)\n"
    "\n"
    "Evaluate each `init` in the current environment.\n"
    "Bind the `var`s to those values in a new environment.\n"
    "A `step` may be omitted, in which case `var` keeps its value between iterations.\n"
    "At the start of each iteration, evaluate `test`.\n"
    "If `test` yields a true value, evaluate `expr ...` in order and return the value of the last one,\n"
    "or an unspecified value if there are no `expr`.\n"
    "Otherwise evaluate `command ...` in order,\n"
    "evaluate the `step` expressions in the current environment,\n"
    "rebind the `var`s to their values, and start the next iteration.")
def _sf_do(env: Environment, ops: Sequence[DataType]) -> Transition:
    ops = ensure_arity(2, None, ops, "do")
    head = list_to_python_list(ensure_list(ops[0], nullable=True))
    test_group = list_to_python_list(ensure_list(ops[1], nullable=True))
    if len(test_group) == 0:
        raise InvalidForm("no test expression")
    tag = frozenset((TAG_GEN.fresh(),))
    cmds = [add_tags(c, tag) for c in ops[2:]]
    seen_group = {}
    for group in head:
        group_lst = list_to_python_list(ensure_list(group, nullable=True))
        if len(group_lst) < 2 or len(group_lst) > 3:
            raise InvalidForm("a variable group must have a length of 2 or 3")
        var = Symbol.ensure_symbol(group_lst[0])
        init = group_lst[1]
        step = add_tags(group_lst[2], tag) if group_lst[2:] else None
        if var.name in seen_group:
            raise InvalidForm("duplicate variable name")
        tagged_symbol = add_tags(var, tag)
        assert isinstance(tagged_symbol, Symbol)
        seen_group[var.name] = (tagged_symbol.idkey(), init, step)

    test_group = [add_tags(t, tag) for t in test_group]
    frm = _DoInitFrame(env, None, None, (), tuple((k, i, s) for k, i, s in seen_group.values()), test_group[0], cmds, test_group[1:])
    return frm.next(())
