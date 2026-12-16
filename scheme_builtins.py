from evaluater import builtin_proc, bind_builtin, BUILTIN_TABLE, Environment
from evaluater import Nil, Unspecified, Boolean, Symbol, Number, Character, Pair, Vector, String, Procedure
import sys


def load_builtins(bind_to_env: Environment):
    bind_builtin("nil", Nil())

    @builtin_proc("exit", 0, 0)
    def _builtin_exit(env) -> Unspecified:
        sys.exit(0)
        return Unspecified()

    @builtin_proc("eqv?", 2, 2)
    def _builtin_eqvq(env, op1, op2) -> Boolean | Unspecified:
        ii = isinstance
        if type(op1) != type(op2):
            return Boolean(False)
        
        if ii(op1, Boolean):
            return Boolean(op1.val == op2.val)
        if ii(op1, Symbol) and False: # TODO
            return Boolean(True)
        if ii(op1, Number): # TODO
            return Boolean(op1 == op2 and op1.exact() == op2.exact())
        if ii(op1, Character) and False: # TODO
            return
        if ii(op1, Nil):
            return Boolean(True)
        if ii(op1, (Pair, Vector, String)):
            return Boolean(op1 is op2)
        if ii(op1, Procedure):
            return Boolean(op1 is op2)
        
        return Unspecified()


    @builtin_proc("=", 2, 2)
    def _builtin_number_equal(env, op1, op2) -> Boolean:
        pass

    for k, v in BUILTIN_TABLE.items():
        bind_to_env.bind(k, v)