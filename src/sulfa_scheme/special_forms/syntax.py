from . import special_form, ensure_arity
from ..datatypes import DataType, Unspecified
from ..datatypes.container import Pair, ensure_list, list_to_python_list
from ..datatypes.text import Symbol, String
from ..datatypes.convert import add_tags
from ..datatypes.syntax import SyntaxRule, SyntaxTransformer
from ..environment import Environment, TAG_GEN
from ..evaluator.core import Transition, make_seq_transition
from ..exception import InvalidForm


from typing import Sequence


def _parse_syntax_rules(env: Environment, name: str, spec: DataType) -> SyntaxTransformer:
    if not isinstance(spec, Pair) or not isinstance(spec.fst, Symbol) or spec.fst.name != "syntax-rules":
        raise InvalidForm("transformer specification must be a syntax-rules form")
    parts = list_to_python_list(spec)
    if len(parts) < 2:
        raise InvalidForm("syntax-rules requires a literals list")
    literals = [Symbol.ensure_symbol(literal) for literal in list_to_python_list(ensure_list(parts[1], nullable=True))]
    rules: list[SyntaxRule] = []
    for rule_raw in parts[2:]:
        rule_parts = list_to_python_list(ensure_list(rule_raw, nullable=False))
        if len(rule_parts) != 2:
            raise InvalidForm("syntax rule must contain a pattern and a template")
        pattern_raw = rule_parts[0]
        if not isinstance(pattern_raw, Pair):
            raise InvalidForm("syntax rule pattern must be a list")
        rules.append(SyntaxRule(pattern_raw, rule_parts[1], literals))
    if not rules:
        raise InvalidForm("syntax-rules requires at least one rule")
    return SyntaxTransformer(env, name, literals, rules)


def _do_define_syntax(env: Environment, symbol: Symbol, syntaxrules_raw: DataType, doc: str | None=None):
    transformer = _parse_syntax_rules(env, symbol.name, syntaxrules_raw)
    env.bind(symbol.idkey(), transformer, kind="syntax", doc=doc)
    return Transition.one_value(Unspecified())


@special_form("define-syntax")
def _sf_define_syntax(env: Environment, ops: Sequence[DataType]) -> Transition:
    ensure_arity(2, 2, ops, "define-syntax")
    return _do_define_syntax(env, Symbol.ensure_symbol(ops[0]), ops[1])


@special_form("define-syntax/doc")
def _sf_define_syntax_w_doc(env: Environment, ops: Sequence[DataType]) -> Transition:
    ensure_arity(3, 3, ops, "define-syntax/doc")
    doc = String.ensure_string(ops[1]).content()
    return _do_define_syntax(env, Symbol.ensure_symbol(ops[0]), ops[2], doc)


def _make_let_syntax(env: Environment, ops: Sequence[DataType], formname: str, recursive: bool) -> Transition:
    ensure_arity(2, None, ops, formname)
    bindings = list_to_python_list(ensure_list(ops[0], nullable=True))
    body = list(ops[1:])
    tag = frozenset((TAG_GEN.fresh(),))
    new_env = Environment(env)
    for binding_raw in bindings:
        binding = list_to_python_list(ensure_list(binding_raw, nullable=False))
        if len(binding) != 2:
            raise InvalidForm("syntax binding must have a length of 2")
        name = Symbol.ensure_symbol(binding[0])
        spec = binding[1]
        if recursive:
            spec = add_tags(spec, tag)
            def_env = new_env
        else:
            def_env = env
        transformer = _parse_syntax_rules(def_env, name.name, spec)
        tagged_name = add_tags(name, tag)
        assert isinstance(tagged_name, Symbol)
        new_env.bind(tagged_name.idkey(), transformer, kind="syntax")
    body = [add_tags(statement, tag) for statement in body]
    return make_seq_transition(new_env, body, Unspecified())


@special_form("let-syntax")
def _sf_let_syntax(env: Environment, ops: Sequence[DataType]) -> Transition:
    return _make_let_syntax(env, ops, "let-syntax", recursive=False)


@special_form("letrec-syntax")
def _sf_letrec_syntax(env: Environment, ops: Sequence[DataType]) -> Transition:
    return _make_let_syntax(env, ops, "letrec-syntax", recursive=True)
