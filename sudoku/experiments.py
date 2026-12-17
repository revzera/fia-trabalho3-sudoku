"""Experimentos do Trabalho 3.

Uso:
    python -m sudoku.experiments --benchmark data/benchmark.csv --out results/results.csv

Métodos: 'ltn', 'lbm', 'ltn+maxsat', 'lbm+maxsat' (heurística degree) e as
variantes com heurística explícita, como 'lbm+maxsat:greedy'. Cada
(tabuleiro, método, semente) é uma linha do CSV. LTN e LBM recebem a mesma
semente, o que permite a comparação par a par.
"""
from __future__ import annotations
import argparse, time, warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd
from .kb import build_kb, build_rules, rule_tags, N
from .ltn_solver import solve as solve_ltn
from .lbm_solver import LogicalBoltzmannMachine
from .maxsat_repair import repair, count_violations
from .exact import solutions, min_relax

ALL_METHODS = ["ltn", "lbm",
               "ltn+maxsat:degree", "ltn+maxsat:random", "ltn+maxsat:greedy",
               "lbm+maxsat:degree", "lbm+maxsat:random", "lbm+maxsat:greedy"]

# configuração usada em todos os experimentos (calibrada nos 6 exemplos)
LTN_CFG = dict(max_iter=300, lr=5e-2, lambda_prefilled=10.0, init_std=0.01)
LBM_CFG = dict(n_restarts=3, n_steps=20_000)
MAXSAT_ITERS = 10


def load_benchmark(path: Path) -> pd.DataFrame:
    """CSV com 16 inteiros + rótulo de dificuldade. Retorna DataFrame com
    colunas 'board' (lista 4x4) e 'difficulty'."""
    raw = pd.read_csv(path, header=None)
    boards = [[[int(v) for v in row[r * N:(r + 1) * N]] for r in range(N)]
              for row in raw.iloc[:, :16].values.tolist()]
    return pd.DataFrame({"board": boards, "difficulty": raw.iloc[:, 16].values})


def board_str(board) -> str:
    return "".join(str(v) for row in board for v in row)


def ltn_fn(board, seed=0):
    return solve_ltn(board, seed=seed, **LTN_CFG)


def lbm_fn(board, seed=0):
    return LogicalBoltzmannMachine(build_kb(board)).solve(board, seed=seed, **LBM_CFG)


SOLVERS = {"ltn": ltn_fn, "lbm": lbm_fn}


def raw_state(method_base, res) -> np.ndarray:
    """Estado binário de 64 variáveis antes da decodificação para tabuleiro.
    LTN: x = 1 sse grau de verdade > 0,5. LBM: o próprio estado amostrado."""
    if method_base == "ltn":
        return (res["probs"].reshape(-1) > 0.5).astype(np.int64)
    return np.asarray(res["x"], dtype=np.int64)


def rule_violations(x, board):
    """Cláusulas violadas por regra (R1..R5) no estado binário x."""
    kb = build_kb(board)
    tags = rule_tags(kb)
    lbm = LogicalBoltzmannMachine(kb)
    out = {f"raw_{t}": 0 for t in ("R1", "R2", "R3", "R4", "R5")}
    for i in lbm.violated(x):
        out[f"raw_{tags[i]}"] += 1
    return out


def board_rule_violations(sol, board):
    """Cláusulas violadas por regra no tabuleiro decodificado."""
    kb = build_kb(board)
    tags = rule_tags(kb)
    from .maxsat_repair import violated_clauses
    out = {f"dec_{t}": 0 for t in ("R1", "R2", "R3", "R4", "R5")}
    for i in violated_clauses(sol, kb):
        out[f"dec_{tags[i]}"] += 1
    return out


