import runtime
import sys


if __name__ == "__main__":
    if sys.argv[1:]:
        runtime.run_source(sys.argv[1])
    else:
        shell = runtime.Shell()
        shell.loop()