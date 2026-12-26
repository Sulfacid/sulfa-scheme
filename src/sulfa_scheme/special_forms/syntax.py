from . import special_form, ensure_arity, auxiliary_keyword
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
        rules.append(SyntaxRule.from_raw(pattern_raw.snd, rule_parts[1], frozenset(l.name for l in literals)))
    if not rules:
        raise InvalidForm("syntax-rules requires at least one rule")
    return SyntaxTransformer(env, name, literals, rules)


auxiliary_keyword("syntax-rules", doc=
    "(syntax-rules (literal ...) (pattern template) ...)\n"
    "\n"
    "A transformer specification for `define-syntax`, `let-syntax`, and `letrec-syntax`.\n"
    "See `(help define-syntax)`, `(help let-syntax)`, and `(help letrec-syntax)`.\n"
    "`literal ...` lists identifiers that must match themselves literally.\n"
    "Each rule is a `(pattern template)` pair.\n"
    "The first element of a pattern is the keyword position and is not matched against the input.\n"
    "Identifiers in a pattern that are not literals or `...` are pattern variables and match any datum.\n"
    "A pattern variable followed by `...` matches zero or more elements;\n"
    "dotted patterns `(a b . rest)` match improper lists.\n"
    "In templates, pattern variables are replaced by their matched values,\n"
    "and `...` repeats the preceding template element for each matched element.")


def _do_define_syntax(env: Environment, symbol: Symbol, syntaxrules_raw: DataType, doc: str | None=None):
    transformer = _parse_syntax_rules(env, symbol.name, syntaxrules_raw)
    env.bind(symbol.idkey(), transformer, kind="syntax", doc=doc)
    return Transition.one_value(Unspecified())


@special_form("define-syntax", doc=
    "(define-syntax keyword transformer)\n"
    "\n"
    "Bind `keyword` as a syntactic keyword in the current environment.\n"
    "`transformer` must be a `(syntax-rules ...)` specification.\n"
    "See `(help syntax-rules)` for the transformer format.\n"
    "When `keyword` appears as the first element of a list form,\n"
    "the form is expanded according to the transformer's rules before it is evaluated.\n"
    "No documentation is attached to the binding; use `define-syntax/doc` to attach one.\n"
    "Returns an unspecified value.")
def _sf_define_syntax(env: Environment, ops: Sequence[DataType]) -> Transition:
    ensure_arity(2, 2, ops, "define-syntax")
    return _do_define_syntax(env, Symbol.ensure_symbol(ops[0]), ops[1])


@special_form("define-syntax/doc", doc=
    "(define-syntax/doc keyword doc transformer)\n"
    "\n"
    "The same as `define-syntax`, except that the literal string `doc` is attached to `keyword`.\n"
    "Returns an unspecified value.")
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


@special_form("let-syntax", doc=
    "(let-syntax ((keyword transformer) ...) body ...)\n"
    "\n"
    "Bind each `keyword` to its `transformer` in a new environment and evaluate `body ...` in it.\n"
    "Each `transformer` must be a `(syntax-rules ...)` specification;\n"
    "see `(help syntax-rules)` for the transformer format.\n"
    "The transformers are created in the outer environment,\n"
    "so they cannot refer to the keywords being defined.\n"
    "Returns the value of the last expression of `body ...`.")
def _sf_let_syntax(env: Environment, ops: Sequence[DataType]) -> Transition:
    return _make_let_syntax(env, ops, "let-syntax", recursive=False)


@special_form("letrec-syntax", doc=
    "(letrec-syntax ((keyword transformer) ...) body ...)\n"
    "\n"
    "Like `let-syntax`, but the transformers are created in the new environment.\n"
    "Each `transformer` must be a `(syntax-rules ...)` specification;\n"
    "see `(help syntax-rules)` for the transformer format.\n"
    "They may refer to the keywords being defined, including recursively.\n"
    "Returns the value of the last expression of `body ...`.")
def _sf_letrec_syntax(env: Environment, ops: Sequence[DataType]) -> Transition:
    return _make_let_syntax(env, ops, "letrec-syntax", recursive=True)
