from reader import scheme_read
from evaluater import scheme_evaluate, scheme_render, Environment
from exception import SchemeError
from scheme_builtins import load_builtins
from special_forms import reg_special_forms


class Shell:
    def __init__(self):
        pass


    def loop(self):
        global_env = Environment(None)
        reg_special_forms()
        load_builtins()
        while True:
            try:
                exprs = scheme_read(input("scm> "))
                for expr in exprs:
                    print(scheme_render(scheme_evaluate(global_env, expr)))
            except SchemeError as error:
                print("Error:", error)


if __name__ == "__main__":
    shell = Shell()
    shell.loop()