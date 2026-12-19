from .environment import Environment
from .datatypes import DataType, Unspecified, scheme_eqv_key
from .evaluator import scheme_evaluate, scheme_evaluate_seq, TailEval, TailCall, TailApply, trampoline
from .datatypes.container import list_to_python_list, ensure_list, Pair, Nil, make_list, Vector
from .datatypes.boolean import Boolean
from .datatypes.text import Symbol
from .datatypes.applicable import Applicable, Procedure, Macro
from .datatypes.promise import Promise
from .exception import ArityError, UnknownIdentifier, InvalidForm


from typing import cast


SPECIALFORM_TABLE = {}


def load_special_forms(bind_to_env: Environment):
    """Caller ensure defining all special forms before call."""
    for k, v in SPECIALFORM_TABLE.items():
        bind_to_env.bind_syntax(k, v)


class _SpecialForm(Applicable):
    def __init__(self, name: str, fn):
        self.name = name
        self.fn = fn

    def call(self, env, operands):
        return self.fn(env, operands)

    def evaluate(self, env):
        assert False


def special_form(name):
    def reg(fn):
        SPECIALFORM_TABLE[name] = _SpecialForm(name, fn)
        return fn
    return reg


def _ensure_args(min: int, max: int | None, got: list[DataType], formname: str) -> list[DataType]:
    if len(got) < min or (max is not None and len(got) > max):
        raise ArityError((min, max), len(got), formname)
    return got


def _is_aux_keyword(env: Environment, val: DataType, name: str) -> bool:
    if not isinstance(val, Symbol) or val.name != name:
        return False
    binding = env.lookup(name)
    if binding is None:
        return True
    return isinstance(binding.value, _SpecialForm) and binding.value.name == name


class _LambdaProcedure(Procedure):
    def render(self):
        if self.parameters and self.param_rest:
            params = f"({' '.join(self.parameters)} . {self.param_rest})"
        elif self.param_rest:
            params = self.param_rest
        else:
            params = f"({' '.join(self.parameters)})"
        return f"#<lambda {params}>"


class _EvaluateUninitialized(Exception):
    pass


class _Uninitialized(DataType):
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if getattr(self, "_initialized", False):
            return
        self._initialized = True

    def render(self) -> str:
        return ""
    
    def evaluate(self, env) -> DataType:
        raise _EvaluateUninitialized


class _UninitGuardEnv(Environment):
    def lookup(self, name: str):
        b = super().lookup(name)
        if b is not None and b.kind == "value" and isinstance(b.value, _Uninitialized):
            raise _EvaluateUninitialized
        return b


@special_form("define")
def _sf_define(env: Environment, ops: list[DataType]) -> Unspecified:
    _ensure_args(2, None, ops, "define")
    sign = ops[0]
    if isinstance(sign, Pair):
        name = Symbol.ensure_symbol(sign.fst).name
        val = _sf_lambda(env, [sign.snd] + ops[1:])
    else:
        _ensure_args(2, 2, ops, "define")
        name = Symbol.ensure_symbol(sign).name
        val = scheme_evaluate(env, ops[1])
    env.bind_value(name, val)
    return Unspecified()

@special_form("define-macro")
def _sf_define_macro(env: Environment, ops: list[DataType]) -> Unspecified:
    _ensure_args(2, None, ops, "define-macro")
    sign = ops[0]
    if not isinstance(sign, Pair):
        raise InvalidForm("invalid signature")
    if not isinstance(sign.snd, (Pair, Nil, Symbol)):
        raise InvalidForm("invalid signature")
    name = Symbol.ensure_symbol(sign.fst).name
    val = Macro(sign.snd, cast(Pair, make_list(ops[1:])), env)
    env.bind_value(name, val)
    return Unspecified()

@special_form("lambda")
def _sf_lambda(env: Environment, ops: list[DataType]) -> _LambdaProcedure:
    _ensure_args(2, None, ops, "lambda")
    if not isinstance(ops[0], (Pair, Nil, Symbol)):
        raise InvalidForm("invalid signature")

    return _LambdaProcedure(ops[0], cast(Pair, make_list(ops[1:])), env)

