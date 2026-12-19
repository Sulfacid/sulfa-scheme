"""caller ensure_* before call"""


from . import DataType
from .number import Number
from .text import Character, String, Symbol
from .container import Vector, Pair, Nil, make_list
from ..exception import AccessToUninitialized, InvalidValue
from ..parse_number import parse_number


from typing import cast


def number2string(src: Number, radix: int=10) -> String:
    if radix not in (2, 8, 10, 16):
        raise InvalidValue("radix can only be 2, 8, 10 or 16")
    return String.make_string_from_chars(list(src.textualize(radix)))


def string2number(src: String, radix: int=10) -> Number:
    if radix not in (2, 8, 10, 16):
        raise InvalidValue("radix can only be 2, 8, 10 or 16")
    res = parse_number(src.content(), radix)
    if res is None:
        raise InvalidValue(f"this string cannot convert to a number in radix {radix}")
    return res


def integer2char(src: Number) -> Character:
    k = src.to_python_int()
    try:
        res = chr(k)
    except ValueError:
        raise InvalidValue("this integer cannot convert to a character")
    return Character(res)


def char2integer(src: Character) -> Number:
    return Number.Integer(ord(src.val))


def vector2list(src: Vector) -> Pair | Nil:
    if any(e is None for e in src.to_python_list()):
        raise AccessToUninitialized
    return make_list(cast(list[DataType], src.to_python_list()))


def list2vector(src: Pair | Nil) -> Vector:
    vals = []
    while not isinstance(src, Nil):
        vals.append(src.fst)
        src = cast(Pair, src.snd)
    return Vector(vals)


def list2string(src: Pair | Nil) -> String:
    chars: list[str] = []
    while not isinstance(src, Nil):
        chars.append(Character.ensure_char(src.fst).val)
        src = cast(Pair, src.snd)
    return String.make_string_from_chars(chars)


def string2list(src: String) -> Pair | Nil:
    res = Nil()
    res_cur: Pair | None = None
    for k in range(len(src)):
        c = src.ref(k)
        if isinstance(res, Nil):
            res = Pair(c, Nil())
            res_cur = res
        else:
            assert res_cur is not None
            res_cur.snd = Pair(c, Nil())
            res_cur = res_cur.snd
    return res


def string2symbol(src: String) -> Symbol:
    return Symbol(src.content())


def symbol2string(src: Symbol) -> String:
    return String.literal(src.name)
