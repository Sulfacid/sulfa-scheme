from evaluater import Value, Boolean, Symbol
from exception import *
import re


class Reader:
    def __init__(self, text: str):
        self.text: str = text
        self.cursor: int = 0

    def eof(self) -> bool:
        return self.cursor >= len(self.text)

    def peek(self) -> str:
        assert not self.eof()
        return self.text[self.cursor]

    def next(self) -> str:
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


def read_atom(reader: Reader) -> str:
    res = ""
    while not reader.eof() and reader.peek() not in DELIMITER:
        res += reader.peek()
        reader.cursor += 1
    return res


def skip_whitespace(reader: Reader) -> bool:
    while not reader.eof() and reader.peek() in WHITESPACE:
        reader.cursor += 1
    return not reader.eof()


@read_rule(";")
def _read_comment(reader: Reader) -> list[str]:
    while not reader.eof() and reader.peek() not in LINESEPERATOR:
        reader.cursor += 1
    return []


@read_rule("()'")
def _read_one(reader: Reader) -> list[str]:
    return [reader.next()]

TOKEN_TYPES = {}


def parse_rule(name, pattern: re.Pattern):
    def reg(fn):
        TOKEN_TYPES[name] = (pattern, fn)
        return fn
    return reg

@parse_rule("true", re.compile(r"#t"))
def _parse_true(matched: re.Match):
    return Boolean(True)


@parse_rule("false", re.compile(r"#f"))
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
@parse_rule("identifier", re.compile(rf"(?:{_NORMAL_IDENTIFIER}|{_PARTICULAR_IDENTIFIER})", re.IGNORECASE))
def _parse_identifier(matched: re.Match):
    return Symbol(matched.group().lower())


# ====== API ======

def tokenize(text):
    reader = Reader(text)
    tokens = []
    while skip_whitespace(reader):
        char = reader.peek()
        if char in HANDLERS:
            tokens.extend(HANDLERS[char](reader))
        else:
            tokens.append(read_atom(reader))
    return tokens


def parse_token(token: str) -> Value:
    for pattern, handler in TOKEN_TYPES.values():
        matched = pattern.fullmatch(token)
        if matched:
            return handler(matched)
    raise ParseError


def scheme_read(text) -> list[Value]:
    return [parse_token(token) for token in tokenize(text)]
