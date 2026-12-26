from . import builtin_proc
from ..datatypes.boolean import Boolean
from ..datatypes.number import Number
from ..datatypes.text import String
from ..datatypes.convert import number2string, string2number
from ..exception import InvalidValue


@builtin_proc("number?", 1, 1, display_params=("obj",), doc=
    "Return `#t` if `obj` is a number, otherwise return `#f`.")
def _builtin_is_number(env, op) -> Boolean:
    return Boolean(isinstance(op, Number))

@builtin_proc("complex?", 1, 1, display_params=("obj",), doc=
    "Return `#t` if `obj` is a complex number, otherwise return `#f`.")
def _builtin_is_complex(env, op) -> Boolean:
    return _builtin_is_number(env, op)

@builtin_proc("real?", 1, 1, display_params=("obj",), doc=
    "Return `#t` if `obj` is a real number, otherwise return `#f`.")
def _builtin_is_real(env, op) -> Boolean:
    return Boolean(Boolean.predicate(_builtin_is_complex(env, op)) and op.is_real())

@builtin_proc("rational?", 1, 1, display_params=("obj",), doc=
    "Return `#t` if `obj` is a rational number, otherwise return `#f`.")
def _builtin_is_rational(env, op) -> Boolean:
    return _builtin_is_real(env, op)

@builtin_proc("integer?", 1, 1, display_params=("obj",), doc=
    "Return `#t` if `obj` is an integer, otherwise return `#f`.")
def _builtin_is_integer(env, op) -> Boolean:
    return Boolean(Boolean.predicate(_builtin_is_rational(env, op)) and op.is_integer())

@builtin_proc("exact?", 1, 1, display_params=("z",), doc=
    "Return `#t` if `z` is an exact number, otherwise return `#f`.\n"
    "It is an error if `z` is not a number.")
def _builtin_is_exact(env, op) -> Boolean:
    op = Number.ensure_number(op)
    return Boolean(op.is_exact())

@builtin_proc("inexact?", 1, 1, display_params=("z",), doc=
    "Return `#t` if `z` is an inexact number, otherwise return `#f`.\n"
    "It is an error if `z` is not a number.")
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
_cmp_docs = {
    "=": "Return `#t` if all `obj ...` are numerically equal, otherwise return `#f`.\n"
         "It is an error if any argument is not a number.",
    "<": "Return `#t` if the `obj ...` are monotonically increasing, otherwise return `#f`.\n"
         "It is an error if any argument is not a real number.",
    "<=": "Return `#t` if the `obj ...` are monotonically nondecreasing, otherwise return `#f`.\n"
          "It is an error if any argument is not a real number.",
    ">": "Return `#t` if the `obj ...` are monotonically decreasing, otherwise return `#f`.\n"
         "It is an error if any argument is not a real number.",
    ">=": "Return `#t` if the `obj ...` are monotonically nonincreasing, otherwise return `#f`.\n"
          "It is an error if any argument is not a real number.",
}
for symbol, fn in _cmps.items():
    builtin_proc(symbol, 2, None, display_params=("obj1", "obj2", "..."), doc=_cmp_docs[symbol])(fn)

@builtin_proc("zero?", 1, 1, display_params=("z",), doc=
    "Return `#t` if `z` is numerically equal to zero, otherwise return `#f`.\n"
    "It is an error if `z` is not a number.")
def _builtin_is_zero(env, op) -> Boolean:
    return _cmps["="](env, op, Number.Integer(0))

@builtin_proc("positive?", 1, 1, display_params=("z",), doc=
    "Return `#t` if `z` is strictly greater than zero, otherwise return `#f`.\n"
    "It is an error if `z` is not a real number.")
def _builtin_is_positive(env, op) -> Boolean:
    return _cmps[">"](env, op, Number.Integer(0))

@builtin_proc("negative?", 1, 1, display_params=("z",), doc=
    "Return `#t` if `z` is strictly less than zero, otherwise return `#f`.\n"
    "It is an error if `z` is not a real number.")
def _builtin_is_negative(env, op) -> Boolean:
    return _cmps["<"](env, op, Number.Integer(0))

@builtin_proc("even?", 1, 1, display_params=("n",), doc=
    "Return `#t` if `n` is an even integer, otherwise return `#f`.\n"
    "It is an error if `n` is not an integer.")
def _builtin_is_even(env, op) -> Boolean:
    op = Number.ensure_number(op)
    return Boolean(op.is_even())

