from . import bind_builtin, builtin_proc
from ..datatypes import DataType, Unspecified, scheme_eqv, scheme_eq, scheme_equal
from ..datatypes.boolean import Boolean
from ..datatypes.container import Pair, Nil, make_list, ensure_list, is_list, Vector, list_to_python_list
from ..datatypes.convert import list2vector, vector2list
from ..datatypes.number import Number
from ..exception import TypeMismatch, ArityError


from itertools import product
from typing import cast


bind_builtin("nil", Nil())


@builtin_proc("cons", 2, 2)
def _builtin_cons(env, op1, op2) -> Pair:
    return Pair(op1, op2)

@builtin_proc("pair?", 1, 1)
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
        builtin_proc(f"c{letters}r", 1, 1)(_make_cxr(letters))

@builtin_proc("set-car!", 2, 2)
def _builtin_set_car(env, pair, obj) -> Unspecified:
    Pair.ensure_pair(pair).set_fst(obj)
    return Unspecified()

@builtin_proc("set-cdr!", 2, 2)
def _builtin_set_cdr(env, pair, obj) -> Unspecified:
    Pair.ensure_pair(pair).set_snd(obj)
    return Unspecified()

@builtin_proc("null?", 1, 1)
def _builtin_is_null(env, op) -> Boolean:
    return Boolean(isinstance(op, Nil))

@builtin_proc("list?", 1, 1)
def _builtin_is_list(env, op) -> Boolean:
    return Boolean(is_list(op))

@builtin_proc("list", 0, None)
def _builtin_list(env, *ops) -> Pair | Nil:
    if not ops:
        return Nil()
    return make_list(list(ops))

@builtin_proc("length", 1, 1)
def _builtin_length(env, op) -> Number:
    op = ensure_list(op, nullable=True)
    length = 0
    while not isinstance(op, Nil):
        length += 1
        op = cast(Pair, op).snd
    return Number.Integer(length)

@builtin_proc("append", 0, None)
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

@builtin_proc("reverse", 1, 1)
def _builtin_reverse(env, op) -> Pair | Nil:
    op = ensure_list(op, nullable=True)
    res = Nil()
    cur = op
    while not isinstance(cur, Nil):
        cur = cast(Pair, cur)
        res = Pair(cur.fst, res)
        cur = cur.snd
    return res

@builtin_proc("list-tail", 2, 2)
def _builtin_list_tail(env, op1, op2) -> Pair | Nil:
    op1 = ensure_list(op1, nullable=True)
    try:
        op2 = Number.ensure_integer(op2)
    except TypeMismatch:
        raise TypeMismatch("non-negative integer", op2)
    if op2 < Number.Integer(0):
        raise TypeMismatch("non-negative integer", op2)
    k = int(op2.real)
    res = op1
    while k > 0:
        res = _cdr(env, res)
        k -= 1
    assert isinstance(res, (Nil, Pair))
    return res

@builtin_proc("list-ref", 2, 2)
def _builtin_list_ref(env, op1, op2) -> DataType:
    op1 = ensure_list(op1, nullable=True)
    try:
        op2 = Number.ensure_integer(op2)
    except TypeMismatch:
        raise TypeMismatch("non-negative integer", op2)
    if op2 < Number.Integer(0):
        raise TypeMismatch("non-negative integer", op2)
    k = int(op2.real)
    res = op1
    while k > 0:
        res = _cdr(env, res)
        k -= 1
    assert isinstance(res, (Nil, Pair))
    return _car(env, res)

@builtin_proc("vector?", 1, 1)
def _builtin_is_vector(env, op) -> Boolean:
    return Boolean(isinstance(op, Vector))

@builtin_proc("make-vector", 1, 2)
def _builtin_make_vector(env, op1, op2=None) -> Vector:
    try:
        k = int(Number.ensure_integer(op1).real)
    except TypeMismatch:
        raise TypeMismatch("non-negative integer", op1)
    if k < 0:
        raise TypeMismatch("non-negative integer", op1)
    return Vector.make_vector(k, None if op2 is None else op2)

