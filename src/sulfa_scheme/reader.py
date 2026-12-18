from .datatypes import DataType
from .datatypes.text import Symbol, String, Character
from .datatypes.boolean import Boolean
from .datatypes.container import Pair, Nil, Vector, make_list_except_end
from .exception import InvalidSyntax, UnclosedError
from .number_parser import parse_number


from typing import Sequence
import re


class Buffer:
    def __init__(self, iterable: Sequence[str]):
        self.iterable: Sequence[str] = iterable
        self.cursor: int = 0

    def eof(self) -> bool:
        return self.cursor >= len(self.iterable)

    def peek(self) -> str:
        assert not self.eof()
        return self.iterable[self.cursor]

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


def read_atom(reader: Buffer) -> str:
    res = ""
    while not reader.eof() and reader.peek() not in DELIMITER:
        res += reader.next()
    return res


def skip_whitespace(reader: Buffer) -> bool:
    while not reader.eof() and reader.peek() in WHITESPACE:
        reader.next()
    return not reader.eof()


@read_rule(";")
def _read_comment(reader: Buffer) -> list[str]:
    while not reader.eof() and reader.peek() not in LINESEPERATOR:
        reader.next()
    return []


@read_rule("()'`")
def _read_one(reader: Buffer) -> list[str]:
    return [reader.next()]


@read_rule(",")
def _read_comma(reader: Buffer) -> list[str]:
    reader.next()
    if not reader.eof() and reader.peek() == "@":
        reader.next()
        return [",@"]
    return [","]


@read_rule("\"")
def _read_string(reader: Buffer) -> list[str] | None:
    reader.next()
    content: str = ""
    escape: bool = False
    while True:
        if reader.eof():
            raise UnclosedError
        cur = reader.next()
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

@read_rule("#")
def _read_char_vector(reader: Buffer) -> list[str] | None:
    reader.next()
    if reader.eof():
        return ["#"]
    if reader.peek() == '(':
        reader.next()
        return ["#("]
    if reader.peek() == '\\':
        reader.next()
        if reader.eof():
            return ["#\\"]
        char: str = reader.next()
        if char.isalpha():
            while not reader.eof() and reader.peek() not in DELIMITER:
                char += reader.next()
        return [f"#\\{char}"]
            
    return ["#" + read_atom(reader)]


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


_LETTER = r"[a-z]"
_DIGIT = r"[0-9]"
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
def _parse_pair(parser: Buffer):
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
def _parse_vector(parser: Buffer):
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
def _parse_quote(parser: Buffer):
    return Pair(Symbol("quote"), Pair(parse_expr(parser), Nil(), immutable=True), immutable=True)


@parse_rule(",")
def _parse_unquote(parser: Buffer):
    return Pair(Symbol("unquote"), Pair(parse_expr(parser), Nil(), immutable=True), immutable=True)


@parse_rule(",@")
def _parse_unquote_slicing(parser: Buffer):
    return Pair(Symbol("unquote-splicing"), Pair(parse_expr(parser), Nil(), immutable=True), immutable=True)


@parse_rule("`")
def _parse_quasiquote(parser: Buffer):
    return Pair(Symbol("quasiquote"), Pair(parse_expr(parser), Nil(), immutable=True), immutable=True)


def parse_expr(parser: Buffer) -> DataType:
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
    raise InvalidSyntax("ohno")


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


def parse_tokens(tokens: list[str]) -> list[DataType]:
    parser = Buffer(tokens)
    res = []
    while not parser.eof():
        res.append(parse_expr(parser))
    return res


def scheme_read(text) -> list[DataType]:
    return parse_tokens(tokenize(text))
