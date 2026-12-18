from .exception import SchemeError


import sys


class InputStream:
    def read_char(self) -> str | None:
        raise NotImplementedError

    def peek_char(self) -> str | None:
        raise NotImplementedError

    def eof(self) -> bool:
        return self.peek_char() is None

    def close(self) -> None:
        pass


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


class StringOutputStream(OutputStream):
    def __init__(self):
        self._parts: list[str] = []

    def write_str(self, content: str) -> None:
        self._parts.append(content)

    def getvalue(self) -> str:
        return "".join(self._parts)


class FileInputStream(InputStream):
    def __init__(self, filename: str):
        self._file = open(filename, "r", encoding="utf-8")

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass

    def close(self) -> None:
        self._file.close()

    def _ensure_not_closed(self) -> None:
        if self._file.closed:
            raise SchemeError("stream is closed")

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


class FileOutputStream(OutputStream):
    def __init__(self, filename: str):
        self._file = open(filename, "w", encoding="utf-8")

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass

    def close(self) -> None:
        self._file.close()

    def _ensure_not_closed(self) -> None:
        if self._file.closed:
            raise SchemeError("stream is closed")

    def write_str(self, content: str) -> None:
        self._ensure_not_closed()
        self._file.write(content)

    def flush(self) -> None:
        self._ensure_not_closed()
        self._file.flush()


class StdInputStream(InputStream):
    def __init__(self):
        self._peeked: str | None = None

    def read_char(self) -> str | None:
        if self._peeked is not None:
            ch, self._peeked = self._peeked, None
            return ch
        ch = sys.stdin.read(1)
        return ch if ch != "" else None

    def peek_char(self) -> str | None:
        if self._peeked is None:
            ch = sys.stdin.read(1)
            self._peeked = ch if ch != "" else None
        return self._peeked


class StdOutputStream(OutputStream):
    def write_str(self, content: str) -> None:
        sys.stdout.write(content)
        sys.stdout.flush()

    def flush(self) -> None:
        sys.stdout.flush()
