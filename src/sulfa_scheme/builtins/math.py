from . import builtin_proc
from ..datatypes.number import Number
from ..exception import NumberError
from fractions import Fraction
import cmath
import math


def _to_float(val: Fraction | float) -> float:
    try:
        return float(val)
    except OverflowError:
        raise NumberError("numeric overflow")


def _to_complex(z: Number) -> complex:
    return complex(_to_float(z.real), _to_float(z.imag))


def _from_complex(z: complex) -> Number:
    return Number(z.real, z.imag)


def _complex_unary(fn, z) -> Number:
    z = Number.ensure_number(z)
    try:
        return _from_complex(fn(_to_complex(z)))
    except OverflowError:
        raise NumberError("numeric overflow")
    except ValueError as exc:
        raise NumberError(str(exc))


def _exact_sqrt_fraction(val: Fraction) -> Fraction | None:
    if val < 0:
        return None
    rn = math.isqrt(val.numerator)
    rd = math.isqrt(val.denominator)
    if rn * rn == val.numerator and rd * rd == val.denominator:
        return Fraction(rn, rd)
    return None


def _integer_power_exact(base: Number, exp: int) -> Number:
    result = Number.Integer(1)
    factor = base
    n = abs(exp)
    while n:
        if n & 1:
            result = result * factor
        n >>= 1
        if n:
            factor = factor * factor
    if exp < 0:
        return Number.Integer(1) / result
    return result


@builtin_proc("exp", 1, 1, display_params=("z",), doc=
    "Return the exponential of `z`.")
def _builtin_exp(env, z) -> Number:
    return _complex_unary(cmath.exp, z)

@builtin_proc("log", 1, 1, display_params=("z",), doc=
    "Return the natural logarithm of `z`.\n"
    "It is an error if `z` is zero.")
def _builtin_log(env, z) -> Number:
    z = Number.ensure_number(z)
    if z.real == 0 and z.imag == 0:
        raise NumberError("logarithm of zero")
    return _complex_unary(cmath.log, z)

@builtin_proc("sin", 1, 1, display_params=("z",), doc=
    "Return the sine of `z`, where `z` is in radians.")
def _builtin_sin(env, z) -> Number:
    return _complex_unary(cmath.sin, z)

@builtin_proc("cos", 1, 1, display_params=("z",), doc=
    "Return the cosine of `z`, where `z` is in radians.")
def _builtin_cos(env, z) -> Number:
    return _complex_unary(cmath.cos, z)

@builtin_proc("tan", 1, 1, display_params=("z",), doc=
    "Return the tangent of `z`, where `z` is in radians.")
def _builtin_tan(env, z) -> Number:
    return _complex_unary(cmath.tan, z)

@builtin_proc("asin", 1, 1, display_params=("z",), doc=
    "Return the arcsine of `z`.")
def _builtin_asin(env, z) -> Number:
    return _complex_unary(cmath.asin, z)

@builtin_proc("acos", 1, 1, display_params=("z",), doc=
    "Return the arccosine of `z`.")
def _builtin_acos(env, z) -> Number:
    return _complex_unary(cmath.acos, z)

@builtin_proc("atan", 1, 2, display_params=("y", "[x]"), doc=
    "With one argument, return the arctangent of `y`.\n"
    "With two arguments, return the arctangent of `y` divided by `x`.\n"
    "The result is in radians, in the range from -pi to pi.")
def _builtin_atan(env, op1, op2=None) -> Number:
    if op2 is None:
        return _complex_unary(cmath.atan, op1)
    y = Number.ensure_real(op1)
    x = Number.ensure_real(op2)
    res = math.atan2(_to_float(y.real), _to_float(x.real))
    if res == -math.pi:
        res = math.pi
    return Number(res)

@builtin_proc("sqrt", 1, 1, display_params=("z",), doc=
    "Return the principal square root of `z`.\n"
    "The result is exact if `z` is exact and its square root is rational;\n"
    "otherwise it is inexact.")
def _builtin_sqrt(env, z) -> Number:
    z = Number.ensure_number(z)
    if not z.is_real():
        return _from_complex(cmath.sqrt(_to_complex(z)))
    val = z.real
    if isinstance(val, Fraction):
        root = _exact_sqrt_fraction(abs(val))
        if root is not None:
            if val >= 0:
                return Number(root)
            return Number(Fraction(0), root)
    val_f = _to_float(val)
    if val_f >= 0:
        return Number(math.sqrt(val_f))
    return _from_complex(cmath.sqrt(complex(val_f, 0.0)))

