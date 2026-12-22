from .datatypes import DataType
from .datatypes.text import Symbol, String, Character
from .datatypes.boolean import Boolean
from .datatypes.container import Pair, Nil, Vector, make_list_except_end
from .datatypes.io import EofObject
from .exception import InvalidSyntax, UnclosedError, guard_native
from .parse_number import parse_number
from .streams import InputStream, StringInputStream


import re
from typing import Iterable, cast


class TokenBuffer:
    def __init__(self, tokens: Iterable[str]):
        self._iter = iter(tokens)
        self._peeked: str | None = None

    def eof(self) -> bool:
        return self.peek() is None

    def peek(self) -> str | None:
        if self._peeked is None:
            self._peeked = next(self._iter, None)
        return self._peeked

    def next(self) -> str:
        token = self.peek()
        assert token is not None
        self._peeked = None
        return token


HANDLERS = {}
def lex_rule(char_set):
    def reg(fn):
        for char in set(char_set):
            HANDLERS[char] = fn
        return fn
    return reg


LINESEPERATOR = set("\n\r")
WHITESPACE = set(" \t\n\r")
DELIMITER = WHITESPACE | set("()\";")


def lex_atom(reader: InputStream) -> str:
    res = ""
    while not reader.eof() and reader.peek_char() not in DELIMITER:
        res += cast(str, reader.read_char())
    return res


def skip_whitespace(reader: InputStream) -> bool:
    while not reader.eof() and reader.peek_char() in WHITESPACE:
        reader.read_char()
    return not reader.eof()


@lex_rule(";")
def _lex_comment(reader: InputStream) -> list[str]:
    while not reader.eof() and reader.peek_char() not in LINESEPERATOR:
        reader.read_char()
    return []


@lex_rule("()'`")
def _lex_one(reader: InputStream) -> list[str]:
    ch = reader.read_char()
    assert ch is not None
    return [ch]


@lex_rule(",")
def _lex_comma(reader: InputStream) -> list[str]:
    reader.read_char()
    if not reader.eof() and reader.peek_char() == "@":
        reader.read_char()
        return [",@"]
    return [","]


@lex_rule("\"")
def _lex_string(reader: InputStream) -> list[str] | None:
    reader.read_char()
    content: str = ""
    escape: bool = False
    while True:
        if reader.eof():
            raise UnclosedError
        cur = cast(str, reader.read_char())
        if escape:
            if cur == "\"":
                content += "\""
            elif cur == "\\":
                content += "\\"
            elif cur == "n":
                content += "\n"
            else:
                raise InvalidSyntax(f"improper escape \\{cur}")
            escape = False
        else:
            if cur == "\"":
                break
            if cur == "\\":
                escape = True
            else:
                content += cur
    return [f"\"{content}\""]

@lex_rule("#")
def _lex_char_vector(reader: InputStream) -> list[str] | None:
    reader.read_char()
    if reader.eof():
        return ["#"]
    if reader.peek_char() == '(':
        reader.read_char()
        return ["#("]
    if reader.peek_char() == '\\':
        reader.read_char()
        if reader.eof():
            return ["#\\"]
        char: str = cast(str, reader.read_char())
        if char.isalpha():
            while not reader.eof() and reader.peek_char() not in DELIMITER:
                char += cast(str, reader.read_char())
        return [f"#\\{char}"]
            
    return ["#" + lex_atom(reader)]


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


@parse_atom("true", re.compile(r"#t", re.IGNORECASE))
def _parse_true(matched: re.Match):
    return Boolean(True)


@parse_atom("false", re.compile(r"#f", re.IGNORECASE))
def _parse_false(matched: re.Match):
    return Boolean(False)


_EMOJI = r"\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF"
_LETTER = rf"(?:[^\W\d_]|[{_EMOJI}])"
_DIGIT = r"\d"
_SPECIAL_INITIAL = rf"[{re.escape("!$%&\\*/:<=>?^_~")}]"
_INITIAL = rf"(?:{_LETTER}|{_SPECIAL_INITIAL})"
_SPECIAL_SUBSEQUENT = r"(?:\+|\-|\.|@)"
_SUBSEQUENT = rf"(?:{_INITIAL}|{_DIGIT}|{_SPECIAL_SUBSEQUENT})"
_NORMAL_IDENTIFIER = rf"{_INITIAL}{_SUBSEQUENT}*"
_PARTICULAR_IDENTIFIER = r"(?:\+|\-|\.\.\.)"
@parse_atom("identifier", re.compile(rf"(?:{_NORMAL_IDENTIFIER}|{_PARTICULAR_IDENTIFIER})", re.IGNORECASE))
def _parse_identifier(matched: re.Match):
    return Symbol(matched.group().lower())


