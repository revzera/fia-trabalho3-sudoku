"""Validação independente da KB com um SAT solver (MiniSat via python-sat).

Para cada tabuleiro do benchmark: exporta a KB em DIMACS (write_cnf), roda o
MiniSat e compara com a enumeração exata das 288 grades. Também confere que
a solução devolvida pelo MiniSat é uma grade válida que respeita as pistas.

Uso: python -m sudoku.validate_kb [data/benchmark.csv]
"""
from __future__ import annotations
import sys
import tempfile
from pathlib import Path
from pysat.solvers import Minisat22
from .kb import build_kb, write_cnf, var_index, N
from .exact import solutions, is_valid_grid
from .experiments import load_benchmark


def check(board) -> tuple:
    kb = build_kb(board)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "sudoku.cnf"
        write_cnf(kb, str(path))
        lines = [l for l in path.read_text().splitlines()
                 if l and not l.startswith(("p", "c"))]
    cnf = [[int(x) for x in l.split()[:-1]] for l in lines]
    with Minisat22(bootstrap_with=cnf) as s:
        sat = s.solve()
        model = set(v for v in (s.get_model() or []) if v > 0)
    grid_ok = None
    if sat:
        g = [[next(k for k in range(1, N + 1) if var_index(r, c, k) in model)
              for c in range(1, N + 1)] for r in range(1, N + 1)]
        grid_ok = is_valid_grid(g) and all(
            board[r][c] in (0, g[r][c]) for r in range(N) for c in range(N))
    return len(kb), sat, len(solutions(board)), grid_ok


def main():
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "data/benchmark.csv")
    bench = load_benchmark(path)
    bad = 0
    for i, row in bench.iterrows():
        n, sat, n_sol, ok = check(row["board"])
        agree = sat == (n_sol > 0) and (ok is None or ok)
        bad += not agree
        print(f"{i:2d} {row['difficulty']:6s} cláusulas={n} MiniSat="
              f"{'SAT  ' if sat else 'UNSAT'} soluções(exato)={n_sol} "
              f"{'ok' if agree else 'DIVERGE'}")
    print("KB validada: MiniSat concorda com a enumeração em todos" if not bad
          else f"{bad} divergências")


if __name__ == "__main__":
    main()
