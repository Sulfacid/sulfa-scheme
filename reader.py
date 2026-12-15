from evaluater import Value, Boolean, Symbol, Pair, Nil
from exception import *
from typing import Sequence, TypeVar, Generic
import re

T = TypeVar("T")

class Buffer(Generic[T]):
    def __init__(self, iterable: Sequence[T]):
        self.iterable: Sequence[T] = iterable
        self.cursor: int = 0

    def eof(self) -> bool:
        return self.cursor >= len(self.iterable)

    def peek(self) -> T:
        assert not self.eof()
        return self.iterable[self.cursor]

    def next(self) -> T:
        res = self.peek()
        self.cursor += 1
        return res


HANDLERS = {}
def read_rule(char_set):
    def reg(fn):
        for char in set(char_set):
            HANDLERS[char] = fn
        return fn
    return reg


LINESEPERATOR = set("\n\r")
WHITESPACE = set(" \t\n\r")
DELIMITER = WHITESPACE | set("()\";")


def read_atom(reader: Buffer) -> str:
    res = ""
    while not reader.eof() and reader.peek() not in DELIMITER:
        res += reader.peek()
        reader.cursor += 1
    return res


def skip_whitespace(reader: Buffer) -> bool:
    while not reader.eof() and reader.peek() in WHITESPACE:
        reader.cursor += 1
    return not reader.eof()


@read_rule(";")
def _read_comment(reader: Buffer) -> list[str]:
    while not reader.eof() and reader.peek() not in LINESEPERATOR:
        reader.cursor += 1
    return []


@read_rule("()'")
def _read_one(reader: Buffer) -> list[str]:
    return [reader.next()]


# ====== Parser ======

TOKEN_ATOM_TYPES = {}
TOKEN_RULES = {}

def parse_atom(name, pattern: re.Pattern):
    def reg(fn):
        TOKEN_ATOM_TYPES[name] = (pattern, fn)
        return fn
    return reg


def parse_rule(token):
    def reg(fn):
        TOKEN_RULES[token] = fn
        return fn
    return reg


@parse_atom("true", re.compile(r"#t"))
def _parse_true(matched: re.Match):
    return Boolean(True)


@parse_atom("false", re.compile(r"#f"))
def _parse_false(matched: re.Match):
    return Boolean(False)


_LETTER = r"[a-z]"
_DIGIT = r"[0-9]"
_SPECIAL_INITIAL = rf"[{re.escape("!$%&\\*/:<=>?^_~")}]"
_INITIAL = rf"(?:{_LETTER}|{_SPECIAL_INITIAL})"
_SPECIAL_SUBSEQUENT = r"(?:\+|\-|\.:|@)"
_SUBSEQUENT = rf"(?:{_INITIAL}|{_DIGIT}|{_SPECIAL_SUBSEQUENT})"
_NORMAL_IDENTIFIER = rf"{_INITIAL}{_SUBSEQUENT}*"
_PARTICULAR_IDENTIFIER = r"(?:\+|\-|\.\.\.)"
@parse_atom("identifier", re.compile(rf"(?:{_NORMAL_IDENTIFIER}|{_PARTICULAR_IDENTIFIER})", re.IGNORECASE))
def _parse_identifier(matched: re.Match):
    return Symbol(matched.group().lower())


@parse_rule("(")
def _parse_pair(parser: Buffer):
    lst = []
    fst = None
    snd = None
    dot = False
    end = Nil()
    # 1 2 . 
    while True:
        if parser.eof():
            raise ParseError("unclosed list")
        if parser.peek() == ")":
            parser.next()
            break
        if parser.peek() == ".":
            if dot or not lst:
                raise ParseError("unexpected token `.`")
            else:
                parser.next()
                dot = True
                fst = lst.pop()
        if dot:
            if snd is None:
                assert fst is not None
                snd = parse_expr(parser)
                end = Pair(fst, snd)
            else:
                raise ParseError("expected one element after .")
        else:
            lst.append(parse_expr(parser))

    return _make_list(lst, end)


def _make_list(lst: list[Value], end: Value = Nil()):
    if not lst:
        return end
    return Pair(lst[0], _make_list(lst[1:], end))


@parse_rule("'")
def _parse_quote(parser: Buffer):
    return Pair(Symbol("quote"), Pair(parse_expr(parser), Nil()))


def parse_expr(parser: Buffer) -> Value:
    token = parser.next()
    if token in TOKEN_RULES:
        return TOKEN_RULES[token](parser)
    
    for pattern, handler in TOKEN_ATOM_TYPES.values():
        matched = pattern.fullmatch(token)
        if matched:
            return handler(matched)
    raise ParseError


# ====== API ======

def tokenize(text):
    reader = Buffer(text)
    tokens = []
    while skip_whitespace(reader):
        char = reader.peek()
        if char in HANDLERS:
            tokens.extend(HANDLERS[char](reader))
        else:
            tokens.append(read_atom(reader))
    return tokens


def parse_tokens(tokens: list[str]) -> list[Value]:
    parser = Buffer(tokens)
    res = []
    while not parser.eof():
        res.append(parse_expr(parser))
    return res


def scheme_read(text) -> list[Value]:
    return parse_tokens(tokenize(text))