@special_form("quote")
def _sf_quote(env: Environment, ops: list[DataType]) -> DataType:
    _ensure_args(1, 1, ops, "quote")
    return ops[0]

@special_form("set!")
def _sf_sete(env: Environment, ops: list[DataType]) -> Unspecified:
    _ensure_args(2, 2, ops, "set!")
    var = Symbol.ensure_symbol(ops[0])
    bind_env = Environment.where(env, var.name)
    if bind_env is None:
        raise UnknownIdentifier(var.name)
    val = scheme_evaluate(env, ops[1])
    bind_env.bind_value(var.name, val)
    return Unspecified()

@special_form("if")
def _sf_if(env: Environment, ops: list[DataType]) -> DataType | TailCall:
    _ensure_args(2, 3, ops, "if")
    if Boolean.predicate(scheme_evaluate(env, ops[0])):
        return TailEval(env, ops[1])
    else:
        if not ops[2:]:
            return Unspecified()
        return TailEval(env, ops[2])

@special_form("cond")
def _sf_cond(env: Environment, ops: list[DataType]) -> DataType | TailCall:
    _ensure_args(1, None, ops, "cond")
    place = 0
    for place, clause in enumerate(ops):
        clause = list_to_python_list(ensure_list(clause, nullable=False))
        test_expr = clause[0]
        is_else = False
        if place == len(ops) - 1 and _is_aux_keyword(env, clause[0], "else"):
            is_else = True
            test_res = Boolean(True)
        else:
            test_res = scheme_evaluate(env, test_expr)
        if is_else or Boolean.predicate(test_res):
            execute_exprs = clause[1:]
            if is_else and not execute_exprs:
                raise InvalidForm("else clause must include at least one expression")
            if not is_else and len(execute_exprs) == 2:
                if _is_aux_keyword(env, execute_exprs[0], "=>"):
                    proc = scheme_evaluate(env, execute_exprs[1])
                    return TailApply(env, proc, [test_res])
            return scheme_evaluate_seq(env, execute_exprs, test_res)
    return Unspecified()

@special_form("case")
def _sf_case(env: Environment, ops: list[DataType]) -> DataType | TailCall:
    _ensure_args(2, None, ops, "case")
    key_expr = ops[0]
    clauses = ops[1:]
    key = scheme_evaluate(env, key_expr)
    seen_data: dict[tuple, DataType] = {}
    else_exprs = None
    for i, clause in enumerate(clauses):
        clause = cast(Pair, ensure_list(clause, nullable=False))
        datum_exprs, exprs = clause.fst, clause.snd
        if i == len(clauses) - 1 and _is_aux_keyword(env, datum_exprs, "else"):
            else_exprs = exprs
            continue
        datum_list = list_to_python_list(ensure_list(datum_exprs, nullable=True))
        for datum in datum_list:
            key_datum = scheme_eqv_key(datum)
            if key_datum in seen_data:
                raise InvalidForm("duplicate datum")
            seen_data[key_datum] = exprs
    key_val = scheme_eqv_key(key)
    if key_val in seen_data:
        execute_exprs = list_to_python_list(ensure_list(seen_data[key_val], nullable=False))
        return scheme_evaluate_seq(env, execute_exprs, Unspecified())
    elif else_exprs is not None:
        execute_exprs = list_to_python_list(ensure_list(else_exprs, nullable=False))
        return scheme_evaluate_seq(env, execute_exprs, Unspecified())
    return Unspecified()

@special_form("and")
def _sf_and(env: Environment, ops: list[DataType]) -> DataType | TailCall:
    _ensure_args(0, None, ops, "and")
    if not ops:
        return Boolean(True)
    for e in ops[:-1]:
        res = scheme_evaluate(env, e)
        if not Boolean.predicate(res):
            return res
    return TailEval(env, ops[-1])

@special_form("or")
def _sf_or(env: Environment, ops: list[DataType]) -> DataType | TailCall:
    _ensure_args(0, None, ops, "or")
    if not ops:
        return Boolean(False)
    for e in ops[:-1]:
        res = scheme_evaluate(env, e)
        if Boolean.predicate(res):
            return res
    return TailEval(env, ops[-1])

