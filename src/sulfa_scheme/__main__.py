from . import runtime, __version__
import sys


def main():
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
    if script is not None:
        env = runtime.run_source(script)
        if interactive:
            runtime.shell(show_banner=show_banner, global_env=env)
    else:
        runtime.shell(show_banner=show_banner)


if __name__ == "__main__":
    main()