@builtin_proc("odd?", 1, 1, display_params=("n",), doc=
    "Return `#t` if `n` is an odd integer, otherwise return `#f`.\n"
    "It is an error if `n` is not an integer.")
def _builtin_is_odd(env, op) -> Boolean:
    op = Number.ensure_number(op)
    return Boolean(op.is_odd())

@builtin_proc("max", 1, None, display_params=("obj", "..."), doc=
    "Return the maximum of `obj ...`.\n"
    "If any argument is inexact, the result is inexact.\n"
    "It is an error if any argument is not a real number.")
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

@builtin_proc("min", 1, None, display_params=("obj", "..."), doc=
    "Return the minimum of `obj ...`.\n"
    "If any argument is inexact, the result is inexact.\n"
    "It is an error if any argument is not a real number.")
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

@builtin_proc("+", 0, None, display_params=("obj", "..."), doc=
    "Return the sum of `obj ...`.\n"
    "Return `0` if no argument is given.")
def _builtin_add(env, *ops) -> Number:
    ops = [Number.ensure_number(op) for op in ops]
    res: Number = Number.Integer(0)
    for op in ops:
        res += op
    return res

@builtin_proc("*", 0, None, display_params=("obj", "..."), doc=
    "Return the product of `obj ...`.\n"
    "Return `1` if no argument is given.")
def _builtin_mul(env, *ops) -> Number:
    ops = [Number.ensure_number(op) for op in ops]
    res: Number = Number.Integer(1)
    for op in ops:
        res *= op
    return res

@builtin_proc("-", 1, None, display_params=("obj", "..."), doc=
    "Return the difference of `obj ...`, associating to the left.\n"
    "With one argument, return the additive inverse of `obj`.")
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

@builtin_proc("/", 1, None, display_params=("obj", "..."), doc=
    "Return the quotient of `obj ...`, associating to the left.\n"
    "With one argument, return the multiplicative inverse of `obj`.\n"
    "It is an error if any divisor is zero.")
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

@builtin_proc("abs", 1, 1, display_params=("x",), doc=
    "Return the absolute value of `x`.\n"
    "It is an error if `x` is not a real number.")
def _builtin_abs(env, op) -> Number:
    return Number.ensure_number(op).abs()

@builtin_proc("quotient", 2, 2, display_params=("n1", "n2"), doc=
    "Return the quotient of `n1` divided by `n2`, truncated toward zero.\n"
    "It is an error if either argument is not an integer or if `n2` is zero.")
def _builtin_quotient(env, op1, op2) -> Number:
    q, _, __ = Number.ensure_number(op1).qrm(Number.ensure_number(op2))
    return q

@builtin_proc("remainder", 2, 2, display_params=("n1", "n2"), doc=
    "Return the remainder of `n1` divided by `n2`.\n"
    "The result has the same sign as `n1`.\n"
    "It is an error if either argument is not an integer or if `n2` is zero.")
def _builtin_remainder(env, op1, op2) -> Number:
    _, r, __ = Number.ensure_number(op1).qrm(Number.ensure_number(op2))
    return r

@builtin_proc("modulo", 2, 2, display_params=("n1", "n2"), doc=
    "Return the modulo of `n1` and `n2`.\n"
    "The result has the same sign as `n2`.\n"
    "It is an error if either argument is not an integer or if `n2` is zero.")
def _builtin_modulo(env, op1, op2) -> Number:
    _, __, m = Number.ensure_number(op1).qrm(Number.ensure_number(op2))
    return m

@builtin_proc("gcd", 0, None, display_params=("n", "..."), doc=
    "Return the greatest common divisor of `n ...`.\n"
    "The result is exact if all arguments are exact, otherwise it is inexact.\n"
    "Return `0` if no argument is given.\n"
    "It is an error if any argument is not an integer.")
def _builtin_gcd(env, *ops) -> Number:
    ops = [Number.ensure_number(n) for n in ops]
    return Number.gcd(*ops)

@builtin_proc("lcm", 0, None, display_params=("n", "..."), doc=
    "Return the least common multiple of `n ...`.\n"
    "The result is exact if all arguments are exact, otherwise it is inexact.\n"
    "Return `1` if no argument is given.\n"
    "It is an error if any argument is not an integer.")
def _builtin_lcm(env, *ops) -> Number:
    ops = [Number.ensure_number(n) for n in ops]
    return Number.lcm(*ops)

@builtin_proc("numerator", 1, 1, display_params=("q",), doc=
    "Return the numerator of `q` as if `q` were represented as a fraction in lowest terms.\n"
    "The result is exact if `q` is exact, otherwise it is inexact.\n"
    "It is an error if `q` is not rational.")