@special_form("let")
def _sf_let(env: Environment, ops: list[DataType]) -> DataType | TailCall:
    _ensure_args(2, None, ops, "let")
    if isinstance(ops[0], Symbol):
        var = ops[0].name
        _ensure_args(3, None, ops, "let")
        bindings = list_to_python_list(ensure_list(ops[1], nullable=True))
        body = ops[2:]
    else:
        var = None
        bindings = list_to_python_list(ensure_list(ops[0], nullable=True))
        body = ops[1:]
    new_env = Environment(env)
    seen_name = set()
    params = []
    args = []
    for binding_raw in bindings:
        binding = list_to_python_list(ensure_list(binding_raw, nullable=True))
        if len(binding) != 2:
            raise InvalidForm("binding must have a length of 2")
        symbol = Symbol.ensure_symbol(binding[0])
        if symbol.name in seen_name:
            raise InvalidForm("duplicate binding")
        seen_name.add(symbol.name)
        params.append(symbol)
        args.append(scheme_evaluate(env, binding[1]))
    if var is None:
        for symbol, val in zip(params, args):
            new_env.bind_value(symbol.name, val)
        return scheme_evaluate_seq(new_env, body, Unspecified())
    proc = _LambdaProcedure(
        make_list(params),
        cast(Pair, make_list(body)),
        new_env,
    )
    new_env.bind_value(var, proc)
    return TailApply(env, proc, args)

@special_form("let*")
def _sf_letS(env: Environment, ops: list[DataType]) -> DataType | TailCall:
    _ensure_args(2, None, ops, "let*")
    bindings = list_to_python_list(ensure_list(ops[0], nullable=True))
    body = ops[1:]
    cur_env = env
    if not bindings:
        cur_env = Environment(env)
    else:
        for binding_raw in bindings:
            binding = list_to_python_list(ensure_list(binding_raw, nullable=True))
            if len(binding) != 2:
                raise InvalidForm("binding must have a length of 2")
            symbol = Symbol.ensure_symbol(binding[0])
            cur_env = Environment(cur_env)
            cur_env.bind_value(symbol.name, scheme_evaluate(cur_env, binding[1]))
    return scheme_evaluate_seq(cur_env, body, Unspecified())

@special_form("letrec")
def _sf_letrec(env: Environment, ops: list[DataType]) -> DataType | TailCall:
    _ensure_args(2, None, ops, "letrec")
    body = ops[1:]
    new_env = _UninitGuardEnv(env)
    seen_name = set()
    evaluated_binding: list[tuple[str, DataType]] = []
    bindings = []
    for b in list_to_python_list(ensure_list(ops[0], nullable=True)):
        b_lst = list_to_python_list(ensure_list(b, nullable=True))
        if len(b_lst) != 2:
            raise InvalidForm("binding must have a length of 2")
        bindings.append(b_lst)
    for binding in bindings:
        symbol = Symbol.ensure_symbol(binding[0])
        if symbol.name in seen_name:
            raise InvalidForm("duplicate binding") 
        seen_name.add(symbol.name)
        new_env.bind_value(symbol.name, _Uninitialized())
    for binding in bindings:
        symbol = Symbol.ensure_symbol(binding[0])
        try:
            evaluated_binding.append((symbol.name, scheme_evaluate(new_env, binding[1])))
        except _EvaluateUninitialized:
            raise InvalidForm("binding with an uninitialized variable") 
    for n, v in evaluated_binding:
        new_env.bind_value(n, v)
    return scheme_evaluate_seq(new_env, body, Unspecified())

@special_form("begin")
def _sf_begin(env: Environment, ops: list[DataType]) -> DataType | TailCall:
    return scheme_evaluate_seq(env, _ensure_args(1, None, ops, "begin"), Unspecified())


