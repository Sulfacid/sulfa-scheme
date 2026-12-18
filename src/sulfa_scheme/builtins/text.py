from . import builtin_proc
from ..datatypes import Unspecified
from ..datatypes.boolean import Boolean
from ..datatypes.text import Symbol, String, Character
from ..datatypes.number import Number
from ..datatypes.container import Pair, Nil, ensure_list
from ..datatypes.convert import symbol2string, string2symbol, char2integer, integer2char, string2list, list2string
from ..exception import TypeMismatch


@builtin_proc("symbol?", 1, 1)
def _builtin_is_symbol(env, op) -> Boolean:
    return Boolean(isinstance(op, Symbol))

@builtin_proc("symbol->string", 1, 1)
def _builtin_symbol2string(env, op) -> String:
    return symbol2string(Symbol.ensure_symbol(op))

@builtin_proc("string->symbol", 1, 1)
def _builtin_string2symbol(env, op) -> Symbol:
    return string2symbol(String.ensure_string(op))

@builtin_proc("char?", 1, 1)
def _builtin_is_char(env, op) -> Boolean:
    return Boolean(isinstance(op, Character))

def _make_char_cmp(method):
    def _cmp(env, *ops) -> Boolean:
        for op in ops:
            Character.ensure_char(op)
        return Boolean(all([getattr(ops[i], method)(ops[i + 1]) for i in range(len(ops) - 1)]))
    def _cmp_ci(env, *ops) -> Boolean:
        for op in ops:
            Character.ensure_char(op)
        return Boolean(all([getattr(ops[i].fold(), method)(ops[i + 1].fold()) for i in range(len(ops) - 1)]))
    return _cmp, _cmp_ci

_char_cmps = {symbol: _make_char_cmp(method) for symbol, method in (
    ("=", "__eq__"), ("<", "__lt__"), ("<=", "__le__"), (">", "__gt__"), (">=", "__ge__"),
)}
for symbol, (fn1, fn2) in _char_cmps.items():
    builtin_proc(f"char{symbol}?", 2, None)(fn1)
    builtin_proc(f"char-ci{symbol}?", 2, None)(fn2)

@builtin_proc("char-alphabetic?", 1, 1)
def _builtin_char_is_alpha(env, op) -> Boolean:
    return Boolean(Character.ensure_char(op).is_alpha())

@builtin_proc("char-numeric?", 1, 1)
def _builtin_char_is_numeric(env, op) -> Boolean:
    return Boolean(Character.ensure_char(op).is_numeric())

@builtin_proc("char-whitespace?", 1, 1)
def _builtin_char_is_whitespace(env, op) -> Boolean:
    return Boolean(Character.ensure_char(op).is_whitespace())

@builtin_proc("char-upper-case?", 1, 1)
def _builtin_char_is_upper(env, op) -> Boolean:
    return Boolean(Character.ensure_char(op).is_upper())

@builtin_proc("char-lower-case?", 1, 1)
def _builtin_char_is_lower(env, op) -> Boolean:
    return Boolean(Character.ensure_char(op).is_lower())

@builtin_proc("char->integer", 1, 1)
def _builtin_char2int(env, op) -> Number:
    return char2integer(Character.ensure_char(op))

@builtin_proc("integer->char", 1, 1)
def _builtin_int2char(env, op) -> Character:
    return integer2char(Number.ensure_integer(op))

@builtin_proc("char-upcase", 1, 1)
def _builtin_char_upcase(env, op) -> Character:
    return Character.ensure_char(op).upcase()

@builtin_proc("char-downcase", 1, 1)
def _builtin_char_downcase(env, op) -> Character:
    return Character.ensure_char(op).downcase()

@builtin_proc("string?", 1, 1)
def _builtin_is_string(env, op) -> Boolean:
    return Boolean(isinstance(op, String))

