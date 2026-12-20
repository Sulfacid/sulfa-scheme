from . import builtin_proc
from ..datatypes.boolean import Boolean
from ..datatypes.number import Number
from ..datatypes.text import String
from ..datatypes.convert import number2string, string2number


@builtin_proc("number?", 1, 1)
def _builtin_is_number(env, op) -> Boolean:
    return Boolean(isinstance(op, Number))

@builtin_proc("complex?", 1, 1)
def _builtin_is_complex(env, op) -> Boolean:
    return _builtin_is_number(env, op)

@builtin_proc("real?", 1, 1)
def _builtin_is_real(env, op) -> Boolean:
    return Boolean(Boolean.predicate(_builtin_is_complex(env, op)) and op.is_real())

@builtin_proc("rational?", 1, 1)
def _builtin_is_rational(env, op) -> Boolean:
    return _builtin_is_real(env, op)

@builtin_proc("integer?", 1, 1)
def _builtin_is_integer(env, op) -> Boolean:
    return Boolean(Boolean.predicate(_builtin_is_rational(env, op)) and op.is_integer())

@builtin_proc("exact?", 1, 1)
def _builtin_is_exact(env, op) -> Boolean:
    op = Number.ensure_number(op)
    return Boolean(op.is_exact())

@builtin_proc("inexact?", 1, 1)
def _builtin_is_inexact(env, op) -> Boolean:
    return Boolean(not Boolean.predicate(_builtin_is_exact(env, op)))

def _make_cmp(method):
    def _cmp(env, *ops) -> Boolean:
        for op in ops:
            Number.ensure_number(op)
        return Boolean(all([getattr(ops[i], method)(ops[i + 1]) for i in range(len(ops) - 1)]))
    return _cmp

_cmps = {symbol: _make_cmp(method) for symbol, method in (
    ("=", "__eq__"), ("<", "__lt__"), ("<=", "__le__"), (">", "__gt__"), (">=", "__ge__"),
)}
for symbol, fn in _cmps.items():
    builtin_proc(symbol, 2, None)(fn)

@builtin_proc("zero?", 1, 1)
def _builtin_is_zero(env, op) -> Boolean:
    return _cmps["="](env, op, Number.Integer(0))

@builtin_proc("positive?", 1, 1)
def _builtin_is_positive(env, op) -> Boolean:
    return _cmps[">"](env, op, Number.Integer(0))

@builtin_proc("negative?", 1, 1)
def _builtin_is_negative(env, op) -> Boolean:
    return _cmps["<"](env, op, Number.Integer(0))

@builtin_proc("even?", 1, 1)
def _builtin_is_even(env, op) -> Boolean:
    op = Number.ensure_number(op)
    return Boolean(op.is_even())

@builtin_proc("odd?", 1, 1)
def _builtin_is_odd(env, op) -> Boolean:
    op = Number.ensure_number(op)
    return Boolean(op.is_odd())

@builtin_proc("max", 1, None)
def _builtin_max(env, *ops) -> Number:
    ops = [Number.ensure_number(op) for op in ops]
    res: Number | None = None
    res_exact = True
    for op in ops:
        if not op.is_exact():
            res_exact = False
        if res is None or op > res:
            res = op
    assert res is not None
    return Number.to_exact(res) if res_exact else Number.to_inexact(res)

@builtin_proc("min", 1, None)
def _builtin_min(env, *ops) -> Number:
    ops = [Number.ensure_number(op) for op in ops]
    res: Number | None = None
    res_exact = True
    for op in ops:
        if not op.is_exact():
            res_exact = False
        if res is None or op < res:
            res = op
    assert res is not None
    return Number.to_exact(res) if res_exact else Number.to_inexact(res)

@builtin_proc("+", 0, None)
def _builtin_add(env, *ops) -> Number:
    ops = [Number.ensure_number(op) for op in ops]
    res: Number = Number.Integer(0)
    for op in ops:
        res += op
    return res

