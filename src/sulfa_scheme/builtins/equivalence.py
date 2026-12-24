from . import builtin_proc
from ..datatypes.boolean import Boolean
from ..datatypes import eqv, eq, equal


@builtin_proc("eqv?", 2, 2)
def _builtin_eqv(env, op1, op2) -> Boolean:
    return Boolean(eqv(op1, op2))

@builtin_proc("eq?", 2, 2)
def _builtin_eq(env, op1, op2) -> Boolean:
    return Boolean(eq(op1, op2))

@builtin_proc("equal?", 2, 2)
def _builtin_equal(env, op1, op2) -> Boolean:
    return Boolean(equal(op1, op2))