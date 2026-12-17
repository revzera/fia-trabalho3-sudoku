"""Tabelas da análise a partir de results/results.csv.

Uso:
    python -m sudoku.analysis --results results/results.csv --out results/tabelas.md
"""
from __future__ import annotations
import argparse
from pathlib import Path
import pandas as pd

DIFFS = ["easy", "medium", "hard"]
DIFF_PT = {"easy": "fácil", "medium": "médio", "hard": "difícil"}
METHOD_ORDER = ["ltn", "lbm",
                "ltn+maxsat:degree", "ltn+maxsat:random", "ltn+maxsat:greedy",
                "lbm+maxsat:degree", "lbm+maxsat:random", "lbm+maxsat:greedy"]
RULES = ["R1", "R2", "R3", "R4"]


def md(df: pd.DataFrame, floatfmt=".2f") -> str:
    """DataFrame -> tabela Markdown (sem depender do pacote tabulate)."""
    cols = list(df.columns)
    lines = ["| " + " | ".join(map(str, cols)) + " |",
             "|" + "|".join("---" for _ in cols) + "|"]
    for _, row in df.iterrows():
        cells = []
        for v in row:
            if isinstance(v, float):
                cells.append(format(v, floatfmt))
            else:
                cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def diff_cells(a: str, b: str) -> int:
    return sum(1 for x, y in zip(a, b) if x != y)


def per_difficulty(df):
    out = []
    for d in DIFFS:
        sub = df[df.difficulty == d]
        s0 = sub[sub.seed == 0]
        rows = []
        for m in METHOD_ORDER:
            a, a0 = sub[sub.method == m], s0[s0.method == m]
            if a.empty:
                continue
            rows.append({
                "Método": m,
                "Resolvidos (sem. 0)": f"{int(a0.solved.sum())}/{len(a0)}",
                "Taxa (3 sementes)": f"{100 * a.solved.mean():.0f}%",
                "Respeita todas as pistas": f"{100 * a.respects_original.mean():.0f}%",
                "Tempo médio (s)": a.time.mean(),
                "Iterações": a.iters.mean(),
                "Violações residuais (R1–R4)": a.n_viol_rules.mean(),
                "Reparos": a.n_repairs.mean(),
            })
        out.append(f"### {DIFF_PT[d].capitalize()} (10 tabuleiros × 3 sementes)\n\n"
                   + md(pd.DataFrame(rows)))
    return "\n\n".join(out)


def heuristics(df):
    sub = df[df.method.str.contains("maxsat")]
    need = sub[sub.min_relax > 0]       # tabuleiros sem solução
    rows = []
    for m in METHOD_ORDER[2:]:
        a, n = sub[sub.method == m], need[need.method == m]
        rows.append({
            "Solver + heurística": m,
            "Reparos médios (sem solução)": n.n_repairs.mean(),
            "Reparo ótimo (= 1 pista)": f"{100 * n.optimal_repair.mean():.0f}%",
            "Resolvidos (sem solução)": f"{100 * n.solved.mean():.0f}%",
            "Chamadas ao solver (sem solução)": n.solver_calls.mean(),
            "Tempo médio sem solução (s)": n.time.mean(),
            "Tempo médio geral (s)": a.time.mean(),
            "Reparos médios (geral)": a.n_repairs.mean(),
        })
    return md(pd.DataFrame(rows))


def pairwise(df):
    """Q1: LTN x LBM com a mesma semente (0), tabuleiro a tabuleiro."""
    s0 = df[df.seed == 0]
    ltn = s0[s0.method == "ltn"].set_index("board_idx")
    lbm = s0[s0.method == "lbm"].set_index("board_idx")
    rows = []
    for i in ltn.index:
        a, b = ltn.loc[i], lbm.loc[i]
        rows.append({
            "Tab.": i, "Dif.": DIFF_PT[a.difficulty], "Pistas": a.puzzle,
            "Nº soluções": a.n_solutions,
            "LTN": a.solution, "LTN válido": "sim" if a.solved else "não",
            "LBM": b.solution, "LBM válido": "sim" if b.solved else "não",
            "Células diferentes": diff_cells(a.solution, b.solution),
        })
    t = pd.DataFrame(rows)
    same = (t["Células diferentes"] == 0).sum()
    both = t[(t["LTN válido"] == "sim") & (t["LBM válido"] == "sim")]
    resumo = (f"Mesma solução final em {same}/{len(t)} tabuleiros. "
              f"Entre os {len(both)} em que os dois resolveram, "
              f"{(both['Células diferentes'] == 0).sum()} são idênticos.")
    return md(t), resumo, t


def timing(df):
    """Q2: tempo por dificuldade (todas as sementes)."""
    rows = []
    for d in DIFFS + ["todos"]:
        sub = df if d == "todos" else df[df.difficulty == d]
        l = sub[sub.method == "ltn"].set_index(["board_idx", "seed"]).time
        b = sub[sub.method == "lbm"].set_index(["board_idx", "seed"]).time
        lo = sub[(sub.method == "ltn") & sub.solved].time
        bo = sub[(sub.method == "lbm") & sub.solved].time
        rows.append({
            "Dificuldade": DIFF_PT.get(d, d),
            "LTN tempo médio (s)": l.mean(), "LBM tempo médio (s)": b.mean(),
            "LTN quando resolve (s)": lo.mean() if len(lo) else float("nan"),
            "LBM quando resolve (s)": bo.mean() if len(bo) else float("nan"),
            "LBM mais rápido (pares)": f"{int((b < l.reindex(b.index)).sum())}/{len(b)}",
            "Razão LTN/LBM": l.mean() / b.mean(),
        })
    return md(pd.DataFrame(rows))


