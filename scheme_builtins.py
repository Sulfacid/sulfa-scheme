from evaluater import builtin_proc, bind_builtin, Nil
import sys


def load_builtins():
    bind_builtin("nil", Nil())

    @builtin_proc("exit", 0, 0)
    def _builtin_exit(env):
        sys.exit(0)