@builtin_proc("expt", 2, 2, display_params=("z1", "z2"), doc=
    "Return `z1` raised to the power `z2`.\n"
    "`0` raised to `0` is `1`, and `0` raised to any other value is `0`.")
def _builtin_expt(env, z1, z2) -> Number:
    z1 = Number.ensure_number(z1)
    z2 = Number.ensure_number(z2)
    if z1.real == 0 and z1.imag == 0:
        exact = z1.is_exact() and z2.is_exact()
        if z2.real == 0 and z2.imag == 0:
            return Number.Integer(1, exact)
        return Number.Integer(0, exact)
    if z2.real == 0 and z2.imag == 0:
        return Number.Integer(1, z1.is_exact() and z2.is_exact())
    if z2.is_real() and z2.is_integer():
        n = z2.to_python_int()
        if z1.is_exact() and z2.is_exact():
            if z1.is_real():
                return Number(Fraction(z1.real) ** n)
            return _integer_power_exact(z1, n)
        if z1.is_real():
            try:
                return Number(_to_float(z1.real) ** n)
            except OverflowError:
                raise NumberError("numeric overflow")
        try:
            return _from_complex(_to_complex(z1) ** n)
        except OverflowError:
            raise NumberError("numeric overflow")
    base = _to_complex(z1)
    exponent = _to_complex(z2)
    try:
        return _from_complex(cmath.exp(exponent * cmath.log(base)))
    except OverflowError:
        raise NumberError("numeric overflow")
    except ValueError as exc:
        raise NumberError(str(exc))

@builtin_proc("make-rectangular", 2, 2, display_params=("x", "y"), doc=
    "Return the complex number with real part `x` and imaginary part `y`.")
def _builtin_make_rectangular(env, real, imag) -> Number:
    real = Number.ensure_real(real)
    imag = Number.ensure_real(imag)
    return Number(real.real, imag.real)

@builtin_proc("make-polar", 2, 2, display_params=("r", "theta"), doc=
    "Return the complex number with magnitude `r` and angle `theta` (in radians).")
def _builtin_make_polar(env, mag, angle) -> Number:
    mag = Number.ensure_real(mag)
    angle = Number.ensure_real(angle)
    exact = mag.is_exact() and angle.is_exact()
    if mag.real == 0:
        return Number(Fraction(0) if exact else 0.0)
    if angle.real == 0:
        return Number(mag.real if exact else _to_float(mag.real))
    r = _to_float(mag.real)
    theta = _to_float(angle.real)
    return Number(r * math.cos(theta), r * math.sin(theta))

@builtin_proc("real-part", 1, 1, display_params=("z",), doc=
    "Return the real part of `z`.")
def _builtin_real_part(env, z) -> Number:
    z = Number.ensure_number(z)
    return Number(z.real)

@builtin_proc("imag-part", 1, 1, display_params=("z",), doc=
    "Return the imaginary part of `z`.")
def _builtin_imag_part(env, z) -> Number:
    z = Number.ensure_number(z)
    return Number(z.imag)

@builtin_proc("magnitude", 1, 1, display_params=("z",), doc=
    "Return the magnitude (absolute value) of `z`.")
def _builtin_magnitude(env, z) -> Number:
    z = Number.ensure_number(z)
    if z.is_real():
        return Number(abs(z.real))
    if z.is_exact():
        sum_sq = Fraction(z.real) ** 2 + Fraction(z.imag) ** 2
        root = _exact_sqrt_fraction(sum_sq)
        if root is not None:
            return Number(root)
    return Number(math.hypot(_to_float(z.real), _to_float(z.imag)))

@builtin_proc("angle", 1, 1, display_params=("z",), doc=
    "Return the angle of `z` in radians.")
def _builtin_angle(env, z) -> Number:
    z = Number.ensure_number(z)
    if z.imag == 0 and z.real > 0:
        return Number.Integer(0, z.is_exact())
    res = math.atan2(_to_float(z.imag), _to_float(z.real))
    if res == -math.pi:
        res = math.pi
    return Number(res)
