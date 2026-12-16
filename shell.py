from bootstrap import scheme_init
from reader import scheme_read
from evaluater import scheme_evaluate, scheme_render
from exception import SchemeError, UnclosedError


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
                print("Error:", error)
            except KeyboardInterrupt:
                print("\nKeyboardInterrupt")


if __name__ == "__main__":
    shell = Shell()
    shell.loop()