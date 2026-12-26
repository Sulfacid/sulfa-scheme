from . import special_form, ensure_arity, is_aux_keyword, auxiliary_keyword
from ..environment import Environment
from ..datatypes import DataType, Unspecified, eqv_key
from ..datatypes.boolean import Boolean
from ..datatypes.container import ensure_list, list_to_python_list, Pair
from ..exception import InvalidForm
from ..evaluator.core import Transition, ValueCtrl, EvalCtrl, ApplyCtrl, KontFrame, OperatorFrame, make_seq_transition


from typing import Sequence, cast


auxiliary_keyword("else", doc=
    "(else expr ...)\n"
    "\n"
    "Auxiliary keyword used in the last clause of `cond` and `case`.\n"
    "Its clause is selected when no earlier clause matches;\n"
    "the `expr ...` are evaluated in order and the value of the last one is returned.\n"
    "See `(help cond)` and `(help case)`.")

auxiliary_keyword("=>", doc=
    "(test => proc)\n"
    "\n"
    "Auxiliary keyword used in a clause of `cond`.\n"
    "If `test` yields a true value, `proc` is applied to the value of `test`\n"
    "and the value of that application is returned.\n"
    "See `(help cond)`.")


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

@special_form("if", doc=
    "(if test consequent)\n"
    "(if test consequent alternate)\n"
    "\n"
    "Evaluate `test`.\n"
    "If `test` yields a true value, evaluate `consequent` and return its value.\n"
    "Otherwise evaluate `alternate` and return its value,\n"
    "or return an unspecified value if `alternate` is omitted.")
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

@special_form("cond", doc=
    "(cond clause ...)\n"
    "\n"
    "Each `clause` is `(test expr ...)`, `(test)`, `(test => proc)`,\n"
    "or the last clause `(else expr ...)`.\n"
    "See `(help else)` and `(help =>)` for the auxiliary keywords used in clauses.\n"
    "Evaluate tests in order until one yields a true value.\n"
    "If the matching clause has no `expr`, return the value of its `test`.\n"
    "If the matching clause is `(test => proc)`,\n"
    "apply `proc` to the value of `test` and return its value.\n"
    "If the matching clause is `(else expr ...)`,\n"
    "evaluate `expr ...` in order and return the value of the last one.\n"
    "If no test yields a true value, return an unspecified value.")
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


@special_form("case", doc=
    "(case key clause ...)\n"
    "\n"
    "Evaluate `key` to obtain the case key.\n"
    "Each `clause` is `((datum ...) expr ...)`, or the last clause may be `(else expr ...)`.\n"
    "See `(help else)` for the auxiliary keyword used in the last clause.\n"
    "Clauses are searched for a `datum` `eqv?` to the case key.\n"
    "Evaluate the `expr ...` of the matching clause in order and return the value of the last one.\n"
    "If no datum matches and an `else` clause is present,\n"
    "evaluate its `expr ...` in order and return the value of the last one.\n"
    "If no clause matches, return an unspecified value.")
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

@special_form("and", doc=
    "(and expr ...)\n"
    "\n"
    "Evaluate `expr ...` from left to right.\n"
    "If an `expr` yields `#f`, return `#f` without evaluating the remaining expressions.\n"
    "If all `expr ...` yield true values, return the value of the last one.\n"
    "If no `expr` is given, return `#t`.")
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

@special_form("or", doc=
    "(or expr ...)\n"
    "\n"
    "Evaluate `expr ...` from left to right.\n"
    "If an `expr` yields a true value,\n"
    "return that value without evaluating the remaining expressions.\n"
    "If all `expr ...` yield false values, return `#f`.\n"
    "If no `expr` is given, return `#f`.")
def _sf_or(env: Environment, ops: list[DataType]) -> Transition:
    ensure_arity(0, None, ops, "or")
    frm = _OrFrame(env, tuple(ops))
    return frm.next()
