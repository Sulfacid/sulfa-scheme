from . import special_form, ensure_arity, is_aux_keyword
from ..environment import Environment
from ..datatypes import DataType, Unspecified, eqv_key
from ..datatypes.boolean import Boolean
from ..datatypes.container import ensure_list, list_to_python_list, Pair
from ..exception import InvalidForm
from ..evaluator.core import Transition, ValueCtrl, EvalCtrl, ApplyCtrl, KontFrame, OperatorFrame, make_seq_transition


from typing import Sequence, cast


class _IfFrame(KontFrame):
    def __init__(self, env, if_branch, else_branch):
        self.env = env
        self.if_branch = if_branch
        self.else_branch = else_branch

    def resume(self, value):
        if Boolean.predicate(value):
            return Transition.eval(self.env, self.if_branch)
        else:
            return Transition.eval(self.env, self.else_branch)

@special_form("if")
def _sf_if(env: Environment, ops: Sequence[DataType]) -> Transition:
    ensure_arity(2, 3, ops, "if")
    return Transition(
        EvalCtrl(env, ops[0]),
        (_IfFrame(env, ops[1], ops[2] if ops[2:] else Unspecified()), )
    )

class _CondAcceptFrame(KontFrame):
    def __init__(self, env, test: DataType):
        self.env = env
        self.test = test

    def resume(self, value):
        return Transition(ApplyCtrl(self.env, value, (self.test, )), ())

class _CondFrame(KontFrame):
    def __init__(self, env, clause: dict, pending: list[dict]):
        self.env = env
        self.clause = clause
        self.pending = pending

    def next(self):
        if not self.pending:
            return Transition.one_value(Unspecified())
        nxt_clause = self.pending[0]
        if nxt_clause["else"]:
            if not nxt_clause["exprs"]:
                raise InvalidForm("else clause must include at least one expression")
            return Transition(
                ValueCtrl.one(Boolean(True)),
                (_CondFrame(self.env, nxt_clause, self.pending[1:]), )
            )
        return Transition(
            EvalCtrl(self.env, nxt_clause["test"]),
            (_CondFrame(self.env, nxt_clause, self.pending[1:]), )
        )

    def resume(self, value):
        if Boolean.predicate(value):
            executes = self.clause["exprs"]
            is_else = self.clause["else"]
            if not is_else and len(executes) == 2:
                if is_aux_keyword(self.env, executes[0], "=>"):
                    return Transition(
                        EvalCtrl(self.env, executes[1]),
                        (_CondAcceptFrame(self.env, value), )
                    )
            return make_seq_transition(self.env, executes, value)
        else:
            return self.next()

@special_form("cond")
def _sf_cond(env: Environment, ops: Sequence[DataType]) -> Transition:
    ensure_arity(1, None, ops, "cond")
    place = 0
    clauses = []
    for place, clause in enumerate(ops):
        clause = list_to_python_list(ensure_list(clause, nullable=False))
        test_expr = clause[0]
        is_else = False
        if place == len(ops) - 1 and is_aux_keyword(env, clause[0], "else"):
            is_else = True
        clauses.append({"test": test_expr, "exprs": clause[1:], "else": is_else})
    init = _CondFrame(env, {}, clauses)
    return init.next()


class _CaseFrame(KontFrame):
    def __init__(self, env: Environment, cases: dict[tuple, tuple[DataType, ...]], else_case: tuple[DataType, ...] | None):
        self.env = env
        self.cases = cases
        self.else_case = else_case

    def resume(self, value):
        key_val = eqv_key(value)
        if key_val in self.cases:
            exprs = self.cases[key_val]
            return make_seq_transition(self.env, exprs, Unspecified())
        elif self.else_case is not None:
            return make_seq_transition(self.env, self.else_case, Unspecified())
        return Transition.one_value(Unspecified())


@special_form("case")
def _sf_case(env: Environment, ops: Sequence[DataType]) -> Transition:
    ensure_arity(2, None, ops, "case")
    key_expr = ops[0]

    clauses = ops[1:]
    seen_data: dict[tuple, tuple[DataType, ...]] = {}
    else_exprs = None
    for i, clause in enumerate(clauses):
        clause = cast(Pair, ensure_list(clause, nullable=False))
        datum_exprs, exprs = clause.fst, clause.snd
        if i == len(clauses) - 1 and is_aux_keyword(env, datum_exprs, "else"):
            else_exprs = tuple(list_to_python_list(ensure_list(exprs, nullable=False)))
            continue
        datum_list = list_to_python_list(ensure_list(datum_exprs, nullable=True))
        for datum in datum_list:
            key_datum = eqv_key(datum)
            if key_datum in seen_data:
                raise InvalidForm("duplicate datum")
            seen_data[key_datum] = tuple(list_to_python_list(ensure_list(exprs, nullable=False)))

    return Transition(
        EvalCtrl(env, key_expr),
        (_CaseFrame(env, seen_data, else_exprs), )
    )


class _AndFrame(KontFrame):
    def __init__(self, env: Environment, pending: tuple[DataType, ...]):
        self.env = env
        self.pending = pending

    def next(self):
        if not self.pending:
            return Transition.one_value(Boolean(True))
        return Transition(
            EvalCtrl(self.env, self.pending[0]), 
            (_AndFrame(self.env, self.pending[1:]), ) if self.pending[1:] else ()
        )

    def resume(self, value):
        if not Boolean.predicate(value):
            return Transition.one_value(value)
        return self.next()

@special_form("and")
def _sf_and(env: Environment, ops: list[DataType]) -> Transition:
    ensure_arity(0, None, ops, "and")
    frm = _AndFrame(env, tuple(ops))
    return frm.next()

class _OrFrame(KontFrame):
    def __init__(self, env: Environment, pending: tuple[DataType, ...]):
        self.env = env
        self.pending = pending

    def next(self):
        if not self.pending:
            return Transition.one_value(Boolean(False))
        return Transition(
            EvalCtrl(self.env, self.pending[0]), 
            (_OrFrame(self.env, self.pending[1:]), ) if self.pending[1:] else ()
        )

    def resume(self, value):
        if Boolean.predicate(value):
            return Transition.one_value(value)
        return self.next()

@special_form("or")
def _sf_or(env: Environment, ops: list[DataType]) -> Transition:
    ensure_arity(0, None, ops, "or")
    frm = _OrFrame(env, tuple(ops))
    return frm.next()