@builtin_proc("*", 0, None)
def _builtin_mul(env, *ops) -> Number:
    ops = [Number.ensure_number(op) for op in ops]
    res: Number = Number.Integer(1)
    for op in ops:
        res *= op
    return res

@builtin_proc("-", 1, None)
def _builtin_sub(env, *ops) -> Number:
    ops = [Number.ensure_number(op) for op in ops]
    fst, rest = ops[0], ops[1:]
    if rest:
        res: Number = fst
        for op in rest:
            res -= op
        return res
    else:
        return -fst

@builtin_proc("/", 1, None)
def _builtin_div(env, *ops) -> Number:
    ops = [Number.ensure_number(op) for op in ops]
    fst, rest = ops[0], ops[1:]
    if rest:
        res: Number = fst
        for op in rest:
            res /= op
        return res
    else:
        return Number.Integer(1) / fst

@builtin_proc("abs", 1, 1)
def _builtin_abs(env, op) -> Number:
    return Number.ensure_number(op).abs()

@builtin_proc("quotient", 2, 2)
def _builtin_quotient(env, op1, op2) -> Number:
    q, _, __ = Number.ensure_number(op1).qrm(Number.ensure_number(op2))
    return q

@builtin_proc("remainder", 2, 2)
def _builtin_remainder(env, op1, op2) -> Number:
    _, r, __ = Number.ensure_number(op1).qrm(Number.ensure_number(op2))
    return r

@builtin_proc("modulo", 2, 2)
def _builtin_modulo(env, op1, op2) -> Number:
    _, __, m = Number.ensure_number(op1).qrm(Number.ensure_number(op2))
    return m

@builtin_proc("gcd", 0, None)
def _builtin_gcd(env, *ops) -> Number:
    ops = [Number.ensure_number(n) for n in ops]
    return Number.gcd(*ops)

@builtin_proc("lcm", 0, None)
def _builtin_lcm(env, *ops) -> Number:
    ops = [Number.ensure_number(n) for n in ops]
    return Number.lcm(*ops)

@builtin_proc("numerator", 1, 1)
def _builtin_numerator(env, op) -> Number:
    return Number.ensure_number(op).numerator()

@builtin_proc("denominator", 1, 1)
def _builtin_denominator(env, op) -> Number:
    return Number.ensure_number(op).denominator()

@builtin_proc("floor", 1, 1)
def _builtin_floor(env, op) -> Number:
    return Number.ensure_number(op).floor()

@builtin_proc("ceiling", 1, 1)
def _builtin_ceiling(env, op) -> Number:
    return Number.ensure_number(op).ceil()

@builtin_proc("round", 1, 1)
def _builtin_round(env, op) -> Number:
    return Number.ensure_number(op).round()

@builtin_proc("truncate", 1, 1)
def _builtin_truncate(env, op) -> Number:
    return Number.ensure_number(op).trunc()

@builtin_proc("rationalize", 2, 2)
def _builtin_rationalize(env, op1, op2) -> Number:
    return Number.ensure_number(op1).rationalize(Number.ensure_number(op2))

@builtin_proc("exact->inexact", 1, 1)
def _builtin_exact2inexact(env, op) -> Number:
    return Number.to_inexact(Number.ensure_number(op))

@builtin_proc("inexact->exact", 1, 1)
def _builtin_inexact2exact(env, op) -> Number:
    return Number.to_exact(Number.ensure_number(op))

@builtin_proc("number->string", 1, 2)
def _builtin_number2string(env, num, radix=None) -> String:
    num = Number.ensure_number(num)
    if radix is None:
        return number2string(num)
    return number2string(num, Number.ensure_integer(radix).to_python_int())

@builtin_proc("string->number", 1, 2)
def _builtin_string2number(env, string, radix=None) -> Number:
    string = String.ensure_string(string)
    if radix is None:
        return string2number(string)
    return string2number(string, Number.ensure_integer(radix).to_python_int())
