from evaluater import Environment
from scheme_builtins import load_builtins
from special_forms import reg_special_forms


def scheme_init() -> Environment:
    """load special forms and builtins and return a global environment"""
    global_env = Environment(None)
    reg_special_forms()
    load_builtins()
    return global_env