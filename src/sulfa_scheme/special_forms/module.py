from . import special_form, ensure_arity
from ..datatypes import Unspecified
from ..datatypes.text import Symbol
from ..evaluator.core import Transition
from ..module_manager import ModuleEnv, current_module_mgr
from ..environment import Environment
from ..exception import InvalidForm


@special_form("export", doc=
    "(export name ...)\n"
    "\n"
    "Declare names exported by the current module.\n"
    "Outside module loading this form has no effect.")
def _sf_export(env: Environment, ops):
    if not env.is_scope_top:
        raise InvalidForm("`export` form must be in a top environment.")
    if isinstance(env, ModuleEnv):
        for op in ops:
            env.module_data.export_names.append(Symbol.ensure_symbol(op).name)
    return Transition.one_value(Unspecified())


@special_form("import", doc=
    "(import module)\n"
    "\n"
    "Import the module named by the identifier `module`.\n"
    "Every exported binding is bound as `module/name` in the current top-level environment.\n"
    "Returns an unspecified value.")
def _sf_import(env: Environment, ops):
    ensure_arity(1, 1, ops, "import")
    symbol = Symbol.ensure_symbol(ops[0])
    return current_module_mgr().import_module(symbol.name, env)
