from .environment import Environment
from .builtins import load_builtins
from .special_forms import load_special_forms


import sys


if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(0)

def scheme_init() -> Environment:
    """load special forms and builtins and return a global environment"""
    global_env = Environment(None)
    load_builtins(global_env)
    load_special_forms(global_env)
    return global_env