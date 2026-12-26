from ..environment import Environment, IdentifierKey
from ..datatypes import DataType
from ..datatypes.text import Symbol
from ..datatypes.container import list_to_python_list, ensure_list
from ..datatypes.invokable import Invokable
from ..exception import ArityError


from typing import Sequence


SPECIALFORM_TABLE: dict[str, tuple[DataType, str | None]] = {}
AUXILIARY_KEYWORDS: dict[str, str] = {}


def auxiliary_keyword(name: str, *, doc: str):
    AUXILIARY_KEYWORDS[name] = doc


def load_special_forms(bind_to_env: Environment):
    """Caller ensure defining all special forms before call."""
    for k, v in SPECIALFORM_TABLE.items():
        bind_to_env.bind(IdentifierKey.base(k), v[0], kind="syntax", doc=v[1])


class _SpecialForm(Invokable):
    TYPENAME = "special-form"

    def __init__(self, name: str, fn):
        self.name = name
        self.fn = fn

    def invoke(self, env, operands):
        return self.fn(env, list_to_python_list(ensure_list(operands, nullable=True)))

    def evaluate(self, env):
        assert False


def special_form(name, *, doc: str | None=None):
    def reg(fn):
        SPECIALFORM_TABLE[name] = (_SpecialForm(name, fn), doc)
        return fn
    return reg


def ensure_arity(min: int, max: int | None, got: Sequence[DataType], formname: str) -> Sequence[DataType]:
    if len(got) < min or (max is not None and len(got) > max):
        raise ArityError((min, max), len(got), formname)
    return got


def is_aux_keyword(env: Environment, val: DataType, name: str) -> bool:
    if not isinstance(val, Symbol) or val.name != name:
        return False
    binding = env.lookup(val.idkey())
    if binding is None:
        return True
    return isinstance(binding.value, _SpecialForm) and binding.value.name == name


from . import conditional, binding, definition, quotation, promise, iteration, sequencing, syntax, help, module
