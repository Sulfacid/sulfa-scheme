from . import runtime
import sys


def main():
    if sys.argv[1:]:
        runtime.run_source(sys.argv[1])
    else:
        runtime.shell()


if __name__ == "__main__":
    main()
