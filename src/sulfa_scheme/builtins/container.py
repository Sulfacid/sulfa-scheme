from . import bind_builtin, builtin_proc
from ..datatypes import DataType, Unspecified, eq, eqv, equal
from ..datatypes.boolean import Boolean
from ..datatypes.container import Pair, Nil, make_list, ensure_list, is_list, Vector
from ..datatypes.convert import list2vector, vector2list
from ..datatypes.number import Number
from ..exception import InvalidValue


from itertools import product
from typing import cast


bind_builtin("nil", Nil(), doc=
    "The empty list, `()`.")


@builtin_proc("cons", 2, 2, display_params=("obj1", "obj2"), doc=
    "Return a new pair with `car` equal to `obj1` and `cdr` equal to `obj2`.\n"
    "If `obj2` is a list, the result is a list with `obj1` prepended.")
def _builtin_cons(env, op1, op2) -> Pair:
    return Pair(op1, op2)

@builtin_proc("pair?", 1, 1, display_params=("obj",), doc=
    "Return `#t` if `obj` is a pair, otherwise return `#f`.")
def _builtin_is_pair(env, op) -> Boolean:
    return Boolean(isinstance(op, Pair))

def _car(env, op) -> DataType:
    return Pair.ensure_pair(op).fst

def _cdr(env, op) -> DataType:
    return Pair.ensure_pair(op).snd

def _make_cxr(letters: str):
    ops = [_car if c == 'a' else _cdr for c in reversed(letters)]
    def _cxr(env, val):
        res = val
        for op in ops:
            res = op(env, res)
        return res
    return _cxr

for n in (1, 2, 3, 4):
    for letters in product("ad", repeat=n):
        letters = "".join(letters)
        expr = "pair"
        for c in reversed(letters):
            expr = f"({'car' if c == 'a' else 'cdr'} {expr})"
        if letters == "a":
            doc = "Return the `car` of `pair`."
        elif letters == "d":
            doc = "Return the `cdr` of `pair`."
        else:
            doc = f"Return the result of `{expr}`."
        builtin_proc(f"c{letters}r", 1, 1, display_params=("pair",), doc=doc)(_make_cxr(letters))

@builtin_proc("set-car!", 2, 2, display_params=("pair", "obj"), doc=
    "Store `obj` in the `car` field of `pair`.\n"
    "It is an error if `pair` is not a pair or is an immutable literal pair.\n"
    "Returns an unspecified value.")
def _builtin_set_car(env, pair, obj) -> Unspecified:
    Pair.ensure_pair(pair).set_fst(obj)
    return Unspecified()

@builtin_proc("set-cdr!", 2, 2, display_params=("pair", "obj"), doc=
    "Store `obj` in the `cdr` field of `pair`.\n"
    "It is an error if `pair` is not a pair or is an immutable literal pair.\n"
    "Returns an unspecified value.")
def _builtin_set_cdr(env, pair, obj) -> Unspecified:
    Pair.ensure_pair(pair).set_snd(obj)
    return Unspecified()

@builtin_proc("null?", 1, 1, display_params=("obj",), doc=
    "Return `#t` if `obj` is the empty list, otherwise return `#f`.")
def _builtin_is_null(env, op) -> Boolean:
    return Boolean(isinstance(op, Nil))

@builtin_proc("list?", 1, 1, display_params=("obj",), doc=
    "Return `#t` if `obj` is a proper list, otherwise return `#f`.\n"
    "A proper list is a finite chain of pairs terminated by the empty list.")
def _builtin_is_list(env, op) -> Boolean:
    return Boolean(is_list(op))

@builtin_proc("list", 0, None, display_params=("obj", "..."), doc=
    "Return a newly allocated list whose elements are `obj ...`.\n"
    "Return the empty list if no `obj` is given.")
def _builtin_list(env, *ops) -> Pair | Nil:
    if not ops:
        return Nil()
    return make_list(list(ops))

@builtin_proc("length", 1, 1, display_params=("list",), doc=
    "Return the number of elements in `list`.\n"
    "It is an error if `list` is not a proper list.")
def _builtin_length(env, op) -> Number:
    op = ensure_list(op, nullable=True)
    length = 0
    while not isinstance(op, Nil):
        length += 1
        op = cast(Pair, op).snd
    return Number.Integer(length)

@builtin_proc("append", 0, None, display_params=("list", "..."), doc=
    "Return a list consisting of the elements of the given lists in order.\n"
    "The last argument is not required to be a list;\n"
    "if it is not, it becomes the final `cdr` of the result.\n"
    "If no arguments are given, return the empty list.")
