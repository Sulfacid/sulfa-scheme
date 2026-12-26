from . import builtin_proc
from ..datatypes import Unspecified
from ..datatypes.boolean import Boolean
from ..datatypes.text import Symbol, String, Character
from ..datatypes.number import Number
from ..datatypes.container import Pair, Nil, ensure_list
from ..datatypes.convert import symbol2string, string2symbol, char2integer, integer2char, string2list, list2string
from ..exception import InvalidValue


@builtin_proc("symbol?", 1, 1, display_params=("obj",), doc=
    "Return `#t` if `obj` is a symbol, otherwise return `#f`.")
def _builtin_is_symbol(env, op) -> Boolean:
    return Boolean(isinstance(op, Symbol))

@builtin_proc("symbol->string", 1, 1, display_params=("symbol",), doc=
    "Return the name of `symbol` as a string.\n"
    "It is an error to apply mutation procedures to the returned string.")
def _builtin_symbol2string(env, op) -> String:
    return symbol2string(Symbol.ensure_symbol(op))

@builtin_proc("string->symbol", 1, 1, display_params=("string",), doc=
    "Return the symbol whose name is `string`.")
def _builtin_string2symbol(env, op) -> Symbol:
    return string2symbol(String.ensure_string(op))

@builtin_proc("char?", 1, 1, display_params=("obj",), doc=
    "Return `#t` if `obj` is a character, otherwise return `#f`.")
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
_char_cmp_docs = {
    "=": ("Return `#t` if all `char ...` are the same character, otherwise return `#f`.",
          "Return `#t` if all `char ...` are the same character ignoring case, otherwise return `#f`."),
    "<": ("Return `#t` if the `char ...` are in increasing character order, otherwise return `#f`.",
          "Return `#t` if the `char ...` are in increasing character order ignoring case,\notherwise return `#f`."),
    "<=": ("Return `#t` if the `char ...` are in nondecreasing character order, otherwise return `#f`.",
           "Return `#t` if the `char ...` are in nondecreasing character order ignoring case,\notherwise return `#f`."),
    ">": ("Return `#t` if the `char ...` are in decreasing character order, otherwise return `#f`.",
          "Return `#t` if the `char ...` are in decreasing character order ignoring case,\notherwise return `#f`."),
    ">=": ("Return `#t` if the `char ...` are in nonincreasing character order, otherwise return `#f`.",
           "Return `#t` if the `char ...` are in nonincreasing character order ignoring case,\notherwise return `#f`."),
}
for symbol, (fn1, fn2) in _char_cmps.items():
    d1, d2 = _char_cmp_docs[symbol]
    builtin_proc(f"char{symbol}?", 2, None, display_params=("char1", "char2", "..."), doc=d1)(fn1)
    builtin_proc(f"char-ci{symbol}?", 2, None, display_params=("char1", "char2", "..."), doc=d2)(fn2)

@builtin_proc("char-alphabetic?", 1, 1, display_params=("char",), doc=
    "Return `#t` if `char` is alphabetic, otherwise return `#f`.")
def _builtin_char_is_alpha(env, op) -> Boolean:
    return Boolean(Character.ensure_char(op).is_alpha())

@builtin_proc("char-numeric?", 1, 1, display_params=("char",), doc=
    "Return `#t` if `char` is numeric, otherwise return `#f`.")
def _builtin_char_is_numeric(env, op) -> Boolean:
    return Boolean(Character.ensure_char(op).is_numeric())

@builtin_proc("char-whitespace?", 1, 1, display_params=("char",), doc=
    "Return `#t` if `char` is whitespace, otherwise return `#f`.")
def _builtin_char_is_whitespace(env, op) -> Boolean:
    return Boolean(Character.ensure_char(op).is_whitespace())

@builtin_proc("char-upper-case?", 1, 1, display_params=("char",), doc=
    "Return `#t` if `char` is an upper-case letter, otherwise return `#f`.")
def _builtin_char_is_upper(env, op) -> Boolean:
    return Boolean(Character.ensure_char(op).is_upper())

@builtin_proc("char-lower-case?", 1, 1, display_params=("char",), doc=
    "Return `#t` if `char` is a lower-case letter, otherwise return `#f`.")
def _builtin_char_is_lower(env, op) -> Boolean:
    return Boolean(Character.ensure_char(op).is_lower())

@builtin_proc("char->integer", 1, 1, display_params=("char",), doc=
    "Return an exact integer that represents `char`.")
def _builtin_char2int(env, op) -> Number:
    return char2integer(Character.ensure_char(op))

@builtin_proc("integer->char", 1, 1, display_params=("n",), doc=
    "Return the character whose integer code is `n`.\n"
    "It is an error if `n` is not a valid character code.")
def _builtin_int2char(env, op) -> Character:
    return integer2char(Number.ensure_integer(op))

@builtin_proc("char-upcase", 1, 1, display_params=("char",), doc=
    "Return the upper-case character corresponding to `char`.\n"
    "If `char` has no upper-case form, return `char`.")
def _builtin_char_upcase(env, op) -> Character:
    return Character.ensure_char(op).upcase()

@builtin_proc("char-downcase", 1, 1, display_params=("char",), doc=
    "Return the lower-case character corresponding to `char`.\n"
    "If `char` has no lower-case form, return `char`.")
def _builtin_char_downcase(env, op) -> Character:
    return Character.ensure_char(op).downcase()

@builtin_proc("string?", 1, 1, display_params=("obj",), doc=
    "Return `#t` if `obj` is a string, otherwise return `#f`.")
def _builtin_is_string(env, op) -> Boolean:
    return Boolean(isinstance(op, String))

