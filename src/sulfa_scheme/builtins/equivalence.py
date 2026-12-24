from . import builtin_proc
from ..datatypes.boolean import Boolean


@builtin_proc("eqv?", 2, 2)
def _builtin_eqv(env, op1, op2) -> Boolean:
    return Boolean(op1.eqv(op2))

@builtin_proc("eq?", 2, 2)
def _builtin_eq(env, op1, op2) -> Boolean:
    return Boolean(op1.eq(op2))

@builtin_proc("equal?", 2, 2)
def _builtin_equal(env, op1, op2) -> Boolean:
    return Boolean(op1.equal(op2))