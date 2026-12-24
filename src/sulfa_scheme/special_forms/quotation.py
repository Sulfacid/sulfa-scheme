from . import special_form, ensure_arity, is_aux_keyword
from ..environment import Environment
from ..datatypes import DataType
from ..datatypes.container import Pair, Vector, ensure_list, list_to_python_list, make_list
from ..evaluator import Transition


from typing import Sequence


@special_form("quote")
def _sf_quote(env: Environment, ops: Sequence[DataType]) -> Transition:
    ensure_arity(1, 1, ops, "quote")
    return Transition.value(ops[0])


def _handle_quasi(env: Environment, quoted: DataType, quasi_depth: int) -> Transition:
    if isinstance(quoted, Vector):
        lst = quoted.to_python_list()
        assert all(e is not None for e in lst)
        return Vector.literal(
            [_handle_quasi(env, e, quasi_depth) for e in cast(list[DataType], lst)]
        )
    
    if not isinstance(quoted, Pair):
        return Transition.value(quoted)
    
    if is_aux_keyword(env, quoted.fst, "quasiquote"):
        lst = list_to_python_list(ensure_list(quoted, nullable=True))
        ensure_arity(1, 1, lst[1:], "quasiquote")
        return make_list([lst[0], _handle_quasi(env, lst[1], quasi_depth+1)], immutable=True)
    is_unquote = is_aux_keyword(env, quoted.fst, "unquote")
    is_unquote_splicing = is_aux_keyword(env, quoted.fst, "unquote-splicing")
    if is_unquote or is_unquote_splicing:
        lst = list_to_python_list(ensure_list(quoted, nullable=True))
        ensure_arity(1, 1, lst[1:], "unquote" if is_unquote else "unquote-splicing")
        if quasi_depth == 1:
            return scheme_evaluate(env, lst[1])
        return make_list([lst[0], _handle_quasi(env, lst[1], quasi_depth-1)], immutable=True)
    if isinstance(quoted.fst, Pair) and is_aux_keyword(env, quoted.fst.fst, "unquote-splicing"):
        lst = list_to_python_list(ensure_list(quoted.fst, nullable=True))
        ensure_arity(1, 1, lst[1:], "unquote-splicing")
        if quasi_depth == 1:
            spliced = list_to_python_list(
                ensure_list(scheme_evaluate(env, lst[1]), nullable=True)
            )
            tail =_handle_quasi(env, quoted.snd, quasi_depth)
            for item in reversed(spliced):
                tail = Pair(item, tail)
            return tail
        return Pair(
            make_list([lst[0], _handle_quasi(env, lst[1], quasi_depth - 1)], immutable=True),
            _handle_quasi(env, quoted.snd, quasi_depth),
            immutable=True,
        )

    return Pair(
        _handle_quasi(env, quoted.fst, quasi_depth),
        _handle_quasi(env, quoted.snd, quasi_depth),
        immutable=True
    )


@special_form("quasiquote")
def _sf_quasiquote(env: Environment, ops: list[DataType]) -> Transition:
    quoted = ensure_arity(1, 1, ops, "quasiquote")[0]
    return _handle_quasi(env, quoted, 1)