def _builtin_numerator(env, op) -> Number:
    return Number.ensure_number(op).numerator()

@builtin_proc("denominator", 1, 1, display_params=("q",), doc=
    "Return the denominator of `q` as if `q` were represented as a fraction in lowest terms.\n"
    "The denominator is always positive.\n"
    "The result is exact if `q` is exact, otherwise it is inexact.\n"
    "It is an error if `q` is not rational.")
def _builtin_denominator(env, op) -> Number:
    return Number.ensure_number(op).denominator()

@builtin_proc("floor", 1, 1, display_params=("x",), doc=
    "Return the largest integer not greater than `x`.\n"
    "The result has the same exactness as `x`.\n"
    "It is an error if `x` is not a real number.")
def _builtin_floor(env, op) -> Number:
    return Number.ensure_number(op).floor()

@builtin_proc("ceiling", 1, 1, display_params=("x",), doc=
    "Return the smallest integer not less than `x`.\n"
    "The result has the same exactness as `x`.\n"
    "It is an error if `x` is not a real number.")
def _builtin_ceiling(env, op) -> Number:
    return Number.ensure_number(op).ceil()

@builtin_proc("round", 1, 1, display_params=("x",), doc=
    "Return the closest integer to `x`, rounding to even when `x` is halfway between two integers.\n"
    "The result has the same exactness as `x`.\n"
    "It is an error if `x` is not a real number.")
def _builtin_round(env, op) -> Number:
    return Number.ensure_number(op).round()

@builtin_proc("truncate", 1, 1, display_params=("x",), doc=
    "Return the integer closest to `x` whose absolute value is not greater than that of `x`.\n"
    "The result has the same exactness as `x`.\n"
    "It is an error if `x` is not a real number.")
def _builtin_truncate(env, op) -> Number:
    return Number.ensure_number(op).trunc()

@builtin_proc("rationalize", 2, 2, display_params=("x", "y"), doc=
    "Return the simplest rational number differing from `x` by no more than `y`.\n"
    "`y` must be a non-negative real number.\n"
    "The result is exact if both `x` and `y` are exact, otherwise it is inexact.")
def _builtin_rationalize(env, op1, op2) -> Number:
    return Number.ensure_number(op1).rationalize(Number.ensure_number(op2))

@builtin_proc("exact->inexact", 1, 1, display_params=("z",), doc=
    "Return the closest inexact number to `z`.\n"
    "It is an error if `z` is not a number.")
def _builtin_exact2inexact(env, op) -> Number:
    return Number.to_inexact(Number.ensure_number(op))

@builtin_proc("inexact->exact", 1, 1, display_params=("z",), doc=
    "Return the exact number that is numerically closest to `z`.\n"
    "It is an error if `z` is not a number.")
def _builtin_inexact2exact(env, op) -> Number:
    return Number.to_exact(Number.ensure_number(op))

@builtin_proc("number->string", 1, 2, display_params=("z", "[radix]"), doc=
    "Return a string representing `z` in the given `radix`.\n"
    "`radix` must be an exact integer equal to `2`, `8`, `10`, or `16`, and defaults to `10`.\n"
    "It is an error if `z` is not a number or if it cannot be represented in `radix`.")
def _builtin_number2string(env, num, radix=None) -> String:
    num = Number.ensure_number(num)
    if radix is None:
        return number2string(num)
    radix = Number.ensure_integer(radix)
    if not radix.is_exact() or radix.to_python_int() not in (2, 8, 10, 16):
        raise InvalidValue("radix must be exact and only be 2, 8, 10 or 16")
    return number2string(num, radix.to_python_int())

@builtin_proc("string->number", 1, 2, display_params=("string", "[radix]"), doc=
    "Return the number represented by `string` in the given `radix`.\n"
    "It is an error if `string` is not a valid number in that radix.\n"
    "`radix` must be an exact integer equal to `2`, `8`, `10`, or `16`, and defaults to `10`.\n"
    "It is an error if `radix` is not one of these values.")
def _builtin_string2number(env, string, radix=None) -> Number:
    string = String.ensure_string(string)
    if radix is None:
        return string2number(string)
    radix = Number.ensure_integer(radix)
    if not radix.is_exact() or radix.to_python_int() not in (2, 8, 10, 16):
        raise InvalidValue("radix must be exact and only be 2, 8, 10 or 16")
    return string2number(string, radix.to_python_int())
