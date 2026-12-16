from bootstrap import scheme_init
from reader import scheme_read
from evaluater import scheme_evaluate, scheme_render
from exception import SchemeError, UnclosedError
from pathlib import Path


class Shell:
    def loop(self):
        global_env = scheme_init()
        while True:
            try:
                read = input("scm> ")
                while True:
                    try:
                        exprs = scheme_read(read)
                    except UnclosedError:
                        read += "\n" + input("...> ")
                    else:
                        break
                for expr in exprs:
                    print(scheme_render(scheme_evaluate(global_env, expr)))
            except SchemeError as error:
                print("ERROR:", error)
            except KeyboardInterrupt:
                print("\nKeyboardInterrupt")


def run_source(filename: str):
    with open(filename, "r", encoding="utf-8") as file:
        program = file.read()
    global_env = scheme_init()
    try:
        for expr in scheme_read(program):
            scheme_evaluate(global_env, expr)
    except SchemeError as error:
        print("ERROR:", error)
    except KeyboardInterrupt:
        print("\nKeyboardInterrupt")
