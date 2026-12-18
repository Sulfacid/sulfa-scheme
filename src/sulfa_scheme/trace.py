_frames: list[object] = []


def push(expr) -> None:
    _frames.append(expr)

def pop() -> None:
    _frames.pop()

def snapshot() -> tuple:
    return tuple(_frames)

def clear() -> None:
    _frames.clear()
