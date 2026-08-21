"""8x8 draughts rules with flying (Polish-style) kings."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

EMPTY = "."
WHITE, BLACK = "white", "black"
WM, WK, BM, BK = "w", "W", "b", "B"


@dataclass(frozen=True)
class Move:
    path: tuple[tuple[int, int], ...]
    captures: tuple[tuple[int, int], ...] = ()
    promotes: bool = False

    def notation(self) -> str:
        sep = "x" if self.captures else "-"
        return sep.join(f"{chr(97+c)}{8-r}" for r, c in self.path)


def initial_board() -> tuple[tuple[str, ...], ...]:
    b = [[EMPTY] * 8 for _ in range(8)]
    for r in range(3):
        for c in range(8):
            if (r + c) % 2: b[r][c] = BM
    for r in range(5, 8):
        for c in range(8):
            if (r + c) % 2: b[r][c] = WM
    return tuple(map(tuple, b))


def opponent(side: str) -> str:
    return BLACK if side == WHITE else WHITE


def owns(piece: str, side: str) -> bool:
    return piece in ((WM, WK) if side == WHITE else (BM, BK))


def directions(piece: str) -> tuple[tuple[int, int], ...]:
    if piece == WM: return ((-1, -1), (-1, 1))
    if piece == BM: return ((1, -1), (1, 1))
    return ((-1, -1), (-1, 1), (1, -1), (1, 1))


def _captures(board, r, c, piece, path, taken) -> list[Move]:
    if piece in (WK, BK):
        return _king_captures(board, r, c, piece, path, taken)
    results, extended = [], False
    side = WHITE if piece in (WM, WK) else BLACK
    for dr, dc in directions(piece):
        mr, mc, nr, nc = r + dr, c + dc, r + 2*dr, c + 2*dc
        if not (0 <= nr < 8 and 0 <= nc < 8 and 0 <= mr < 8 and 0 <= mc < 8): continue
        if board[nr][nc] != EMPTY or not owns(board[mr][mc], opponent(side)): continue
        extended = True
        b = [list(row) for row in board]
        b[r][c] = b[mr][mc] = EMPTY
        b[nr][nc] = piece
        new_path, new_taken = path + ((nr, nc),), taken + ((mr, mc),)
        promotes = (piece == WM and nr == 0) or (piece == BM and nr == 7)
        if promotes:  # In English draughts crowning ends the turn.
            results.append(Move(new_path, new_taken, True))
        else:
            tails = _captures(tuple(map(tuple, b)), nr, nc, piece, new_path, new_taken)
            results.extend(tails or [Move(new_path, new_taken, False)])
    return results if extended else []


def _king_captures(board, r, c, piece, path, taken) -> list[Move]:
    """Generate every complete capture sequence for a flying king.

    A king may approach an enemy from any distance and land on any empty
    square behind it. Captured pieces stay blocking until the sequence ends,
    as in Polish draughts, and therefore cannot be crossed or captured twice.
    """
    side = WHITE if piece == WK else BLACK
    results: list[Move] = []
    extended = False
    for dr, dc in directions(piece):
        nr, nc = r + dr, c + dc
        # Pass over empty squares before the piece to be captured.
        while 0 <= nr < 8 and 0 <= nc < 8 and board[nr][nc] == EMPTY:
            nr, nc = nr + dr, nc + dc
        if not (0 <= nr < 8 and 0 <= nc < 8):
            continue
        if (nr, nc) in taken or not owns(board[nr][nc], opponent(side)):
            continue
        captured = (nr, nc)
        lr, lc = nr + dr, nc + dc
        # Every empty square behind the enemy is a possible landing square.
        while 0 <= lr < 8 and 0 <= lc < 8 and board[lr][lc] == EMPTY:
            extended = True
            b = [list(row) for row in board]
            b[r][c] = EMPTY
            b[lr][lc] = piece
            new_path = path + ((lr, lc),)
            new_taken = taken + (captured,)
            tails = _king_captures(tuple(map(tuple, b)), lr, lc, piece,
                                   new_path, new_taken)
            results.extend(tails or [Move(new_path, new_taken, False)])
            lr, lc = lr + dr, lc + dc
    return results if extended else []


def legal_moves(board, side: str) -> list[Move]:
    captures = []
    for r in range(8):
        for c in range(8):
            if owns(board[r][c], side):
                captures.extend(_captures(board, r, c, board[r][c], ((r, c),), ()))
    if captures: return captures
    moves = []
    for r in range(8):
        for c in range(8):
            p = board[r][c]
            if not owns(p, side): continue
            for dr, dc in directions(p):
                nr, nc = r + dr, c + dc
                while 0 <= nr < 8 and 0 <= nc < 8 and board[nr][nc] == EMPTY:
                    promo = (p == WM and nr == 0) or (p == BM and nr == 7)
                    moves.append(Move(((r, c), (nr, nc)), (), promo))
                    if p not in (WK, BK):
                        break
                    nr, nc = nr + dr, nc + dc
    return moves


def apply_move(board, move: Move):
    b = [list(row) for row in board]
    sr, sc = move.path[0]
    piece, b[sr][sc] = b[sr][sc], EMPTY
    for r, c in move.captures: b[r][c] = EMPTY
    er, ec = move.path[-1]
    if piece == WM and er == 0: piece = WK
    elif piece == BM and er == 7: piece = BK
    b[er][ec] = piece
    return tuple(map(tuple, b))


def winner(board, side_to_move: str) -> str | None:
    return opponent(side_to_move) if not legal_moves(board, side_to_move) else None