@parse_atom("string", re.compile(r"\"(.*)\"", re.DOTALL))
def _parse_string(matched: re.Match):
    return String.literal(matched.group(1))


@parse_atom("char", re.compile(r"#\\(.|space|newline)", re.IGNORECASE))
def _parse_character(matched: re.Match):
    char = matched.group(1)
    if char.lower() == "space":
        char = ' '
    if char.lower() == "newline":
        char = '\n'
    return Character(char)


@parse_rule("(")
def _parse_pair(parser: TokenBuffer):
    lst = []
    fst = None
    snd = None
    dot = False
    end = Nil()

    while True:
        if parser.eof():
            raise UnclosedError
        if parser.peek() == ")":
            parser.next()
            break
        if parser.peek() == ".":
            if dot or not lst:
                raise InvalidSyntax("unexpected token `.`")
            else:
                parser.next()
                dot = True
                fst = lst.pop()
        if dot:
            if snd is None:
                assert fst is not None
                snd = parse_expr(parser)
                end = Pair(fst, snd, immutable=True)
            else:
                raise InvalidSyntax("expected one element after .")
        else:
            lst.append(parse_expr(parser))

    return make_list_except_end(lst, end=end, immutable=True)


@parse_rule("#(")
def _parse_vector(parser: TokenBuffer):
    vec = []
    while True:
        if parser.eof():
            raise UnclosedError
        if parser.peek() == ")":
            parser.next()
            break
        vec.append(parse_expr(parser))
    return Vector.literal(vec)


@parse_rule("'")
def _parse_quote(parser: TokenBuffer):
    return Pair(Symbol("quote"), Pair(parse_expr(parser), Nil(), immutable=True), immutable=True)


@parse_rule(",")
def _parse_unquote(parser: TokenBuffer):
    return Pair(Symbol("unquote"), Pair(parse_expr(parser), Nil(), immutable=True), immutable=True)


@parse_rule(",@")
def _parse_unquote_slicing(parser: TokenBuffer):
    return Pair(Symbol("unquote-splicing"), Pair(parse_expr(parser), Nil(), immutable=True), immutable=True)


@parse_rule("`")
def _parse_quasiquote(parser: TokenBuffer):
    return Pair(Symbol("quasiquote"), Pair(parse_expr(parser), Nil(), immutable=True), immutable=True)


def parse_expr(parser: TokenBuffer) -> DataType:
    if parser.eof():
        raise InvalidSyntax("eof")
    token = parser.next()
    if token in TOKEN_RULES:
        return TOKEN_RULES[token](parser)
    
    for pattern, handler in TOKEN_ATOM_TYPES.values():
        matched = pattern.fullmatch(token)
        if matched:
            return handler(matched)
    n = parse_number(token)
    if n is not None:
        return n
    raise InvalidSyntax(f"unknown token `{token}`")


def _iter_tokens(reader: InputStream):
    while skip_whitespace(reader):
        char = reader.peek_char()
        if char in HANDLERS:
            yield from HANDLERS[char](reader)
        else:
            yield lex_atom(reader)

@guard_native
def read_one(reader: InputStream) -> DataType:
    parser = TokenBuffer(_iter_tokens(reader))
    if parser.eof():
        return EofObject()
    return parse_expr(parser)

@guard_native
def read_all(reader: InputStream) -> list[DataType]:
    res: list[DataType] = []
    while True:
        datum = read_one(reader)
        if isinstance(datum, EofObject):
            return res
        res.append(datum)

@guard_native
def scheme_read(text) -> list[DataType]:
    return read_all(StringInputStream(text))

@guard_native
def scheme_read_one(text: str) -> DataType:
    return read_one(StringInputStream(text))