def stability(df):
    """Q3: 3 sementes por tabuleiro."""
    rows = []
    for m in ["ltn", "lbm"]:
        for d in DIFFS + ["todos"]:
            sub = df[(df.method == m) & ((df.difficulty == d) | (d == "todos"))]
            g = sub.groupby("board_idx")
            distinct = g.solution.nunique()
            solv = sub[sub.n_solutions >= 1].groupby("board_idx")
            rows.append({
                "Método": m, "Dificuldade": DIFF_PT.get(d, d),
                "Tabuleiros c/ solução variando": f"{int((distinct > 1).sum())}/{len(distinct)}",
                "Soluções distintas (média)": distinct.mean(),
                "Var. tempo (s², média)": g.time.var().mean(),
                "Var. violações (média)": g.n_viol_rules.var().mean(),
                "Desvio-padrão tempo (s)": sub.time.std(),
                "Resolução varia entre sementes": f"{int((solv.solved.nunique() > 1).sum())}/{solv.ngroups}",
            })
    return md(pd.DataFrame(rows))


def concordance(df):
    """Q4: matriz de concordância LTN x LBM (mesma semente)."""
    out = []
    for label, sub in (("semente 0", df[df.seed == 0]), ("3 sementes", df)):
        l = sub[sub.method == "ltn"].set_index(["board_idx", "seed"]).solved
        b = sub[sub.method == "lbm"].set_index(["board_idx", "seed"]).solved
        b = b.reindex(l.index)
        m = pd.DataFrame({
            "": ["LTN resolve", "LTN falha"],
            "LBM resolve": [int((l & b).sum()), int((~l & b).sum())],
            "LBM falha": [int((l & ~b).sum()), int((~l & ~b).sum())],
        })
        out.append(f"**{label}** ({len(l)} pares)\n\n" + md(m))
    return "\n\n".join(out)


def error_pattern(df):
    """Q5: regras violadas quando o método falha."""
    rows = []
    for m in ["ltn", "lbm"]:
        for kind, sub in (("todas as falhas", df[(df.method == m) & ~df.solved]),
                          ("falhas em tab. com solução",
                           df[(df.method == m) & ~df.solved & (df.n_solutions > 0)])):
            if sub.empty:
                rows.append({"Método": m, "Quais falhas": kind, "Nº": 0})
                continue
            r = {"Método": m, "Quais falhas": kind, "Nº": len(sub)}
            for R in RULES:
                r[f"estado {R}"] = sub[f"raw_{R}"].mean()
            for R in RULES:
                r[f"tabuleiro {R}"] = sub[f"dec_{R}"].mean()
            rows.append(r)
    t = pd.DataFrame(rows).fillna(0)
    return md(t)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", type=Path, default=Path("results/results.csv"))
    ap.add_argument("--out", type=Path, default=Path("results/tabelas.md"))
    args = ap.parse_args()
    df = pd.read_csv(args.results, dtype={"solution": str, "puzzle": str})
    df["solution"] = df.solution.str.zfill(16)
    df["puzzle"] = df.puzzle.str.zfill(16)
    for c in ("solved", "respects_original", "valid_grid", "optimal_repair"):
        df[c] = df[c].astype(bool)
    pw_md, pw_resumo, _ = pairwise(df)
    parts = [
        "# Tabelas geradas por `python -m sudoku.analysis`\n",
        f"Fonte: `{args.results.as_posix()}` ({len(df)} execuções: "
        f"{df.board_idx.nunique()} tabuleiros × {df.method.nunique()} métodos × "
        f"{df.seed.nunique()} sementes).\n",
        "## 1. Resultados por dificuldade\n",
        "`Resolvidos`/`Taxa`: grade válida que respeita as pistas mantidas "
        "(o MaxSAT pode ter relaxado algumas). `Respeita todas as pistas`: "
        "também bate com todas as pistas originais. `Iterações`: LTN = épocas "
        "do Adam; LBM = passos de SA somando os reinícios; +MaxSAT = "
        "iterações do laço de reparo.\n",
        per_difficulty(df),
        "\n## 2. Heurísticas do MaxSAT\n", heuristics(df),
        "\n## 3. LTN × LBM par a par\n",
        "### Q1. Solução idêntica? (semente 0)\n", pw_resumo + "\n", pw_md,
        "\n### Q2. Qual convergiu primeiro?\n", timing(df),
        "\n### Q3. Estabilidade (sementes 0, 1, 2)\n", stability(df),
        "\n### Q4. Matriz de concordância\n", concordance(df),
        "\n### Q5. Padrão de erro (média de cláusulas violadas por falha)\n",
        "`estado` = estado binário antes da decodificação (LTN: grau > 0,5; "
        "LBM: bits amostrados). `tabuleiro` = após escolher um valor por célula.\n",
        error_pattern(df),
    ]
    args.out.write_text("\n".join(parts) + "\n", encoding="utf-8")
    print(f"escrito {args.out}")


if __name__ == "__main__":
    main()
