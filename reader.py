from evaluater import Value, Boolean, Symbol, Pair, Nil, Number, String, Character, make_list_except_end, Vector
from exception import InvalidSyntax, UnclosedError
from typing import Sequence, TypeVar, Generic
from fractions import Fraction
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


_RADIX_DIGITS = {
    2: "01",
    8: "01234567",
    10: "0123456789",
    16: "0123456789abcdef"
}

_RADIX_TABLE = {"b": 2, "o": 8, "d": 10, "x": 16}
_EXACTNESS_TABLE = {"i": False, "e": True}

def parse_number(token: str) -> Number | None:
    s = token.lower()

    radix, exactness = 10, None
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
    # TODO: @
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

    numerator = None
    denominator = None
    while i < len(s):
        char = s[i]
        if char in digits: # TODO or char == "#" and radix == 10:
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
        elif radix == 10:
            # TODO: decimal
            break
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


@parse_rule("`")
def _parse_quasiquote(parser: Buffer):
    return Pair(Symbol("quasiquote"), Pair(parse_expr(parser), Nil(), immutable=True), immutable=True)


def parse_expr(parser: Buffer) -> Value:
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


def parse_tokens(tokens: list[str]) -> list[Value]:
    parser = Buffer(tokens)
    res = []
    while not parser.eof():
        res.append(parse_expr(parser))
    return res


def scheme_read(text) -> list[Value]:
    return parse_tokens(tokenize(text))