@builtin_proc("make-string", 1, 2, display_params=("k", "[char]"), doc=
    "Return a newly allocated string of length `k`.\n"
    "If `char` is given, every character is initialized to `char`;\n"
    "otherwise the characters are uninitialized,\n"
    "and accessing an uninitialized character is an error.\n"
    "It is an error if `k` is not a non-negative integer.")
def _builtin_make_string(env, op1, op2=None) -> String:
    k = Number.ensure_integer(op1).to_python_int()
    if k < 0:
        raise InvalidValue("length must be a non-negative integer")
    return String.make_string(k, None if op2 is None else Character.ensure_char(op2).val)

@builtin_proc("string", 0, None, display_params=("char", "..."), doc=
    "Return a newly allocated string whose characters are `char ...`.")
def _builtin_string(env, *ops) -> String:
    return String.make_string_from_chars([Character.ensure_char(op).val for op in ops])

@builtin_proc("string-length", 1, 1, display_params=("string",), doc=
    "Return the number of characters in `string`.")
def _builtin_string_length(env, op) -> Number:
    return Number.Integer(len(String.ensure_string(op)))

@builtin_proc("string-ref", 2, 2, display_params=("string", "k"), doc=
    "Return the character at index `k` of `string`.\n"
    "`k` must be a non-negative integer less than the length of `string`.\n"
    "It is an error if that character is uninitialized.")
def _builtin_string_ref(env, op1, op2) -> Character:
    s = String.ensure_string(op1)
    k = Number.ensure_integer(op2).to_python_int()
    return s.ref(k)

@builtin_proc("string-set!", 3, 3, display_params=("string", "k", "char"), doc=
    "Store `char` in `string` at index `k`.\n"
    "It is an error if `k` is not a valid index or if `string` is an immutable literal string.\n"
    "Returns an unspecified value.")
def _builtin_string_set(env, op1, op2, op3) -> Unspecified:
    s = String.ensure_string(op1)
    k = Number.ensure_integer(op2).to_python_int()
    s.set(k, Character.ensure_char(op3))
    return Unspecified()

@builtin_proc("substring", 3, 3, display_params=("string", "start", "end"), doc=
    "Return a newly allocated string consisting of the characters of `string`,\n"
    "from index `start` inclusive to index `end` exclusive.\n"
    "It is an error if `start` or `end` is not a valid index or if `start` is greater than `end`.")
def _builtin_substring(env, op1, op2, op3) -> String:
    s = String.ensure_string(op1)
    k1 = Number.ensure_integer(op2).to_python_int()
    k2 = Number.ensure_integer(op3).to_python_int()
    return s.sub(k1, k2)

@builtin_proc("string-append", 0, None, display_params=("string", "..."), doc=
    "Return a newly allocated string consisting of the characters of `string ...` concatenated.\n"
    "If no argument is given, return the empty string.")
def _builtin_string_append(env, *ops) -> String:
    content = ""
    for op in ops:
        content += String.ensure_string(op).content()
    return String.make_string_from_chars(list(content))

@builtin_proc("string-copy", 1, 1, display_params=("string",), doc=
    "Return a newly allocated copy of `string`.")
def _builtin_string_copy(env, op) -> String:
    return String.make_string_from_chars(list(String.ensure_string(op).content()))

@builtin_proc("string-fill!", 2, 2, display_params=("string", "char"), doc=
    "Replace every character of `string` with `char`.\n"
    "It is an error if `string` is an immutable literal string.\n"
    "Returns an unspecified value.")
def _builtin_string_fill(env, op1, op2) -> Unspecified:
    s = String.ensure_string(op1)
    c = Character.ensure_char(op2)
    s.fill(c)
    return Unspecified()

@builtin_proc("string->list", 1, 1, display_params=("string",), doc=
    "Return a newly allocated list of the characters of `string` in order.\n"
    "It is an error if `string` contains uninitialized characters.")
def _builtin_string2list(env, op) -> Pair | Nil:
    return string2list(String.ensure_string(op))

@builtin_proc("list->string", 1, 1, display_params=("list",), doc=
    "Return a newly allocated string whose characters are the elements of `list` in order.\n"
    "It is an error if any element of `list` is not a character.")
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
_string_cmp_docs = {
    "=": ("Return `#t` if all `string ...` are the same string, otherwise return `#f`.",
          "Return `#t` if all `string ...` are the same string ignoring case, otherwise return `#f`."),
    "<": ("Return `#t` if the `string ...` are in increasing lexicographic order, otherwise return `#f`.",
          "Return `#t` if the `string ...` are in increasing lexicographic order ignoring case,\notherwise return `#f`."),
    "<=": ("Return `#t` if the `string ...` are in nondecreasing lexicographic order, otherwise return `#f`.",
           "Return `#t` if the `string ...` are in nondecreasing lexicographic order ignoring case,\notherwise return `#f`."),
    ">": ("Return `#t` if the `string ...` are in decreasing lexicographic order, otherwise return `#f`.",
          "Return `#t` if the `string ...` are in decreasing lexicographic order ignoring case,\notherwise return `#f`."),
    ">=": ("Return `#t` if the `string ...` are in nonincreasing lexicographic order, otherwise return `#f`.",
           "Return `#t` if the `string ...` are in nonincreasing lexicographic order ignoring case,\notherwise return `#f`."),
}
for symbol, (fn1, fn2) in _string_cmps.items():
    d1, d2 = _string_cmp_docs[symbol]
    builtin_proc(f"string{symbol}?", 2, None, display_params=("string1", "string2", "..."), doc=d1)(fn1)
    builtin_proc(f"string-ci{symbol}?", 2, None, display_params=("string1", "string2", "..."), doc=d2)(fn2)
