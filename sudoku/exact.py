"""Verificação exata por enumeração (o 4x4 tem só 288 soluções completas).

Usado para gerar o benchmark e como referência nas análises: nº de
soluções de um tabuleiro e o ótimo MaxSAT (mínimo de pistas a relaxar).
Não é usado pelos solvers LTN/LBM nem pelo laço de reparo.
"""
from __future__ import annotations
from functools import lru_cache
from itertools import permutations, product
from typing import List, Tuple

N = 4


@lru_cache(maxsize=1)
def all_grids() -> Tuple[Tuple[int, ...], ...]:
    """As 288 grades 4x4 válidas, cada uma como tupla de 16 valores."""
    rows = list(permutations(range(1, N + 1)))
    grids = []
    for g in product(rows, repeat=N):
        cols_ok = all(len({g[r][c] for r in range(N)}) == N for c in range(N))
        blocks_ok = all(len({g[r0 + i][c0 + j] for i in (0, 1) for j in (0, 1)}) == N
                        for r0 in (0, 2) for c0 in (0, 2))
        if cols_ok and blocks_ok:
            grids.append(sum(g, ()))
    return tuple(grids)


def flat(board) -> List[int]:
    return [v for row in board for v in row]


def solutions(board) -> List[Tuple[int, ...]]:
    b = flat(board)
    return [g for g in all_grids() if all(x in (0, y) for x, y in zip(b, g))]


def min_relax(board) -> int:
    """Ótimo MaxSAT: menor nº de pistas a remover para o tabuleiro ter solução."""
    b = flat(board)
    clues = sum(1 for x in b if x)
    best = max(sum(1 for x, y in zip(b, g) if x and x == y) for g in all_grids())
    return clues - best


def is_valid_grid(board) -> bool:
    return tuple(flat(board)) in set(all_grids())


if __name__ == "__main__":
    print(len(all_grids()), "grades 4x4 válidas")
