from .environment import Environment
from .scheme_builtins import load_builtins
from .special_forms import load_special_forms


def scheme_init() -> Environment:
    """load special forms and builtins and return a global environment"""
    global_env = Environment(None)
    load_builtins(global_env)
    load_special_forms(global_env)
    return global_env