def run_one(board, method, timeout=120.0, seed=0) -> dict:
    """Roda um método ('ltn'|'lbm'|'ltn+maxsat'|'lbm+maxsat'[:heurística]).
    Retorna dict: method, solved, time, n_viol (+ detalhes)."""
    warnings.filterwarnings("ignore")
    import torch
    torch.set_num_threads(1)
    base, _, rest = method.partition("+")
    heuristic = rest.partition(":")[2] or "degree" if rest else None
    solver = SOLVERS[base]
    rules = build_rules()
    t0 = time.perf_counter()
    row = {"method": method, "base": base,
           "heuristic": heuristic or "", "seed": seed}
    if heuristic is None:
        res = solver(board, seed=seed)
        sol = res["board"]
        row.update(
            # LTN: épocas do Adam; LBM: passos de SA (somando reinícios)
            iters=res["iters"] if base == "ltn" else res["steps"],
            n_repairs=0, solver_calls=1, clues_kept=sum(1 for r in board for v in r if v),
            **rule_violations(raw_state(base, res), board),
        )
        if base == "ltn":
            row.update(sat=res["sat"], ltn_iters=res["iters"])
        else:
            row.update(energy=res["energy"], lbm_restarts=res["restarts"],
                       lbm_steps=res["steps"])
    else:
        res = repair(board, solver, heuristic=heuristic, max_iter=MAXSAT_ITERS,
                     seed=seed, verbose=False, timeout=timeout)
        sol = res["board"]
        row.update(iters=res["iters"], n_repairs=res["n_repairs"],
                   solver_calls=res["solver_calls"], clues_kept=res["clues_kept"],
                   reset_cells=" ".join(f"{r}{c}" for r, c in res["reset_cells"]))
    row["time"] = time.perf_counter() - t0
    # violações de R1–R4 + pistas ORIGINAIS no tabuleiro final
    row.update(board_rule_violations(sol, board))
    row["n_viol"] = count_violations(sol, build_kb(board))
    row["n_viol_rules"] = count_violations(sol, rules)          # só R1–R4
    row["valid_grid"] = row["n_viol_rules"] == 0
    # resolvido = grade válida que respeita as pistas mantidas (os solvers
    # nunca alteram pistas da entrada; o MaxSAT pode ter relaxado algumas)
    row["solved"] = row["valid_grid"]
    # respeita TODAS as pistas originais (impossível em tabuleiro sem solução)
    row["respects_original"] = row["n_viol"] == 0
    row["solution"] = board_str(sol)
    return row


def _warmup():
    """Aquece PyTorch/LTN no processo, para o tempo medido ser só o do solver."""
    warnings.filterwarnings("ignore")
    import torch
    torch.set_num_threads(1)
    ltn_fn([[1, 0, 0, 0], [0, 0, 4, 0], [0, 3, 0, 0], [0, 0, 0, 2]])


def _task(args):
    i, board, difficulty, method, seed, timeout = args
    r = run_one(board, method, timeout=timeout, seed=seed)
    r.update(board_idx=i, difficulty=difficulty, puzzle=board_str(board),
             n_solutions=len(solutions(board)), min_relax=min_relax(board))
    r["optimal_repair"] = r["solved"] and r["n_repairs"] == r["min_relax"]
    return r


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    """Agrupa por (method, difficulty) e calcula médias."""
    g = df.groupby(["method", "difficulty"])
    return pd.DataFrame({
        "solved_rate": g["solved"].mean(),
        "valid_grid_rate": g["valid_grid"].mean(),
        "time_mean": g["time"].mean(),
        "iters_mean": g["iters"].mean(),
        "n_viol_mean": g["n_viol_rules"].mean(),
        "repairs_mean": g["n_repairs"].mean(),
    }).round(3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--benchmark", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--methods", nargs="+", default=ALL_METHODS)
    ap.add_argument("--timeout", type=float, default=120.0)
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--workers", type=int, default=12)
    args = ap.parse_args()

    bench = load_benchmark(args.benchmark)
    tasks = [(i, row["board"], row["difficulty"], m, s, args.timeout)
             for i, row in bench.iterrows()
             for m in args.methods for s in args.seeds]
    rows = []
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.workers, initializer=_warmup) as ex:
        for k, r in enumerate(ex.map(_task, tasks, chunksize=1), 1):
            rows.append(r)
            if k % 25 == 0 or k == len(tasks):
                print(f"{k}/{len(tasks)} ({time.perf_counter() - t0:.0f}s)", flush=True)
    df = pd.DataFrame(rows)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out, index=False)
    print("\n=== Resumo ===")
    print(summarize(df).to_string())


if __name__ == "__main__":
    main()
