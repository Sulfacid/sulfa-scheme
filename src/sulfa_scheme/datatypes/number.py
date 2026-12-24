from __future__ import annotations
from . import DataType, SelfEvaluating
from ..exception import TypeMismatch, NumberError, InvalidValue


from fractions import Fraction
import math


class Number(SelfEvaluating):
    TYPENAME = "number"

    def __init__(self, real: Fraction | float, imag: Fraction | float = Fraction(0)):
        if (isinstance(real, float) and not math.isfinite(real)) or \
            (isinstance(imag, float) and not math.isfinite(imag)):
            raise NumberError("numeric overflow")
        if isinstance(real, int):
            real = Fraction(real)
        if isinstance(imag, int):
            imag = Fraction(imag)
        if imag == 0:
            if isinstance(real, float) or isinstance(imag, float):
                real = float(real)
            imag = Fraction(0)
        self.real: Fraction | float = real
        self.imag: Fraction | float = imag

    @classmethod
    def Integer(cls, integer: int, exact=True) -> Number:
        return cls(Fraction(integer) if exact else float(integer))

    def textualize(self, radix):
        assert radix in (2, 8, 10, 16)
        if radix != 10 and not self.is_exact():
            raise InvalidValue(f"inexact number cannot convert to string in radix {radix}")
        real_part = _textualize_frac_or_float(self.real, radix)
        if isinstance(self.imag, Fraction) and self.imag == 0:
            return real_part

        infix = '+' if self.imag >= 0 else '-'
        return f"{real_part}{infix}{_textualize_frac_or_float(abs(self.imag), radix)}i"

    def render(self):
        return self.textualize(10)

    def eqv_key(self) -> tuple:
        return ("number", self.real, self.imag, self.is_exact())

    def is_exact(self):
        return isinstance(self.real, Fraction) and isinstance(self.imag, Fraction)

    def is_real(self) -> bool:
        return self.imag == 0

    def is_integer(self) -> bool:
        return self.is_real() and self == self.round()

    @staticmethod
    def ensure_number(val: DataType) -> Number:
        if not isinstance(val, Number):
            raise TypeMismatch("number", val)
        return val

    @staticmethod
    def ensure_real(val: DataType) -> Number:
        if not isinstance(val, Number) or not val.is_real():
            raise TypeMismatch("real", val)
        return val

    @staticmethod
    def ensure_integer(val: DataType) -> Number:
        if not isinstance(val, Number) or not val.is_integer():
            raise TypeMismatch("integer", val)
        return val

    @staticmethod
    def to_exact(num: Number) -> Number:
        if num.is_exact():
            return num
        return Number(Fraction(num.real), Fraction(num.imag))

    @staticmethod
    def to_inexact(num: Number) -> Number:
        if not num.is_exact():
            return num
        if num.is_real():
            return Number(float(num.real), Fraction(0))
        else:
            return Number(float(num.real), float(num.imag))

    def to_python_int(self) -> int:
        assert self.is_integer()
        return int(self.real)

    def to_python_real(self) -> Fraction | float:
        assert self.is_real()
        return self.real

    def __eq__(self, other) -> bool:
        if not isinstance(other, Number):
            return NotImplemented
        return self.real == other.real and self.imag == other.imag

    def __lt__(self, other) -> bool:
        if not isinstance(other, Number):
            return NotImplemented
        Number.ensure_real(self)
        Number.ensure_real(other)
        return self.real < other.real

    def __le__(self, other) -> bool:
        return self == other or self < other

    def __gt__(self, other) -> bool:
        return not self <= other

    def __ge__(self, other) -> bool:
        return not self < other

    def __hash__(self):
        return hash((self.real, self.imag))

    def is_even(self):
        Number.ensure_integer(self)
        return self.real % 2 == 0

    def is_odd(self):
        return not self.is_even()

    def __add__(self, other):
        return Number(self.real + other.real, self.imag + other.imag)

    def __mul__(self, other):
        return Number(
            self.real * other.real - self.imag * other.imag, 
            self.real * other.imag + self.imag * other.real
        )

    def __sub__(self, other):
        return Number(self.real - other.real, self.imag - other.imag)

    def __truediv__(self, other):
        den = (other.real * other.real + other.imag * other.imag)
        if den == 0:
            raise NumberError("division by zero")
        return Number(
            (self.real * other.real + self.imag * other.imag) / den,
            (self.imag * other.real - self.real * other.imag) / den,
        )

    def __neg__(self):
        return Number.Integer(0) - self

    def abs(self) -> Number:
        Number.ensure_real(self)
        if self < Number.Integer(0):
            return -self
        return self

    def round(self) -> Number:
        Number.ensure_real(self)
        return Number.Integer(round(self.real), self.is_exact())

    def floor(self) -> Number:
        Number.ensure_real(self)
        return Number.Integer(math.floor(self.real), self.is_exact())

    def ceil(self) -> Number:
        Number.ensure_real(self)
        return Number.Integer(math.ceil(self.real), self.is_exact())

    def trunc(self) -> Number:
        Number.ensure_real(self)
        return Number.Integer(math.trunc(self.real), self.is_exact())

    def qrm(self, other) -> tuple[Number, Number, Number]:
        Number.ensure_integer(self)
        Number.ensure_integer(other)
        quotient: Number = self / other
        zero = Number.Integer(0, self.is_exact() and other.is_exact())
        if quotient.is_integer():
            return quotient, zero, zero
        quotient = quotient.trunc()
        flag = self - quotient * other
        if (self > zero) == (other > zero):
            return quotient, flag, flag
        else:
            return quotient, flag, flag + other

    @staticmethod
    def gcd(*numbers: Number) -> Number:
        if not numbers:
            return Number.Integer(0)
        lst = [Number.ensure_integer(n) for n in numbers]
        res = math.gcd(*[n.to_python_int() for n in lst])
        return Number.Integer(res, all(n.is_exact() for n in lst))

    @staticmethod
    def lcm(*numbers: Number) -> Number:
        if not numbers:
            return Number.Integer(1)
        lst = [Number.ensure_integer(n) for n in numbers]
        res = math.lcm(*[n.to_python_int() for n in lst])
        return Number.Integer(res, all(n.is_exact() for n in lst))

    def numerator(self) -> Number:
        Number.ensure_real(self)
        return Number.Integer(Fraction(self.real).numerator, self.is_exact())

    def denominator(self) -> Number:
        Number.ensure_real(self)
        return Number.Integer(Fraction(self.real).denominator, self.is_exact())

    def rationalize(self, tolerance: Number) -> Number:
        Number.ensure_real(self)
        Number.ensure_real(tolerance)
        if tolerance < Number.Integer(0):
            raise InvalidValue("tolerance must be a non-negative real")
        res_exact = self.is_exact() and tolerance.is_exact()
        xr = self.real if isinstance(self.real, Fraction) else Fraction(self.real)
        yr = tolerance.real if isinstance(tolerance.real, Fraction) else Fraction(tolerance.real)
        res = _simplest_rational(xr - yr, xr + yr)
        return Number(res if res_exact else float(res))

    def _do_equal(self, other, seen):
        if not isinstance(other, Number):
            return False
        return self.eqv_key() == other.eqv_key()