def _handle_quasi(env: Environment, quoted: DataType, quasi_depth: int) -> DataType:
    if isinstance(quoted, Vector):
        lst = quoted.to_python_list()
        assert all(e is not None for e in lst)
        return Vector.literal(
            [_handle_quasi(env, e, quasi_depth) for e in cast(list[DataType], lst)]
        )
    if not isinstance(quoted, Pair):
        return quoted
    
    if _is_aux_keyword(env, quoted.fst, "quasiquote"):
        lst = list_to_python_list(ensure_list(quoted, nullable=True))
        _ensure_args(1, 1, lst[1:], "quasiquote")
        return make_list([lst[0], _handle_quasi(env, lst[1], quasi_depth+1)], immutable=True)
    is_unquote = _is_aux_keyword(env, quoted.fst, "unquote")
    is_unquote_splicing = _is_aux_keyword(env, quoted.fst, "unquote-splicing")
    if is_unquote or is_unquote_splicing:
        lst = list_to_python_list(ensure_list(quoted, nullable=True))
        _ensure_args(1, 1, lst[1:], "unquote" if is_unquote else "unquote-splicing")
        if quasi_depth == 1:
            return scheme_evaluate(env, lst[1])
        return make_list([lst[0], _handle_quasi(env, lst[1], quasi_depth-1)], immutable=True)
    if isinstance(quoted.fst, Pair) and _is_aux_keyword(env, quoted.fst.fst, "unquote-splicing"):
        lst = list_to_python_list(ensure_list(quoted.fst, nullable=True))
        _ensure_args(1, 1, lst[1:], "unquote-splicing")
        if quasi_depth == 1:
            spliced = list_to_python_list(
                ensure_list(scheme_evaluate(env, lst[1]), nullable=True)
            )
            tail =_handle_quasi(env, quoted.snd, quasi_depth)
            for item in reversed(spliced):
                tail = Pair(item, tail)
            return tail
        return Pair(
            make_list([lst[0], _handle_quasi(env, lst[1], quasi_depth - 1)], immutable=True),
            _handle_quasi(env, quoted.snd, quasi_depth),
            immutable=True,
        )

    return Pair(
        _handle_quasi(env, quoted.fst, quasi_depth),
        _handle_quasi(env, quoted.snd, quasi_depth),
        immutable=True
    )


@special_form("quasiquote")
def _sf_quasiquote(env: Environment, ops: list[DataType]) -> DataType:
    quoted = _ensure_args(1, 1, ops, "quasiquote")[0]
    return _handle_quasi(env, quoted, 1)

@special_form("delay")
def _sf_delay(env: Environment, ops: list[DataType]) -> DataType:
    return Promise(env, _ensure_args(1, 1, ops, "delay")[0])

@special_form("do")
def _sf_do(env: Environment, ops: list[DataType]) -> DataType | TailCall:
    ops = _ensure_args(2, None, ops, "do")
    head = list_to_python_list(ensure_list(ops[0], nullable=True))
    test_group = list_to_python_list(ensure_list(ops[1], nullable=True))
    if len(test_group) == 0:
        raise InvalidForm("no test expression")
    cmds = ops[2:]
    seen_group = {}
    for group in head:
        group_lst = list_to_python_list(ensure_list(group, nullable=True))
        if len(group_lst) < 2 or len(group_lst) > 3:
            raise InvalidForm("a variable group must have a length of 2 or 3")
        var = Symbol.ensure_symbol(group_lst[0])
        init = group_lst[1]
        step = group_lst[2] if group_lst[2:] else None
        if var.name in seen_group:
            raise InvalidForm("duplicate variable name")
        seen_group[var.name] = (init, step)
    new_env = Environment(env)
    for name, (init, _) in seen_group.items():
        new_env.bind_value(name, scheme_evaluate(env, init))
    while(not Boolean.predicate(scheme_evaluate(new_env, test_group[0]))):
        trampoline(scheme_evaluate_seq(new_env, cmds, Unspecified()))
        step_pairs = []
        for name, (_, step) in seen_group.items():
            if step is None:
                continue
            step_pairs.append((name, scheme_evaluate(new_env, step)))
        for name, val in step_pairs:
            new_env.bind_value(name, val)
    return scheme_evaluate_seq(new_env, test_group[1:], Unspecified())