@builtin_proc("make-string", 1, 2)
def _builtin_make_string(env, op1, op2=None) -> String:
    try:
        k = int(Number.ensure_integer(op1).real)
    except TypeMismatch:
        raise TypeMismatch("non-negative integer", op1)
    if k < 0:
        raise TypeMismatch("non-negative integer", op1)
    return String.make_string(k, None if op2 is None else Character.ensure_char(op2).val)

@builtin_proc("string", 0, None)
def _builtin_string(env, *ops) -> String:
    return String.make_string_from_chars([Character.ensure_char(op).val for op in ops])

@builtin_proc("string-length", 1, 1)
def _builtin_string_length(env, op) -> Number:
    return Number.Integer(len(String.ensure_string(op)))

@builtin_proc("string-ref", 2, 2)
def _builtin_string_ref(env, op1, op2) -> Character:
    s = String.ensure_string(op1)
    try:
        k = int(Number.ensure_integer(op2).real)
    except TypeMismatch:
        raise TypeMismatch("non-negative integer", op2)
    if k < 0:
        raise TypeMismatch("non-negative integer", op2)
    return s.ref(k)

@builtin_proc("string-set!", 3, 3)
def _builtin_string_set(env, op1, op2, op3) -> Unspecified:
    s = String.ensure_string(op1)
    try:
        k = int(Number.ensure_integer(op2).real)
    except TypeMismatch:
        raise TypeMismatch("non-negative integer", op2)
    if k < 0:
        raise TypeMismatch("non-negative integer", op2)
    s.set(k, Character.ensure_char(op3))
    return Unspecified()

@builtin_proc("substring", 3, 3)
def _builtin_substring(env, op1, op2, op3) -> String:
    s = String.ensure_string(op1)
    try:
        k1 = int(Number.ensure_integer(op2).real)
    except TypeMismatch:
        raise TypeMismatch("non-negative integer", op2)
    try:
        k2 = int(Number.ensure_integer(op3).real)
    except TypeMismatch:
        raise TypeMismatch("non-negative integer", op3)
    if k1 < 0:
        raise TypeMismatch("non-negative integer", op2)
    if k2 < 0:
        raise TypeMismatch("non-negative integer", op3)
    return s.sub(k1, k2)

@builtin_proc("string-append", 0, None)
def _builtin_string_append(env, *ops) -> String:
    content = ""
    for op in ops:
        content += String.ensure_string(op).content()
    return String.make_string_from_chars(list(content))

@builtin_proc("string-copy", 1, 1)
def _builtin_string_copy(env, op) -> String:
    return String.make_string_from_chars(list(String.ensure_string(op).content()))

@builtin_proc("string-fill!", 2, 2)
def _builtin_string_fill(env, op1, op2) -> Unspecified:
    s = String.ensure_string(op1)
    c = Character.ensure_char(op2)
    s.fill(c)
    return Unspecified()

@builtin_proc("string->list", 1, 1)
def _builtin_string2list(env, op) -> Pair | Nil:
    return string2list(String.ensure_string(op))

@builtin_proc("list->string", 1, 1)
def _builtin_list2string(env, op) -> String:
    return list2string(ensure_list(op, nullable=True))

def _make_string_cmp(method):
    def _cmp(env, *ops) -> Boolean:
        for op in ops:
            String.ensure_string(op)
        return Boolean(all([getattr(ops[i], method)(ops[i + 1]) for i in range(len(ops) - 1)]))
    def _cmp_ci(env, *ops) -> Boolean:
        for op in ops:
            String.ensure_string(op)
        return Boolean(all([getattr(ops[i].fold(), method)(ops[i + 1].fold()) for i in range(len(ops) - 1)]))
    return _cmp, _cmp_ci

_string_cmps = {symbol: _make_string_cmp(method) for symbol, method in (
    ("=", "__eq__"), ("<", "__lt__"), ("<=", "__le__"), (">", "__gt__"), (">=", "__ge__"),
)}
for symbol, (fn1, fn2) in _string_cmps.items():
    builtin_proc(f"string{symbol}?", 2, None)(fn1)
    builtin_proc(f"string-ci{symbol}?", 2, None)(fn2)
