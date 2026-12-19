from .datatypes.number import Number
from fractions import Fraction
import re
import math


_RADIX_DIGITS = {
    2: "01",
    8: "01234567",
    10: "0123456789",
    16: "0123456789abcdef"
}

_RADIX_TABLE = {"b": 2, "o": 8, "d": 10, "x": 16}
_EXACTNESS_TABLE = {"i": False, "e": True}

def parse_number(token: str, radix: int=10) -> Number | None:
    s = token.lower()

    exactness = None
    seen_radix = False
    seen_exactness = False
    i = 0
    while i < len(s) and s[i] == "#":
        if i + 1 >= len(s):
            return None
        c = s[i+1]
        if c in _RADIX_TABLE:
            if seen_radix: return None
            seen_radix = True
            radix = _RADIX_TABLE[c]
        elif c in _EXACTNESS_TABLE:
            if seen_exactness: return None
            seen_exactness = True
            exactness = _EXACTNESS_TABLE[c]
        else:
            return None
        i += 2
    return _parse_complex(s[i:], radix, exactness)


def _parse_complex(s: str, radix: int=10, exactness: bool | None=None) -> Number | None:
    if "@" in s[1:-1]:
        magnitude_s, angle_s = s.split("@")
        magnitude, resta = _scan_real(magnitude_s, radix=radix, unsigned=False, exactness=exactness)
        angle, restb = _scan_real(angle_s, radix=radix, unsigned=False, exactness=exactness)
        if (magnitude is not None and not resta) and (angle is not None and not restb):
            real = (float if exactness is None or not exactness else Fraction)(magnitude * math.cos(angle))
            imag = (float if exactness is None or not exactness else Fraction)(magnitude * math.sin(angle))
            return Number(real, imag)
    # +i, -i
    if s == "+i":
        return Number(Fraction(0), Fraction(1)) if exactness is None or exactness else Number(float(0), float(1))
    if s == "-i":
        return Number(Fraction(0), Fraction(-1)) if exactness is None or exactness else Number(float(0), float(-1))
    
    real: Fraction | float | None
    rest: str

    real, rest = _scan_real(s, radix=radix, unsigned=False, exactness=exactness)

    if real is None:
        return None
    
    imag_sign = 1
    imag = None
    if (s.startswith('+') or s.startswith('-')) and rest == 'i':
        # parsed <real>i -> imag
        return Number(Fraction(0), real)
    
    if rest:
        # parsed <real> +|- <ureal> i
        if rest.startswith('+') or rest.startswith('-'):
            imag_sign = 1 if rest.startswith('+') else -1
            if rest in ("+i", "-i"):
                imag = Fraction(1) if exactness is None or exactness else float(1)
            else:
                imag, ii = _scan_real(rest[1:], radix=radix, unsigned=True, exactness=exactness)
                if ii != 'i':
                    return None
        else:
            return None
    
    if imag is None:
        return Number(real)
    return Number(real, imag * imag_sign)


_DECIMAL = (
    r"(?P<main>"
        r"(?:[0-9]+#+\.#*)|"
        r"(?:[0-9]+\.[0-9]*#*)|"
        r"(?:\.[0-9]+#*)|"
        r"(?:[0-9]+#*)"
    r")"
    r"(?P<suffix>[esfdl][\+\-]?[0-9]+)?"
)
_DECIMAL_RE = re.compile(_DECIMAL, re.IGNORECASE)

def _scan_real(s: str, *, radix: int, unsigned: bool, exactness: bool | None) -> tuple[Fraction | float | None, str]:
    """scan a real number. return a scanned value and the rest string"""
    digits = set(_RADIX_DIGITS[radix])

    i = 0
    uinteger = ""
    prefix = ""
    if not unsigned:
        if s.startswith("+"):
            prefix = "+"
            i += 1
        elif s.startswith("-"):
            prefix = "-"
            i += 1

    if radix == 10:
        match = _DECIMAL_RE.match(s, i)
        if match is not None:
            main = match.group("main")
            suf = match.group("suffix")
            if '.' in main or '#' in main or suf is not None:
                norm_suf = ""
                if suf is not None:
                    norm_suf = "e" + suf[1:].lower()
                norm = (prefix + main + norm_suf).replace("#", "0")

                if exactness is True:
                    value = Fraction(norm)
                else:
                    value = float(norm)

                return value, s[match.end():]

    numerator = None
    denominator = None
    while i < len(s):
        char = s[i]
        if char in digits:
            if numerator is None:
                uinteger += char
            else:
                assert denominator is not None
                denominator += char
        elif char == '/':
            if numerator is None:
                numerator = uinteger
                denominator = ""
            else:
                return None, s[i:]
        else:
            break
        i += 1
    
    if not uinteger:
        return None, s[i:]
    
    if numerator is None or denominator is None:
        res = Fraction(int(prefix + uinteger, radix))
        if exactness is not None and not exactness:
            res = float(res)
        return res, s[i:]
    
    if not numerator or not denominator:
        return None, s[i:]
    if int(denominator, radix) == 0:
        return None, s[i:]
    res = Fraction(int(prefix + numerator, radix), int(denominator, radix))
    if exactness is not None and not exactness:
        res = float(res)
    return res, s[i:]
