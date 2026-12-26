from . import builtin_proc
from ..datatypes.boolean import Boolean
from ..datatypes import eqv, eq, equal


@builtin_proc("eqv?", 2, 2, display_params=("obj1", "obj2"), doc=
    "Return `#t` if `obj1` and `obj2` are equivalent, otherwise return `#f`.\n"
    "Numbers are compared by value and exactness, and characters by character value;\n"
    "pairs, vectors, strings, and procedures are compared by identity.")
def _builtin_eqv(env, op1, op2) -> Boolean:
    return Boolean(eqv(op1, op2))

@builtin_proc("eq?", 2, 2, display_params=("obj1", "obj2"), doc=
    "Return `#t` if `obj1` and `obj2` are the same object, otherwise return `#f`.")
def _builtin_eq(env, op1, op2) -> Boolean:
    return Boolean(eq(op1, op2))

@builtin_proc("equal?", 2, 2, display_params=("obj1", "obj2"), doc=
    "Return `#t` if `obj1` and `obj2` are structurally equal, otherwise return `#f`.\n"
    "Pairs, vectors, and strings are compared recursively by their elements.")
def _builtin_equal(env, op1, op2) -> Boolean:
    return Boolean(equal(op1, op2))