def _builtin_append(env, *ops) -> Pair | Nil:
    if not ops:
        return Nil()
    accs = [ensure_list(op, nullable=True) for op in ops[:-1]]
    rest = ops[-1]
    res = Nil()
    res_cur = None
    for op in accs:
        op_cur = op
        while not isinstance(op_cur, Nil):
            op_cur = cast(Pair, op_cur)
            if isinstance(res, Nil):
                res = Pair(op_cur.fst, Nil())
                res_cur = res
            else:
                assert res_cur is not None
                res_cur.snd = Pair(op_cur.fst, Nil())
                res_cur = res_cur.snd
            op_cur = op_cur.snd
    if isinstance(res, Nil):
        res = rest
    else:
        assert res_cur is not None
        res_cur.snd = rest
    return res

@builtin_proc("reverse", 1, 1, display_params=("list",), doc=
    "Return a newly allocated list consisting of the elements of `list` in reverse order.\n"
    "It is an error if `list` is not a proper list.")
def _builtin_reverse(env, op) -> Pair | Nil:
    op = ensure_list(op, nullable=True)
    res = Nil()
    cur = op
    while not isinstance(cur, Nil):
        cur = cast(Pair, cur)
        res = Pair(cur.fst, res)
        cur = cur.snd
    return res

@builtin_proc("list-tail", 2, 2, display_params=("list", "k"), doc=
    "Return the sublist of `list` obtained by omitting the first `k` elements.\n"
    "It is an error if `k` is not a non-negative integer or `list` has fewer than `k` elements.")
def _builtin_list_tail(env, op1, op2) -> Pair | Nil:
    op1 = ensure_list(op1, nullable=True)
    op2 = Number.ensure_integer(op2)
    if op2 < Number.Integer(0):
        raise InvalidValue("index must be a non-negative integer")
    k = op2.to_python_int()
    res = op1
    while k > 0:
        if isinstance(res, Nil):
            raise InvalidValue(f"list has fewer than {op2.to_python_int()} elements")
        res = _cdr(env, res)
        k -= 1
    assert isinstance(res, (Nil, Pair))
    return res

@builtin_proc("list-ref", 2, 2, display_params=("list", "k"), doc=
    "Return the `k`-th element of `list`, counting from zero.\n"
    "It is an error if `k` is not a non-negative integer less than the length of `list`.")
def _builtin_list_ref(env, op1, op2) -> DataType:
    tail = _builtin_list_tail(env, op1, op2)
    if isinstance(tail, Nil):
        raise InvalidValue("index must be less than length")
    return _car(env, tail)

@builtin_proc("vector?", 1, 1, display_params=("obj",), doc=
    "Return `#t` if `obj` is a vector, otherwise return `#f`.")
def _builtin_is_vector(env, op) -> Boolean:
    return Boolean(isinstance(op, Vector))

@builtin_proc("make-vector", 1, 2, display_params=("k", "[fill]"), doc=
    "Return a newly allocated vector of length `k`.\n"
    "If `fill` is given, every element is initialized to `fill`;\n"
    "otherwise the elements are uninitialized,\n"
    "and accessing an uninitialized element is an error.\n"
    "It is an error if `k` is not a non-negative integer.")
def _builtin_make_vector(env, op1, op2=None) -> Vector:
    k = Number.ensure_integer(op1).to_python_int()
    if k < 0:
        raise InvalidValue("length must be a non-negative integer")
    return Vector.make_vector(k, None if op2 is None else op2)

@builtin_proc("vector", 0, None, display_params=("obj", "..."), doc=
    "Return a newly allocated vector whose elements are `obj ...`.")
def _builtin_vector(env, *ops) -> Vector:
    return Vector(list(ops))

@builtin_proc("vector-length", 1, 1, display_params=("vector",), doc=
    "Return the number of elements in `vector`.")
def _builtin_vector_length(env, op) -> Number:
    return Number.Integer(len(Vector.ensure_vector(op)))

@builtin_proc("vector-ref", 2, 2, display_params=("vector", "k"), doc=
    "Return the element at index `k` of `vector`.\n"
    "It is an error if `k` is not a valid index or if the element is uninitialized.")
def _builtin_vector_ref(env, op1, op2) -> DataType:
    vec = Vector.ensure_vector(op1)
    k = Number.ensure_integer(op2).to_python_int()
    return vec.ref(k)

@builtin_proc("vector-set!", 3, 3, display_params=("vector", "k", "obj"), doc=
    "Store `obj` in `vector` at index `k`.\n"
    "It is an error if `k` is not a valid index or if `vector` is an immutable literal vector.\n"
    "Returns an unspecified value.")
def _builtin_vector_set(env, op1, op2, op3) -> Unspecified:
    vec = Vector.ensure_vector(op1)
    k = Number.ensure_integer(op2).to_python_int()
    vec.set(k, op3)
    return Unspecified()

