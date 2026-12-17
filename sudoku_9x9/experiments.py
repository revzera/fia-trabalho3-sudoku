"""Experimento 9x9: 15 tabuleiros × métodos × 3 sementes.

Uso (da raiz do repositório):
    python -m sudoku_9x9.experiments                       # métodos padrão
    python -m sudoku_9x9.experiments --methods ltn lbm     # subconjunto

Grava sudoku_9x9/results/results_9x9.csv (uma linha por tabuleiro, método e
semente) e sudoku_9x9/results/tabelas_9x9.md. LTN e LBM recebem a mesma
semente. Métricas iguais às do 4x4: taxa de solução, tempo, iterações,
violações residuais (R1–R4 no tabuleiro final) e reparos.
"""
from __future__ import annotations
import argparse
import csv
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import pandas as pd
from .kb import build_kb, parse_board, board_str, rules_cached
from .maxsat import count_violations, repair
from .sat import n_solutions, min_relax

HERE = Path(__file__).parent
BENCH = HERE / "data" / "benchmark_9x9.csv"
OUT = HERE / "results" / "results_9x9.csv"

# reajustes em relação ao 4x4 (ver README): mais épocas e taxa maior no LTN;
# mais passos e faixa de temperatura mais alta na LBM
LTN_CFG = dict(max_iter=1000, lr=0.1, lambda_prefilled=10.0, init_std=0.01)
LBM_CFG = dict(n_restarts=3, n_steps=2_000_000, tau_init=20.0, tau_final=2.5)
MAXSAT_ITERS = 10
GREEDY_MAX_CANDIDATES = 5
DEFAULT_METHODS = ["ltn", "lbm", "ltn+maxsat:degree", "lbm+maxsat:degree",
                   "ltn+maxsat:random", "lbm+maxsat:random"]


def ltn_fn(board, seed=0):
    from .ltn import solve
    return solve(board, seed=seed, **LTN_CFG)


def lbm_fn(board, seed=0):
    from .lbm import LBM9
    return LBM9(build_kb(board)).solve(board, seed=seed, **LBM_CFG)


SOLVERS = {"ltn": ltn_fn, "lbm": lbm_fn}


def run_one(board, method, seed):
    base, _, rest = method.partition("+")
    heuristic = rest.partition(":")[2] if rest else None
    t0 = time.perf_counter()
    row = {"method": method, "base": base, "heuristic": heuristic or "", "seed": seed}
    if heuristic is None:
        res = SOLVERS[base](board, seed=seed)
        sol = res["board"]
        row.update(iters=res["iters"] if base == "ltn" else res["steps"], n_repairs=0,
                   solver_calls=1)
    else:
        res = repair(board, SOLVERS[base], heuristic=heuristic, max_iter=MAXSAT_ITERS,
                     seed=seed, greedy_max_candidates=GREEDY_MAX_CANDIDATES)
        sol = res["board"]
        row.update(iters=res["iters"], n_repairs=res["n_repairs"],
                   solver_calls=res["solver_calls"],
                   reset_cells=" ".join(f"{r}{c}" for r, c in res["reset_cells"]))
    row["time"] = time.perf_counter() - t0
    row["n_viol_rules"] = count_violations(sol, rules_cached())
    row["solved"] = row["n_viol_rules"] == 0
    row["respects_original"] = count_violations(sol, build_kb(board)) == 0
    row["solution"] = board_str(sol)
    return row


def _warmup():
    """Aquece PyTorch/LTN em cada processo, para o tempo medido ser só o do solver."""
    warnings.filterwarnings("ignore")
    import torch
    torch.set_num_threads(1)
    from .ltn import solve
    rules_cached()
    solve([[0] * 9 for _ in range(9)], max_iter=3)


def _task(a):
    i, puzzle, dif, method, seed, nsol, mrel = a
    warnings.filterwarnings("ignore")
    import torch
    torch.set_num_threads(1)
    r = run_one(parse_board(puzzle), method, seed)
    r.update(board_idx=i, difficulty=dif, puzzle=puzzle, n_solutions=nsol, min_relax=mrel)
    r["optimal_repair"] = bool(r["solved"] and r["n_repairs"] == mrel)
    return r


DIF = {"easy": "fácil", "medium": "médio", "hard": "difícil"}
ORDER = ["ltn", "lbm", "ltn+maxsat:degree", "lbm+maxsat:degree",
         "ltn+maxsat:random", "lbm+maxsat:random", "ltn+maxsat:greedy", "lbm+maxsat:greedy"]


