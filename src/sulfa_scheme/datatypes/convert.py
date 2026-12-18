"""caller ensure_* before call"""


from . import DataType
from .number import Number
from .text import Character, String, Symbol
from .container import Vector, Pair, Nil, make_list
from ..exception import TypeMismatch, AccessToUninitialized


from typing import cast


def integer2char(src: Number) -> Character:
    k = int(src.real)
    try:
        res = chr(k)
    except ValueError:
        raise TypeMismatch("character-convertable integer", src)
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
