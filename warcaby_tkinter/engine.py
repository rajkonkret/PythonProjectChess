"""Alpha-beta AI with iterative deepening and selective extensions."""
from __future__ import annotations
from dataclasses import dataclass
from time import perf_counter
from typing import Callable
from game import *

WIN = 100_000

@dataclass
class SearchInfo:
    depth: int = 0
    base_depth: int = 0
    score: int = 0
    best_move: Move | None = None
    nodes: int = 0
    cutoffs: int = 0
    elapsed: float = 0.0
    reason: str = "brak"
    @property
    def nps(self): return int(self.nodes / self.elapsed) if self.elapsed else 0

class Engine:
    def __init__(self): self.nodes = self.cutoffs = 0

    def evaluate(self, board) -> int:
        """Positive means advantage for black (the AI)."""
        score = 0
        for r, row in enumerate(board):
            for p in row:
                if p == BM: score += 100 + r * 3
                elif p == BK: score += 180
                elif p == WM: score -= 100 + (7-r) * 3
                elif p == WK: score -= 180
        return score

    def choose_depth(self, board, base: int, ai_side: str = BLACK) -> tuple[int, str]:
        score = self.evaluate(board) * (1 if ai_side == BLACK else -1)
        if score < -200: return min(base + 2, base + 3), "AI wyraźnie przegrywa: +2"
        if score < -70: return base + 1, "AI przegrywa: +1"
        return base, "pozycja zrównoważona"

    def _ordered(self, board, moves, side):
        def key(m):
            tactical = len(m.captures) * 1000 + (500 if m.promotes else 0)
            child = apply_move(board, m)
            return tactical + (self.evaluate(child) if side == BLACK else -self.evaluate(child))
        return sorted(moves, key=key, reverse=True)

    def _search(self, board, side, depth, alpha, beta, ply=0):
        self.nodes += 1
        moves = legal_moves(board, side)
        if not moves: return (-WIN + ply) if side == BLACK else (WIN - ply)
        if depth <= 0: return self.evaluate(board)
        maximizing = side == BLACK
        value = -WIN*2 if maximizing else WIN*2
        for move in self._ordered(board, moves, side):
            # Tactical extension: one ply on captures/promotions, capped by ply budget.
            extension = 1 if ply < 4 and (move.captures or move.promotes) and depth == 1 else 0
            child = apply_move(board, move)
            score = self._search(child, opponent(side), depth - 1 + extension, alpha, beta, ply + 1)
            if maximizing:
                value = max(value, score); alpha = max(alpha, value)
            else:
                value = min(value, score); beta = min(beta, value)
            if alpha >= beta:
                self.cutoffs += 1; break
        return value

    def best_move(self, board, base_depth: int, callback: Callable[[SearchInfo], None] | None = None,
                  ai_side: str = BLACK):
        target, reason = self.choose_depth(board, base_depth, ai_side)
        if any(m.captures for m in legal_moves(board, ai_side)):
            target += 1; reason += "; wymuszone bicie: +1"
        target = min(target, base_depth + 3)
        start = perf_counter(); best = None; score = 0
        self.nodes = self.cutoffs = 0
        for depth in range(1, target + 1):
            local_best = None
            local_score = -WIN*2 if ai_side == BLACK else WIN*2
            for move in self._ordered(board, legal_moves(board, ai_side), ai_side):
                value = self._search(apply_move(board, move), opponent(ai_side), depth - 1, -WIN*2, WIN*2)
                if (ai_side == BLACK and value > local_score) or (ai_side == WHITE and value < local_score):
                    local_score, local_best = value, move
            best, score = local_best, local_score
            shown_score = score * (1 if ai_side == BLACK else -1)
            info = SearchInfo(depth, base_depth, shown_score, best, self.nodes, self.cutoffs,
                              perf_counter()-start, reason)
            if callback: callback(info)
        shown_score = score * (1 if ai_side == BLACK else -1)
        return best, SearchInfo(target, base_depth, shown_score, best, self.nodes, self.cutoffs,
                                perf_counter()-start, reason)
