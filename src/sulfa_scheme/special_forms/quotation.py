from . import special_form, ensure_arity, is_aux_keyword, auxiliary_keyword
from ..environment import Environment
from ..datatypes import DataType
from ..datatypes.container import Pair, Vector, ensure_list, list_to_python_list, make_list
from ..datatypes.convert import strip_tags
from ..evaluator.core import Transition, KontFrame, Control, EvalCtrl


from typing import Sequence, cast


auxiliary_keyword("unquote", doc=
    "(unquote expr)\n"
    "\n"
    "Auxiliary keyword used inside `quasiquote`.\n"
    "At the matching quotation level, the form is replaced by the value of `expr`.\n"
    "See `(help quasiquote)`.")

auxiliary_keyword("unquote-splicing", doc=
    "(unquote-splicing expr)\n"
    "\n"
    "Auxiliary keyword used inside `quasiquote`.\n"
    "At the matching quotation level, `expr` must evaluate to a list,\n"
    "whose elements are spliced into the surrounding list or vector.\n"
    "See `(help quasiquote)`.")


@special_form("quote", doc=
    "(quote datum)\n"
    "\n"
    "Return `datum` as a literal value without evaluating it.\n"
    "`(quote datum)` may also be written as `'datum`.")
def _sf_quote(env: Environment, ops: Sequence[DataType]) -> Transition:
    ensure_arity(1, 1, ops, "quote")
    return Transition.one_value(strip_tags(ops[0]))


class _QuasiCtrl(Control):
    def __init__(self, env: Environment, expr: DataType, depth: int):
        self.env = env
        self.expr = expr
        self.depth = depth

    def execute(self, machine):
        if isinstance(self.expr, Vector):
            lst = self.expr.to_python_list()
            assert all(e is not None for e in lst)
            frm = _QuasiVectorFrame(self.env, (), tuple(cast(list[DataType], lst)), self.depth)
            return frm.next(())
        if not isinstance(self.expr, Pair):
            return Transition.one_value(strip_tags(self.expr))

        if is_aux_keyword(self.env, self.expr.fst, "quasiquote"):
            lst = list_to_python_list(ensure_list(self.expr, nullable=True))
            ensure_arity(1, 1, lst[1:], "quasiquote")
            return Transition(
                _QuasiCtrl(self.env, lst[1], self.depth + 1),
                (_QuasiNestFrame(lst[0]), )
            )

        is_unquote = is_aux_keyword(self.env, self.expr.fst, "unquote")
        is_unquote_splicing = is_aux_keyword(self.env, self.expr.fst, "unquote-splicing")

        if is_unquote or is_unquote_splicing:
            lst = list_to_python_list(ensure_list(self.expr, nullable=True))
            ensure_arity(1, 1, lst[1:], "unquote" if is_unquote else "unquote-splicing")
            if self.depth == 1:
                return Transition.eval(self.env, lst[1])            
            return Transition(
                _QuasiCtrl(self.env, lst[1], self.depth - 1),
                (_QuasiNestFrame(lst[0]), )
            )

        if isinstance(self.expr.fst, Pair) and is_aux_keyword(self.env, self.expr.fst.fst, "unquote-splicing"):
            lst = list_to_python_list(ensure_list(self.expr.fst, nullable=True))
            ensure_arity(1, 1, lst[1:], "unquote-splicing")
            if self.depth == 1:
                return Transition(
                    EvalCtrl(self.env, lst[1]),
                    (_QuasiSplicingFrame(self.env, None, self.expr.snd, self.depth), )
                )
            return Transition(
                _QuasiCtrl(self.env, lst[1], self.depth - 1),
                (_QuasiPairFrame(self.env, None, self.expr.snd, self.depth), _QuasiNestFrame(lst[0]))
            )
    
        return Transition(
            _QuasiCtrl(self.env, self.expr.fst, self.depth),
            (_QuasiPairFrame(self.env, None, self.expr.snd, self.depth), )
        )