@builtin_proc("vector->list", 1, 1, display_params=("vector",), doc=
    "Return a newly allocated list consisting of the elements of `vector` in order.\n"
    "It is an error if `vector` contains uninitialized elements.")
def _builtin_vector2list(env, op) -> Pair | Nil:
    return vector2list(Vector.ensure_vector(op))

@builtin_proc("list->vector", 1, 1, display_params=("list",), doc=
    "Return a newly allocated vector whose elements are the elements of `list`.")
def _builtin_list2vector(env, op) -> Vector:
    return list2vector(ensure_list(op, nullable=True))

@builtin_proc("vector-fill!", 2, 2, display_params=("vector", "obj"), doc=
    "Replace every element of `vector` with `obj`.\n"
    "It is an error if `vector` is an immutable literal vector.\n"
    "Returns an unspecified value.")
def _builtin_vector_fill(env, op1, op2) -> Unspecified:
    Vector.ensure_vector(op1).fill(op2)
    return Unspecified()

@builtin_proc("memq", 2, 2, display_params=("obj", "list"), doc=
    "Return the first sublist of `list` whose `car` is `eq?` to `obj`,\n"
    "or `#f` if no such element exists.\n"
    "It is an error if `list` is not a proper list.")
def _builtin_memq(env, obj, lst) -> Pair | Boolean:
    lst = ensure_list(lst, nullable=True)
    while not isinstance(lst, Nil):
        lst = cast(Pair, lst)
        if eq(obj, lst.fst):
            return lst
        lst = lst.snd
    return Boolean(False)

@builtin_proc("memv", 2, 2, display_params=("obj", "list"), doc=
    "Return the first sublist of `list` whose `car` is `eqv?` to `obj`,\n"
    "or `#f` if no such element exists.\n"
    "It is an error if `list` is not a proper list.")
def _builtin_memv(env, obj, lst) -> Pair | Boolean:
    lst = ensure_list(lst, nullable=True)
    while not isinstance(lst, Nil):
        lst = cast(Pair, lst)
        if eqv(obj, lst.fst):
            return lst
        lst = lst.snd
    return Boolean(False)

@builtin_proc("member", 2, 2, display_params=("obj", "list"), doc=
    "Return the first sublist of `list` whose `car` is `equal?` to `obj`,\n"
    "or `#f` if no such element exists.\n"
    "It is an error if `list` is not a proper list.")
def _builtin_member(env, obj, lst) -> Pair | Boolean:
    lst = ensure_list(lst, nullable=True)
    while not isinstance(lst, Nil):
        lst = cast(Pair, lst)
        if equal(obj, lst.fst):
            return lst
        lst = lst.snd
    return Boolean(False)

@builtin_proc("assq", 2, 2, display_params=("obj", "alist"), doc=
    "Return the first pair in `alist` whose `car` is `eq?` to `obj`,\n"
    "or `#f` if no such pair exists.\n"
    "`alist` must be a proper list of pairs.")
def _builtin_assq(env, obj, lst) -> Pair | Boolean:
    lst = ensure_list(lst, nullable=True)
    while not isinstance(lst, Nil):
        lst = cast(Pair, lst)
        entry = Pair.ensure_pair(lst.fst)
        if eq(obj, entry.fst):
            return entry
        lst = lst.snd
    return Boolean(False)

@builtin_proc("assv", 2, 2, display_params=("obj", "alist"), doc=
    "Return the first pair in `alist` whose `car` is `eqv?` to `obj`,\n"
    "or `#f` if no such pair exists.\n"
    "`alist` must be a proper list of pairs.")
def _builtin_assv(env, obj, lst) -> Pair | Boolean:
    lst = ensure_list(lst, nullable=True)
    while not isinstance(lst, Nil):
        lst = cast(Pair, lst)
        entry = Pair.ensure_pair(lst.fst)
        if eqv(obj, entry.fst):
            return entry
        lst = lst.snd
    return Boolean(False)

@builtin_proc("assoc", 2, 2, display_params=("obj", "alist"), doc=
    "Return the first pair in `alist` whose `car` is `equal?` to `obj`,\n"
    "or `#f` if no such pair exists.\n"
    "`alist` must be a proper list of pairs.")
def _builtin_assoc(env, obj, lst) -> Pair | Boolean:
    lst = ensure_list(lst, nullable=True)
    while not isinstance(lst, Nil):
        lst = cast(Pair, lst)
        entry = Pair.ensure_pair(lst.fst)
        if equal(obj, entry.fst):
            return entry
        lst = lst.snd
    return Boolean(False)
