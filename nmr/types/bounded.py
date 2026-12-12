"""Domain checks shared by finite codecs."""


def bounded(index: int, size: int, browse: bool) -> int:
    if index < 0:
        raise ValueError("Expected a nonnegative index")
    if browse:
        return index % size
    if index >= size:
        raise ValueError("Index outside the canonical domain; use browse explicitly")
    return index