def _simplest_rational(lo: Fraction, hi: Fraction) -> Fraction:
    if lo > hi:
        lo, hi = hi, lo
    if lo == hi:
        return lo
    if lo <= 0 <= hi:
        return Fraction(0)
    if hi < 0:
        return -_simplest_rational(-hi, -lo)

    n = lo.numerator // lo.denominator
    if lo == n:
        return Fraction(n)
    if hi >= n + 1:
        return Fraction(n + 1)

    # n < lo <= hi < n + 1
    # r = n + 1/t
    # [1/(hi-n), 1/(lo-n)]
    return Fraction(n) + 1 / _simplest_rational(
        1 / (hi - n), 1 / (lo - n)
    )

def _i2s_w_radix(num: int, radix: int) -> str:
    assert radix in (2, 8, 10, 16)
    if radix == 10:
        return str(num)
    sign = "-" if num < 0 else ""
    digits = format(abs(num), {2: "b", 8: "o", 16: "x"}[radix])
    return sign + digits

def _textualize_frac_or_float(val: Fraction | float, radix: int) -> str:
    assert radix in (2, 8, 10, 16)
    if isinstance(val, Fraction):
        if val.denominator == 1:
            return _i2s_w_radix(val.numerator, radix)
        return _i2s_w_radix(val.numerator, radix) + '/' + _i2s_w_radix(val.denominator, radix)
    assert radix == 10
    return str(val)