class _QuasiNestFrame(KontFrame):
    def __init__(self, fst: DataType):
        self.fst = fst

    def resume(self, value):
        return Transition.one_value(make_list([strip_tags(self.fst), value], immutable=True))


class _QuasiSplicingFrame(KontFrame):
    def __init__(self, env: Environment, spliced: list[DataType] | None, tail: DataType | None, depth: int):
        self.env = env
        self.spliced = spliced
        self.tail = tail
        self.depth = depth

    def resume(self, value):
        if self.spliced is None:
            assert self.tail is not None
            return Transition(
                _QuasiCtrl(self.env, self.tail, self.depth),
                (_QuasiSplicingFrame(
                    self.env, 
                    list_to_python_list(ensure_list(value, nullable=True)),
                    None,
                    self.depth
                ), )
            )
        res = value
        for item in reversed(self.spliced):
            res = Pair(item, res)
        return Transition.one_value(res)


class _QuasiPairFrame(KontFrame):
    def __init__(self, env, fst: DataType | None, snd_pending: DataType | None, depth):
        self.env = env
        self.fst = fst
        self.snd_pending = snd_pending
        self.depth = depth

    def resume(self, value):
        if self.fst is None:
            assert self.snd_pending is not None
            return Transition(
                _QuasiCtrl(self.env, self.snd_pending, self.depth),
                (_QuasiPairFrame(self.env, value, None, self.depth), )
            )
        return Transition.one_value(Pair(self.fst, value, immutable=True))


class _QuasiVectorFrame(KontFrame):
    def __init__(self, env: Environment, done: tuple[DataType, ...], pending: tuple[DataType, ...], depth: int):
        self.env = env
        self.done = done
        self.pending = pending
        self.depth = depth

    def resume(self, value):
        done = self.done + (value, )
        return self.next(done)

    def next(self, done) -> Transition:
        if self.pending:
            head, rest = self.pending[0], self.pending[1:]
            if self.depth == 1 and isinstance(head, Pair) and is_aux_keyword(self.env, head.fst, "unquote-splicing"):
                lst = list_to_python_list(ensure_list(head, nullable=True))
                ensure_arity(1, 1, lst[1:], "unquote-splicing")
                return Transition(
                    EvalCtrl(self.env, lst[1]),
                    (_QuasiVectorSpliceFrame(self.env, done, rest, self.depth), ),
                )
            return Transition(
                _QuasiCtrl(self.env, self.pending[0], self.depth),
                (_QuasiVectorFrame(self.env, done, self.pending[1:], self.depth), )
            )
        return Transition.one_value(Vector.literal(list(done)))


class _QuasiVectorSpliceFrame(KontFrame):
    def __init__(self, env: Environment, done: tuple[DataType, ...], pending: tuple[DataType, ...], depth: int):
        self.env = env
        self.done = done
        self.pending = pending
        self.depth = depth

    def resume(self, value):
        items = tuple(list_to_python_list(ensure_list(value, nullable=True)))
        return _QuasiVectorFrame(self.env, self.done, self.pending, self.depth).next(self.done + items)


@special_form("quasiquote", doc=
    "(quasiquote template)\n"
    "\n"
    "Return the value of `template` with `unquote` and `unquote-splicing` parts evaluated.\n"
    "Inside `template`, `(unquote expr)` is replaced by the value of `expr`,\n"
    "and `(unquote-splicing expr)` splices a list value into the surrounding list or vector.\n"
    "See `(help unquote)` and `(help unquote-splicing)` for the auxiliary keywords.\n"
    "Nested `quasiquote` forms increase the quotation level;\n"
    "an `unquote` only takes effect at the matching level.\n"
    "`(quasiquote template)` may also be written with a leading backtick before `template`.")
def _sf_quasiquote(env: Environment, ops: list[DataType]) -> Transition:
    quoted = ensure_arity(1, 1, ops, "quasiquote")[0]
    return Transition(_QuasiCtrl(env, quoted, 1), ())
