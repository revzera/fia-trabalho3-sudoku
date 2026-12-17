"""Teste da hipótese sobre o padrão de erro do LBM (pergunta 5).

Hipótese: as 448 cláusulas contêm 64 duplicatas (pares de um bloco que estão
na mesma linha ou coluna aparecem em R2/R3 e de novo em R4). Na energia do
LBM, um conflito dentro de um bloco custa 2*lambda e um conflito entre blocos
custa lambda, então o SA empurra os conflitos que sobram para fora dos blocos.

Teste: rodar o LBM nos tabuleiros sem solução com a KB original e com a KB sem
duplicatas, e contar, no estado final, os pares em conflito dentro e fora dos
blocos. Se a hipótese vale, sem duplicatas a fração dentro dos blocos sobe.

Uso: python -m sudoku.ablation_dedup
"""
from __future__ import annotations
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from .kb import build_kb, rule_tags, N
from .lbm_solver import LogicalBoltzmannMachine
from .experiments import load_benchmark, LBM_CFG
from .exact import solutions

ROOT = Path(__file__).resolve().parent.parent
SEEDS = range(10)


def dedup(kb):
    seen, out = set(), []
    for cl in kb:
        key = tuple(sorted(cl))
        if key not in seen:
            seen.add(key)
            out.append(cl)
    return out


def conflicts(board):
    """Pares de células com o mesmo valor em linha/coluna/bloco:
    (dentro de um bloco, fora de blocos)."""
    cells = [(r, c) for r in range(N) for c in range(N)]
    inside = outside = 0
    for i, (r1, c1) in enumerate(cells):
        for (r2, c2) in cells[i + 1:]:
            if board[r1][c1] != board[r2][c2]:
                continue
            same_block = (r1 // 2, c1 // 2) == (r2 // 2, c2 // 2)
            if same_block:
                inside += 1
            elif r1 == r2 or c1 == c2:
                outside += 1
    return inside, outside


def _run(args):
    board, variant, seed = args
    kb = build_kb(board)
    if variant == "sem duplicatas":
        kb = dedup(kb)
    res = LogicalBoltzmannMachine(kb).solve(board, seed=seed, **LBM_CFG)
    return variant, conflicts(res["board"])


def main():
    bench = load_benchmark(ROOT / "data" / "benchmark.csv")
    boards = [b for b in bench.board if not solutions(b)]
    kb = build_kb(boards[0])
    n_dup = len(kb) - len(dedup(kb))
    tasks = [(b, v, s) for b in boards for v in ("original", "sem duplicatas")
             for s in SEEDS]
    with ProcessPoolExecutor(max_workers=12) as ex:
        res = list(ex.map(_run, tasks))
    lines = ["# Teste: duplicatas da KB e o padrão de erro do LBM", "",
             f"{len(boards)} tabuleiros sem solução × {len(SEEDS)} sementes. A KB "
             f"original tem {len(kb)} cláusulas, {n_dup} delas duplicadas. "
             "Conflito = par de células com o mesmo valor na mesma linha, "
             "coluna ou bloco, contado no tabuleiro final.", "",
             "| KB | conflitos dentro de blocos | conflitos fora de blocos | "
             "fração dentro |", "|---|---|---|---|"]
    for v in ("original", "sem duplicatas"):
        ins = sum(c[0] for vv, c in res if vv == v)
        out = sum(c[1] for vv, c in res if vv == v)
        lines.append(f"| {v} | {ins} | {out} | {ins / max(1, ins + out):.0%} |")
    # referência: fração de pares "dentro de bloco" entre todos os pares que se
    # enxergam (um conflito ao acaso)
    lines += ["", "Referência: dos 56 pares de células que compartilham linha, "
              "coluna ou bloco, 24 ficam no mesmo bloco (43%)."]
    out = ROOT / "results" / "ablation_dedup.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
