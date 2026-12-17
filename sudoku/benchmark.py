"""Gera data/benchmark.csv: 30 tabuleiros (10 por dificuldade).

Inclui os 6 tabuleiros de data/sample_boards.csv com o rótulo original e
completa cada dificuldade com tabuleiros gerados (semente fixa):

  easy   : solução única, 6 pistas;
  medium : solução única, 4 pistas (o mínimo para unicidade no 4x4);
  hard   : sem solução: um tabuleiro de solução única com 4 pistas em que
           uma pista foi trocada por outro valor sem repetir número visível
           em linha, coluna ou bloco. O conflito só aparece raciocinando, e
           basta relaxar 1 pista (é o caso que exige o MaxSAT).

Uso: python -m sudoku.benchmark
"""
from __future__ import annotations
import csv
import random
from pathlib import Path
from .exact import all_grids, solutions, min_relax

ROOT = Path(__file__).resolve().parent.parent
N = 4


def _board(flat):
    return [list(flat[i * N:(i + 1) * N]) for i in range(N)]


def _direct_conflict(flat):
    """Há número repetido entre as pistas de uma linha/coluna/bloco?"""
    units = ([[r * N + c for c in range(N)] for r in range(N)] +
             [[r * N + c for r in range(N)] for c in range(N)] +
             [[(r0 + i) * N + c0 + j for i in (0, 1) for j in (0, 1)]
              for r0 in (0, 2) for c0 in (0, 2)])
    for u in units:
        vals = [flat[i] for i in u if flat[i]]
        if len(vals) != len(set(vals)):
            return True
    return False


def _unique(rng, n_clues):
    grids = all_grids()
    while True:
        g = rng.choice(grids)
        cells = rng.sample(range(16), n_clues)
        flat = [g[i] if i in cells else 0 for i in range(16)]
        if len(solutions(_board(flat))) == 1:
            return flat


def _inconsistent(rng):
    while True:
        flat = _unique(rng, 4)
        i = rng.choice([j for j in range(16) if flat[j]])
        new = rng.choice([v for v in range(1, N + 1) if v != flat[i]])
        trial = flat[:]
        trial[i] = new
        b = _board(trial)
        if not _direct_conflict(trial) and not solutions(b) and min_relax(b) == 1:
            return trial


def main(seed=2026):
    rng = random.Random(seed)
    sample = [r for r in csv.reader(open(ROOT / "data" / "sample_boards.csv"))]
    rows = {"easy": [], "medium": [], "hard": []}
    seen = set()
    for r in sample:
        rows[r[-1]].append([int(x) for x in r[:-1]])
        seen.add(tuple(int(x) for x in r[:-1]))
    gen = {"easy": lambda: _unique(rng, 6), "medium": lambda: _unique(rng, 4),
           "hard": lambda: _inconsistent(rng)}
    for d in rows:
        while len(rows[d]) < 10:
            f = gen[d]()
            if tuple(f) not in seen:
                seen.add(tuple(f))
                rows[d].append(f)
    out = ROOT / "data" / "benchmark.csv"
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh)
        for d in ("easy", "medium", "hard"):
            for f in rows[d]:
                w.writerow(f + [d])
    print(f"{out}: 30 tabuleiros")
    for d in ("easy", "medium", "hard"):
        for f in rows[d]:
            b = _board(f)
            print(d, "".join(map(str, f)), "pistas", sum(1 for x in f if x),
                  "soluções", len(solutions(b)), "relaxar", min_relax(b))


if __name__ == "__main__":
    main()