@builtin_proc("vector", 0, None)
def _builtin_vector(env, *ops) -> Vector:
    return Vector(list(ops))

@builtin_proc("vector-length", 1, 1)
def _builtin_vector_length(env, op) -> Number:
    return Number.Integer(len(Vector.ensure_vector(op)))

@builtin_proc("vector-ref", 2, 2)
def _builtin_vector_ref(env, op1, op2) -> DataType:
    try:
        k = int(Number.ensure_integer(op2).real)
    except TypeMismatch:
        raise TypeMismatch("non-negative integer", op2)
    if k < 0:
        raise TypeMismatch("non-negative integer", op2)
    return Vector.ensure_vector(op1).ref(k)

@builtin_proc("vector-set!", 3, 3)
def _builtin_vector_set(env, op1, op2, op3) -> Unspecified:
    try:
        k = int(Number.ensure_integer(op2).real)
    except TypeMismatch:
        raise TypeMismatch("non-negative integer", op2)
    if k < 0:
        raise TypeMismatch("non-negative integer", op2)
    Vector.ensure_vector(op1).set(k, op3)
    return Unspecified()

@builtin_proc("vector->list", 1, 1)
def _builtin_vector2list(env, op) -> Pair | Nil:
    return vector2list(Vector.ensure_vector(op))

@builtin_proc("list->vector", 1, 1)
def _builtin_list2vector(env, op) -> Vector:
    return list2vector(ensure_list(op, nullable=True))

@builtin_proc("vector-fill!", 2, 2)
def _builtin_vector_fill(env, op1, op2) -> Unspecified:
    Vector.ensure_vector(op1).fill(op2)
    return Unspecified()

@builtin_proc("memq", 2, 2)
def _builtin_memq(env, obj, lst) -> Pair | Boolean:
    lst = ensure_list(lst, nullable=False)
    while not isinstance(lst, Nil):
        lst = cast(Pair, lst)
        if scheme_eq(obj, lst.fst):
            return lst
        lst = lst.snd
    return Boolean(False)

@builtin_proc("memv", 2, 2)
def _builtin_memv(env, obj, lst) -> Pair | Boolean:
    lst = ensure_list(lst, nullable=False)
    while not isinstance(lst, Nil):
        lst = cast(Pair, lst)
        if scheme_eqv(obj, lst.fst):
            return lst
        lst = lst.snd
    return Boolean(False)

@builtin_proc("member", 2, 2)
def _builtin_member(env, obj, lst) -> Pair | Boolean:
    lst = ensure_list(lst, nullable=False)
    while not isinstance(lst, Nil):
        lst = cast(Pair, lst)
        if scheme_equal(obj, lst.fst):
            return lst
        lst = lst.snd
    return Boolean(False)

@builtin_proc("assq", 2, 2)
def _builtin_assq(env, obj, lst) -> Pair | Boolean:
    lst = ensure_list(lst, nullable=False)
    while not isinstance(lst, Nil):
        lst = cast(Pair, lst)
        entry = Pair.ensure_pair(lst.fst)
        if scheme_eq(obj, entry.fst):
            return entry
        lst = lst.snd
    return Boolean(False)

@builtin_proc("assv", 2, 2)
def _builtin_assv(env, obj, lst) -> Pair | Boolean:
    lst = ensure_list(lst, nullable=False)
    while not isinstance(lst, Nil):
        lst = cast(Pair, lst)
        entry = Pair.ensure_pair(lst.fst)
        if scheme_eqv(obj, entry.fst):
            return entry
        lst = lst.snd
    return Boolean(False)

@builtin_proc("assoc", 2, 2)
def _builtin_assoc(env, obj, lst) -> Pair | Boolean:
    lst = ensure_list(lst, nullable=False)
    while not isinstance(lst, Nil):
        lst = cast(Pair, lst)
        entry = Pair.ensure_pair(lst.fst)
        if scheme_equal(obj, entry.fst):
            return entry
        lst = lst.snd
    return Boolean(False)