def tables(df: pd.DataFrame, wall: float) -> str:
    out = ["# Resultados do 9x9", "",
           f"Gerado por `python -m sudoku_9x9.experiments`. {len(df)} execuções "
           f"({df.board_idx.nunique()} tabuleiros × {df.method.nunique()} métodos × "
           f"{df.seed.nunique()} sementes). Tempo de parede da última rodada: {wall / 60:.1f} min.", "",
           "`Taxa`: grade válida que respeita as pistas mantidas. `Pistas orig.`: também "
           "respeita todas as pistas originais. `Iterações`: épocas (LTN), passos de SA "
           "somando os reinícios (LBM), iterações do laço (MaxSAT). `Viol. resid.`: "
           "cláusulas de R1–R4 violadas no tabuleiro final.", ""]
    methods = [m for m in ORDER if m in set(df.method)]
    for dif in ("easy", "medium", "hard"):
        d = df[df.difficulty == dif]
        out += [f"## {DIF[dif].capitalize()} ({d.board_idx.nunique()} tabuleiros × 3 sementes)", "",
                "| Método | Taxa | Pistas orig. | Tempo médio (s) | Iterações | Viol. resid. | Reparos | Chamadas ao solver |",
                "|---|---|---|---|---|---|---|---|"]
        for m in methods:
            x = d[d.method == m]
            out.append(f"| {m} | {x.solved.mean():.0%} | {x.respects_original.mean():.0%} | "
                       f"{x.time.mean():.1f} | {x.iters.mean():,.0f} | {x.n_viol_rules.mean():.2f} | "
                       f"{x.n_repairs.mean():.2f} | {x.solver_calls.mean():.1f} |")
        out.append("")
    h = df[(df.difficulty == "hard") & df.heuristic.fillna("").ne("")]
    if len(h):
        out += ["## Heurísticas nos tabuleiros sem solução (ótimo = soltar 1 pista)", "",
                "| Método | Resolvidos | Reparo ótimo | Reparos médios | Chamadas ao solver |",
                "|---|---|---|---|---|"]
        for m in methods:
            x = h[h.method == m]
            if len(x):
                out.append(f"| {m} | {x.solved.mean():.0%} | {x.optimal_repair.mean():.0%} | "
                           f"{x.n_repairs.mean():.2f} | {x.solver_calls.mean():.1f} |")
        out.append("")
    p = df[df.method.isin(["ltn", "lbm"])].pivot_table(index=["board_idx", "seed"], columns="method",
                                                       values="solved")
    if {"ltn", "lbm"} <= set(p.columns):
        out += ["## LTN × LBM (mesma semente)", "",
                "|  | LBM resolve | LBM falha |", "|---|---|---|",
                f"| LTN resolve | {int(((p.ltn == 1) & (p.lbm == 1)).sum())} | {int(((p.ltn == 1) & (p.lbm == 0)).sum())} |",
                f"| LTN falha | {int(((p.ltn == 0) & (p.lbm == 1)).sum())} | {int(((p.ltn == 0) & (p.lbm == 0)).sum())} |", ""]
    return "\n".join(out)


def main():
    # stdout redirecionado no Windows sai em cp1252; força UTF-8 nos logs
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--methods", nargs="+", default=DEFAULT_METHODS)
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    rows = list(csv.reader(open(BENCH)))[1:]
    info = []
    for puz, dif in rows:
        b = parse_board(puz)
        info.append((puz, dif, n_solutions(b, 2), min_relax(b)))
    tasks = [(i, puz, dif, m, s, ns, mr) for i, (puz, dif, ns, mr) in enumerate(info)
             for m in a.methods for s in a.seeds]
    # tarefas mais longas primeiro (MaxSAT e tabuleiros difíceis), para balancear
    tasks.sort(key=lambda t: ("+" not in t[3], t[2] != "hard"))
    t0 = time.perf_counter()
    out = []
    with ProcessPoolExecutor(max_workers=a.workers, initializer=_warmup) as ex:
        for k, r in enumerate(ex.map(_task, tasks, chunksize=1), 1):
            out.append(r)
            if k % 10 == 0 or k == len(tasks):
                print(f"{k}/{len(tasks)} ({time.perf_counter() - t0:.0f}s)", flush=True)
    wall = time.perf_counter() - t0
    df = pd.DataFrame(out)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    if a.out.exists() and a.out == OUT:
        old = pd.read_csv(a.out, dtype={"solution": str, "puzzle": str})
        df = pd.concat([old[~old.method.isin(a.methods)], df], ignore_index=True)
    df.to_csv(a.out, index=False)
    md = tables(df, wall)
    (a.out.parent / "tabelas_9x9.md").write_text(md, encoding="utf-8")
    print(md)
    print(f"\ntempo total de parede desta rodada: {wall / 60:.1f} min")


if __name__ == "__main__":
    main()
