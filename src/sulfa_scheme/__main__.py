from . import cli, __version__
import sys


def main():
    if hasattr(sys, "set_int_max_str_digits"):
        sys.set_int_max_str_digits(0)
    interactive = False
    script = None
    for arg in sys.argv[1:]:
        if arg in ("-i", "--interactive"):
            interactive = True
        elif arg == "--version":
            print(f"Sulfa Scheme (Acidified) {__version__}")
            return
        elif script is None:
            script = arg
        else:
            print(f"sulfa-scheme: unexpected argument: {arg}", file=sys.stderr)
            sys.exit(2)
    show_banner = interactive or sys.stdin.isatty()
    if interactive:
        cli.shell(show_banner=show_banner, script=script)
    else:
        if script is not None:
            cli.run_source(script=script)
        else:
            cli.shell(show_banner=show_banner)


if __name__ == "__main__":
    main()
