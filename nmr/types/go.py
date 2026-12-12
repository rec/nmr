"""Go play sequences with frozen board sizes, move order, and superko rules."""

import re
from functools import lru_cache

from ..type_name import TypeNamer


class Go(TypeNamer):
    label = "go"
    description = "Go moves from an empty board: [19x19:|9x9:|13x13:] D4 Q16 pass"

    @staticmethod
    def str_to_index(value: str) -> int:
        size = 19
        if ":" in value:
            header, value = value.split(":", 1)
            if header.strip() not in [f"{i}x{i}" for i in SIZES]:
                raise ValueError("Go board size must be 19x19, 9x9, or 13x13")
            size = int(header.strip().split("x")[0])
        tokens = value.split()
        if len(tokens) > MAX_PLIES:
            raise ValueError("Go game exceeds the 4096-ply work limit")
        board = GoBoard(size)
        choices = []
        for token in tokens:
            move = board.parse_move(token)
            moves = board.legal_points()
            if move not in moves:
                raise ValueError(f"Illegal Go move: {token}")
            choices.append((len(moves), moves.index(move)))
            board.play(move)
        index = 0
        for count, choice in reversed(choices):
            index = 1 + choice + count * index
        return SIZES.index(size) + len(SIZES) * index

    @staticmethod
    def index_to_str(index: int, browse: bool = False) -> str:
        if index < 0:
            raise ValueError("Go index must be nonnegative")
        index, size_tag = divmod(index, len(SIZES))
        board = GoBoard(SIZES[size_tag])
        tokens = []
        while index:
            if board.passes == 2:
                if browse:
                    break
                raise ValueError("Noncanonical index beyond a terminal Go game")
            if len(tokens) >= MAX_PLIES:
                raise ValueError("Go decode exceeds the 4096-ply work limit")
            moves = board.legal_points()
            index, choice = divmod(index - 1, len(moves))
            move = moves[choice]
            tokens.append(board.format_move(move))
            board.play(move)
        return f"{board.size}x{board.size}:" + " ".join(tokens)


class GoBoard:
    """Alternating play, no suicide, situational superko, two passes end play.

    Legal moves are ordered A1, B1, ..., A2, ... with pass last. Board states
    include the next player for repetition checks. Passing is always legal
    before termination, even when it repeats a state.
    """

    def __init__(self, size: int) -> None:
        self.size = size
        self.stones = bytes(size * size)
        self.turn = 1
        self.passes = 0
        self.history = {(self.stones, self.turn)}
        self.ever_played: set[int] = set()
        self.neighbors = neighbors(size)

    def parse_move(self, token: str) -> int:
        if token.casefold() == "pass":
            return self.size * self.size
        if not re.fullmatch(r"[A-HJ-T][1-9][0-9]?", token.upper()):
            raise ValueError(f"Invalid Go coordinate: {token}")
        column = COLUMNS.index(token[0].upper())
        row = int(token[1:]) - 1
        if column >= self.size or row >= self.size:
            raise ValueError(f"Go coordinate outside the board: {token}")
        return row * self.size + column

    def format_move(self, move: int) -> str:
        if move == self.size * self.size:
            return "pass"
        row, column = divmod(move, self.size)
        return f"{COLUMNS[column]}{row + 1}"

    def legal_points(self) -> list[int]:
        """Return ordered choices without retaining a board for each point."""
        if self.passes == 2:
            return []
        moves = []
        for point, stone in enumerate(self.stones):
            if stone:
                continue
            # A point never occupied before cannot recreate an older board.
            # A neighboring empty point guarantees a liberty even before capture.
            if point not in self.ever_played and any(
                not self.stones[i] for i in self.neighbors[point]
            ):
                moves.append(point)
            elif self.after_move(point) is not None:
                moves.append(point)
        moves.append(len(self.stones))
        return moves

    def after_move(self, point: int) -> bytes | None:
        if self.passes == 2:
            return None
        if point == len(self.stones):
            return self.stones
        if not 0 <= point < len(self.stones) or self.stones[point]:
            return None
        stones = bytearray(self.stones)
        stones[point] = self.turn
        for neighbor in self.neighbors[point]:
            if stones[neighbor] == 3 - self.turn:
                group, liberties = self._group(stones, neighbor)
                if not liberties:
                    for captured in group:
                        stones[captured] = 0
        _, liberties = self._group(stones, point)
        state = bytes(stones)
        return (
            state if liberties and (state, 3 - self.turn) not in self.history else None
        )

    def legal_moves(self) -> dict[int, bytes]:
        """Return full successor states for callers that need them."""
        return {
            i: state
            for i in range(len(self.stones) + 1)
            if (state := self.after_move(i)) is not None
        }

    def play(self, move: int, stones: bytes | None = None) -> None:
        if stones is None and (stones := self.after_move(move)) is None:
            raise ValueError(f"Illegal Go move: {move}")
        self.ever_played.add(move)
        self.passes = self.passes + 1 if move == self.size * self.size else 0
        self.stones = stones
        self.turn = 3 - self.turn
        self.history.add((stones, self.turn))

    def _group(self, stones: bytearray, point: int) -> tuple[set[int], bool]:
        group = {point}
        pending = [point]
        liberties = False
        while pending:
            for neighbor in self.neighbors[pending.pop()]:
                if not stones[neighbor]:
                    liberties = True
                elif stones[neighbor] == stones[point] and neighbor not in group:
                    group.add(neighbor)
                    pending.append(neighbor)
        return group, liberties


@lru_cache(maxsize=3)
def neighbors(size: int) -> tuple[tuple[int, ...], ...]:
    return tuple(
        tuple(
            r * size + c
            for r, c in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1))
            if 0 <= r < size and 0 <= c < size
        )
        for y in range(size)
        for x in range(size)
    )


# These tags and this ordering are permanent format allocations.
SIZES = (19, 9, 13)
COLUMNS = "ABCDEFGHJKLMNOPQRST"
MAX_PLIES = 4096
