"""Referência exata para o 9x9 com o MiniSat (PySAT).

No 4x4 a referência era a enumeração das 288 grades válidas. No 9x9 há cerca
de 6,7 × 10^21 grades, então "quantas soluções", "é válida" e "qual o reparo
ótimo" passam a ser respondidas por SAT/MaxSAT exatos:

- n_solutions(board, limit): conta soluções até `limit` com o MiniSat,
  bloqueando cada modelo encontrado;
- min_relax(board): menor número de pistas a soltar para o tabuleiro ter
  solução, com o RC2 (MaxSAT exato): R1–R4 hard, cada pista soft com peso 1.

Os solvers (LTN e LBM) não usam este módulo; ele serve só de referência.
"""
from __future__ import annotations
from pysat.examples.rc2 import RC2
from pysat.formula import WCNF
from pysat.solvers import Minisat22
from .kb import N, build_rules, clause_prefilled, rules_cached, to_dimacs, var_index

_HARD = None


def _hard():
    global _HARD
    if _HARD is None:
        _HARD = to_dimacs(rules_cached())
    return _HARD


def _decode(model):
    pos = {v for v in model if v > 0}
    return [[next(k for k in range(1, N + 1) if var_index(r, c, k) in pos)
             for c in range(1, N + 1)] for r in range(1, N + 1)]


def n_solutions(board, limit: int = 2) -> int:
    """Nº de soluções, contando até `limit` (2 basta para testar unicidade)."""
    with Minisat22(bootstrap_with=_hard() + to_dimacs(clause_prefilled(board))) as s:
        n = 0
        while n < limit and s.solve():
            n += 1
            free = [var_index(r, c, k) for r in range(1, N + 1) for c in range(1, N + 1)
                    for k in range(1, N + 1) if board[r - 1][c - 1] == 0]
            model = set(s.get_model())
            s.add_clause([-v for v in free if v in model])   # bloqueia esta solução
        return n


def solve(board):
    """Uma solução (lista 9x9) ou None."""
    with Minisat22(bootstrap_with=_hard() + to_dimacs(clause_prefilled(board))) as s:
        return _decode(s.get_model()) if s.solve() else None


def min_relax(board) -> int:
    """Menor número de pistas a soltar para haver solução (MaxSAT exato)."""
    w = WCNF()
    for cl in _hard():
        w.append(cl)
    for cl in to_dimacs(clause_prefilled(board)):
        w.append(cl, weight=1)
    with RC2(w) as rc2:
        rc2.compute()
        return rc2.cost


def is_valid_grid(board) -> bool:
    full = all(v != 0 for row in board for v in row)
    rows = all(len(set(row)) == N for row in board)
    cols = all(len({board[r][c] for r in range(N)}) == N for c in range(N))
    blocks = all(len({board[br + i][bc + j] for i in range(3) for j in range(3)}) == N
                 for br in (0, 3, 6) for bc in (0, 3, 6))
    return full and rows and cols and blocks
