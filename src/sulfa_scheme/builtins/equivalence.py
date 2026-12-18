from . import builtin_proc
from ..datatypes import scheme_eqv, scheme_eq, scheme_equal
from ..datatypes.boolean import Boolean


@builtin_proc("eqv?", 2, 2)
def _builtin_eqv(env, op1, op2) -> Boolean:
    return Boolean(scheme_eqv(op1, op2))

@builtin_proc("eq?", 2, 2)
def _builtin_eq(env, op1, op2) -> Boolean:
    return Boolean(scheme_eq(op1, op2))

@builtin_proc("equal?", 2, 2)
def _builtin_equal(env, op1, op2) -> Boolean:
    return Boolean(scheme_equal(op1, op2))