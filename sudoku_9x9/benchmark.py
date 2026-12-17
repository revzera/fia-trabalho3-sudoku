"""Gera sudoku_9x9/data/benchmark_9x9.csv (semente fixa).

Critério (5 tabuleiros por dificuldade):
- grade completa aleatória: padrão base de Sudoku com linhas, colunas, faixas,
  pilhas e dígitos embaralhados (sempre uma grade válida);
- fácil: solução única, 36 pistas. Remove pistas em ordem aleatória, mantendo
  só remoções que preservam a unicidade (MiniSat), até sobrarem 36;
- médio: solução única, 26 pistas, mesmo processo;
- difícil: sem solução e basta soltar 1 pista. Parte de um tabuleiro de
  solução única com 30 pistas e troca o valor de uma pista por outro que não
  repete número na linha, na coluna nem no bloco (nenhum conflito visível);
  aceita a troca se o MiniSat disser que não há solução. Como devolver a pista
  original restaura a solução, o ótimo MaxSAT é exatamente 1 (conferido com o
  RC2 em validate_kb).

Uso: python -m sudoku_9x9.benchmark
"""
from __future__ import annotations
import csv
import random
from pathlib import Path
from .kb import board_str
from .sat import n_solutions, min_relax

SEED = 2026
OUT = Path(__file__).parent / "data" / "benchmark_9x9.csv"


def random_grid(rng):
    base = [[(3 * (r % 3) + r // 3 + c) % 9 + 1 for c in range(9)] for r in range(9)]
    bands = rng.sample(range(3), 3)
    rows = [b * 3 + r for b in bands for r in rng.sample(range(3), 3)]
    stacks = rng.sample(range(3), 3)
    cols = [s * 3 + c for s in stacks for c in rng.sample(range(3), 3)]
    digits = rng.sample(range(1, 10), 9)
    return [[digits[base[r][c] - 1] for c in cols] for r in rows]


def carve(grid, target, rng):
    """Remove pistas mantendo solução única até sobrarem `target` (ou None)."""
    b = [row[:] for row in grid]
    cells = [(r, c) for r in range(9) for c in range(9)]
    rng.shuffle(cells)
    filled = 81
    for (r, c) in cells:
        if filled == target:
            break
        v, b[r][c] = b[r][c], 0
        if n_solutions(b, limit=2) == 1:
            filled -= 1
        else:
            b[r][c] = v
    return b if filled == target else None


def no_visible_conflict(b, r, c, v):
    if any(b[r][j] == v for j in range(9) if j != c):
        return False
    if any(b[i][c] == v for i in range(9) if i != r):
        return False
    br, bc = 3 * (r // 3), 3 * (c // 3)
    return not any(b[i][j] == v for i in range(br, br + 3) for j in range(bc, bc + 3)
                   if (i, j) != (r, c))


def make_hard(grid, rng):
    puz = carve(grid, 30, rng)
    if puz is None:
        return None
    clues = [(r, c) for r in range(9) for c in range(9) if puz[r][c]]
    rng.shuffle(clues)
    for (r, c) in clues:
        for v in rng.sample(range(1, 10), 9):
            if v == puz[r][c] or not no_visible_conflict(puz, r, c, v):
                continue
            trial = [row[:] for row in puz]
            trial[r][c] = v
            if n_solutions(trial, limit=1) == 0:
                return trial
    return None


def main():
    rng = random.Random(SEED)
    rows = []
    for dif, target in (("easy", 36), ("medium", 26), ("hard", None)):
        made = 0
        while made < 5:
            g = random_grid(rng)
            b = carve(g, target, rng) if target else make_hard(g, rng)
            if b is None:
                continue
            rows.append((board_str(b), dif))
            made += 1
            clues = sum(1 for row in b for v in row if v)
            extra = f", ótimo MaxSAT = {min_relax(b)}" if dif == "hard" else ""
            print(f"{dif} {made}: {clues} pistas, {n_solutions(b, 2)} solução(ões){extra}", flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["puzzle", "difficulty"])
        w.writerows(rows)
    print("gravado", OUT)


if __name__ == "__main__":
    main()
