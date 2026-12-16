from evaluater import builtin_proc, bind_builtin, BUILTIN_TABLE, Environment, is_list, make_list, ensure_list
from evaluater import eqv
from evaluater import Nil, Unspecified, Boolean, Symbol, Number, Character, Pair, Vector, String, Procedure, Value
from exception import ImmutablePair, TypeMismatch
import sys
import math
from itertools import product
from typing import cast


def _ensure_mutable_pair(val: Value) -> Pair:
    val = Pair.ensure_pair(val)
    if val.immutable:
        raise ImmutablePair(val)
    return val


def load_builtins(bind_to_env: Environment):
    bind_builtin("nil", Nil())

    @builtin_proc("exit", 0, 0)
    def _builtin_exit(env) -> Unspecified:
        sys.exit(0)
        return Unspecified()

    @builtin_proc("eqv?", 2, 2)
    def _builtin_eqv(env, op1, op2) -> Boolean | Unspecified:
        return eqv(op1, op2)


    # ======== Number ========


    @builtin_proc("number?", 1, 1)
    def _builtin_is_number(env, op) -> Boolean:
        return Boolean(isinstance(op, Number))

    @builtin_proc("complex?", 1, 1)
    def _builtin_is_complex(env, op) -> Boolean:
        return _builtin_is_number(env, op)

    @builtin_proc("real?", 1, 1)
    def _builtin_is_real(env, op) -> Boolean:
        return Boolean(Boolean.predicate(_builtin_is_complex(env, op)) and op.is_real())

    @builtin_proc("rational?", 1, 1)
    def _builtin_is_rational(env, op) -> Boolean:
        return _builtin_is_real(env, op)

    @builtin_proc("integer?", 1, 1)
    def _builtin_is_integer(env, op) -> Boolean:
        return Boolean(Boolean.predicate(_builtin_is_rational(env, op)) and op.is_integer())

    @builtin_proc("exact?", 1, 1)
    def _builtin_is_exact(env, op) -> Boolean:
        op = Number.ensure_number(op)
        return Boolean(op.is_exact())

    @builtin_proc("inexact?", 1, 1)
    def _builtin_is_inexact(env, op) -> Boolean:
        return Boolean(not Boolean.predicate(_builtin_is_exact(env, op)))

    def _make_cmp(method):
        def _cmp(env, *ops) -> Boolean:
            for op in ops:
                Number.ensure_number(op)
            return Boolean(all([getattr(ops[i], method)(ops[i + 1]) for i in range(len(ops) - 1)]))
        return _cmp

    _cmps = {symbol: _make_cmp(method) for symbol, method in (
        ("=", "__eq__"), ("<", "__lt__"), ("<=", "__le__"), (">", "__gt__"), (">=", "__ge__"),
    )}
    for symbol, fn in _cmps.items():
        builtin_proc(symbol, 2, None)(fn)

    @builtin_proc("zero?", 1, 1)
    def _builtin_is_zero(env, op) -> Boolean:
        return _cmps["="](env, op, Number.Integer(0))

    @builtin_proc("positive?", 1, 1)
    def _builtin_is_positive(env, op) -> Boolean:
        return _cmps[">"](env, op, Number.Integer(0))

    @builtin_proc("negative?", 1, 1)
    def _builtin_is_negative(env, op) -> Boolean:
        return _cmps["<"](env, op, Number.Integer(0))

    @builtin_proc("even?", 1, 1)
    def _builtin_is_even(env, op) -> Boolean:
        op = Number.ensure_number(op)
        return Boolean(op.is_even())

    @builtin_proc("odd?", 1, 1)
    def _builtin_is_odd(env, op) -> Boolean:
        op = Number.ensure_number(op)
        return Boolean(op.is_odd())

    @builtin_proc("max", 1, None)
    def _builtin_max(env, *ops) -> Number:
        ops = [Number.ensure_number(op) for op in ops]
        res: Number | None = None
        res_exact = True
        for op in ops:
            if not op.is_exact():
                res_exact = False
            if res is None or op > res:
                res = op
        assert res is not None
        return Number.to_exact(res) if res_exact else Number.to_inexact(res)

    @builtin_proc("min", 1, None)
    def _builtin_min(env, *ops) -> Number:
        ops = [Number.ensure_number(op) for op in ops]
        res: Number | None = None
        res_exact = True
        for op in ops:
            if not op.is_exact():
                res_exact = False
            if res is None or op < res:
                res = op
        assert res is not None
        return Number.to_exact(res) if res_exact else Number.to_inexact(res)

    @builtin_proc("+", 0, None)
    def _builtin_add(env, *ops) -> Number:
        ops = [Number.ensure_number(op) for op in ops]
        res: Number = Number.Integer(0)
        for op in ops:
            res += op
        return res

    @builtin_proc("*", 0, None)
    def _builtin_mul(env, *ops) -> Number:
        ops = [Number.ensure_number(op) for op in ops]
        res: Number = Number.Integer(1)
        for op in ops:
            res *= op
        return res

    @builtin_proc("-", 1, None)
    def _builtin_sub(env, *ops) -> Number:
        ops = [Number.ensure_number(op) for op in ops]
        fst, rest = ops[0], ops[1:]
        if rest:
            res: Number = fst
            for op in rest:
                res -= op
            return res
        else:
            return -fst

    @builtin_proc("/", 1, None)
    def _builtin_div(env, *ops) -> Number:
        ops = [Number.ensure_number(op) for op in ops]
        fst, rest = ops[0], ops[1:]
        if rest:
            res: Number = fst
            for op in rest:
                res /= op
            return res
        else:
            return Number.Integer(1) / fst

    @builtin_proc("abs", 1, 1)
    def _builtin_abs(env, op) -> Number:
        return Number.ensure_number(op).abs()

    @builtin_proc("quotient", 2, 2)
    def _builtin_quotient(env, op1, op2) -> Number:
        q, _, __ = Number.ensure_number(op1).qrm(Number.ensure_number(op2))
        return q

    @builtin_proc("remainder", 2, 2)
    def _builtin_remainder(env, op1, op2) -> Number:
        _, r, __ = Number.ensure_number(op1).qrm(Number.ensure_number(op2))
        return r

    @builtin_proc("modulo", 2, 2)
    def _builtin_modulo(env, op1, op2) -> Number:
        _, __, m = Number.ensure_number(op1).qrm(Number.ensure_number(op2))
        return m

    @builtin_proc("gcd", 0, None)
    def _builtin_gcd(env, *ops) -> Number:
        ops = [Number.ensure_number(n) for n in ops]
        return Number.gcd(*ops)

    @builtin_proc("lcm", 0, None)
    def _builtin_lcm(env, *ops) -> Number:
        ops = [Number.ensure_number(n) for n in ops]
        return Number.lcm(*ops)

    @builtin_proc("numerator", 1, 1)
    def _builtin_numerator(env, op) -> Number:
        return Number.ensure_number(op).numerator()

    @builtin_proc("denominator", 1, 1)
    def _builtin_denominator(env, op) -> Number:
        return Number.ensure_number(op).denominator()

    @builtin_proc("floor", 1, 1)
    def _builtin_floor(env, op) -> Number:
        return Number.ensure_number(op).floor()

    @builtin_proc("ceil", 1, 1)
    def _builtin_ceil(env, op) -> Number:
        return Number.ensure_number(op).ceil()

    @builtin_proc("round", 1, 1)
    def _builtin_round(env, op) -> Number:
        return Number.ensure_number(op).round()

    @builtin_proc("truncate", 1, 1)
    def _builtin_truncate(env, op) -> Number:
        return Number.ensure_number(op).trunc()

    @builtin_proc("rationalize", 2, 2)
    def _builtin_rationalize(env, op1, op2) -> Number:
        return Number.ensure_number(op1).rationalize(Number.ensure_number(op2))

    @builtin_proc("exact->inexact", 1, 1)
    def _builtin_e2i(env, op) -> Number:
        return Number.to_inexact(Number.ensure_number(op))

    @builtin_proc("inexact->exact", 1, 1)
    def _builtin_i2e(env, op) -> Number:
        return Number.to_exact(Number.ensure_number(op))
    
    # TODO math

    # ======== Pair / List =======


    @builtin_proc("cons", 2, 2)
    def _builtin_cons(env, op1, op2) -> Pair:
        return Pair(op1, op2)

    @builtin_proc("pair?", 1, 1)
    def _builtin_is_pair(env, op) -> Boolean:
        return Boolean(isinstance(op, Pair))

    def _car(env, op) -> Value:
        return Pair.ensure_pair(op).fst

    def _cdr(env, op) -> Value:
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
        pair = _ensure_mutable_pair(pair)
        pair.fst = obj
        return Unspecified()

    @builtin_proc("set-cdr!", 2, 2)
    def _builtin_set_cdr(env, pair, obj) -> Unspecified:
        pair = _ensure_mutable_pair(pair)
        pair.snd = obj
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
        ops = [ensure_list(op, nullable=True) for op in ops]
        res = Nil()
        res_cur = None
        for op in ops:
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
    def _builtin_list_ref(env, op1, op2) -> Value:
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


    # ======== Symbol ========


    @builtin_proc("symbol?", 1, 1)
    def _builtin_is_symbol(env, op) -> Boolean:
        return Boolean(isinstance(op, Symbol))

    @builtin_proc("symbol->string", 1, 1)
    def _builtin_symbol2string(env, op) -> String:
        return Symbol.ensure_symbol(op).to_string()

    @builtin_proc("string->symbol", 1, 1)
    def _builtin_string2symbol(env, op) -> Symbol:
        return String.ensure_string(op).to_symbol()


    # ======== Character ========

    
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
            return Boolean(all([getattr(ops[i].downcase(), method)(ops[i + 1]) for i in range(len(ops) - 1)]))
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
        return Character.ensure_char(op).to_int()

    @builtin_proc("integer->char", 1, 1)
    def _builtin_int2char(env, op) -> Character:
        return Number.ensure_integer(op).to_char()

    @builtin_proc("char-upcase", 1, 1)
    def _builtin_char_upcase(env, op) -> Character:
        return Character.ensure_char(op).upcase()

    @builtin_proc("char-downcase", 1, 1)
    def _builtin_char_downcase(env, op) -> Character:
        return Character.ensure_char(op).downcase()


    # ======== String ========


    
    
    # ======== END ========

    for k, v in BUILTIN_TABLE.items():
        bind_to_env.bind(k, v)