from .exception import FileError


import sys
import os


def _stdin_char_ready():
    if os.name == 'posix':
        import select
        try:
            r, _, _ = select.select([sys.stdin], [], [], 0)
            return bool(r)
        except (OSError, ValueError, TypeError):
            return True
    else:
        if not sys.stdin.isatty():
            return True
        try:
            import msvcrt
            return msvcrt.kbhit()
        except (ImportError, OSError):
            return True


class InputStream:
    def read_char(self) -> str | None:
        raise NotImplementedError

    def peek_char(self) -> str | None:
        raise NotImplementedError

    def eof(self) -> bool:
        return self.peek_char() is None

    def close(self) -> None:
        pass

    def ready(self) -> bool:
        raise NotImplementedError


class OutputStream:
    def write_str(self, content: str) -> None:
        raise NotImplementedError

    def flush(self) -> None:
        pass

    def close(self) -> None:
        pass


class StringInputStream(InputStream):
    def __init__(self, text: str):
        self._text = text
        self._pos = 0

    def read_char(self) -> str | None:
        if self._pos >= len(self._text):
            return None
        ch = self._text[self._pos]
        self._pos += 1
        return ch

    def peek_char(self) -> str | None:
        if self._pos >= len(self._text):
            return None
        return self._text[self._pos]

    def ready(self) -> bool:
        return True


class StringOutputStream(OutputStream):
    def __init__(self):
        self._parts: list[str] = []

    def write_str(self, content: str) -> None:
        self._parts.append(content)

    def getvalue(self) -> str:
        return "".join(self._parts)


class FileInputStream(InputStream):
    def __init__(self, filename: str):
        try:
            self._file = open(filename, "r", encoding="utf-8")
        except (OSError, ValueError) as e:
            raise FileError(filename, str(e)) from e

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass

    def close(self) -> None:
        self._file.close()

    def _ensure_not_closed(self) -> None:
        if self._file.closed:
            raise FileError(self._file.name, "stream has been closed")

    def read_char(self) -> str | None:
        self._ensure_not_closed()
        ch = self._file.read(1)
        return ch if ch != "" else None

    def peek_char(self) -> str | None:
        self._ensure_not_closed()
        pos = self._file.tell()
        ch = self._file.read(1)
        self._file.seek(pos)
        return ch if ch != "" else None

    def ready(self) -> bool:
        return True


class FileOutputStream(OutputStream):
    def __init__(self, filename: str):
        try:
            self._file = open(filename, "w", encoding="utf-8")
        except (OSError, ValueError) as e:
            raise FileError(filename, str(e)) from e

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass

    def close(self) -> None:
        self._file.close()

    def _ensure_not_closed(self) -> None:
        if self._file.closed:
            raise FileError(self._file.name, "stream has been closed")

    def write_str(self, content: str) -> None:
        self._ensure_not_closed()
        self._file.write(content)

    def flush(self) -> None:
        self._ensure_not_closed()
        self._file.flush()


class StdInputStream(InputStream):
    def __init__(self):
        self._peeked: str | None = None
        self._eof = False

    def read_char(self) -> str | None:
        if self._peeked is not None:
            ch, self._peeked = self._peeked, None
            return ch
        if self._eof:
            return None
        ch = sys.stdin.read(1)
        if ch == "":
            self._eof = True
            return None
        return ch

    def peek_char(self) -> str | None:
        if self._peeked is None and not self._eof:
            ch = sys.stdin.read(1)
            if ch == "":
                self._eof = True
            else:
                self._peeked = ch
        return self._peeked

    def ready(self) -> bool:
        if self._peeked is not None or self._eof:
            return True
        return _stdin_char_ready()


class StdOutputStream(OutputStream):
    def write_str(self, content: str) -> None:
        sys.stdout.write(content)
        sys.stdout.flush()

    def flush(self) -> None:
        sys.stdout.flush()
