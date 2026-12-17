"""Gera docs/traces.md: casos completos de resolução e o experimento generativo.

Uso:
    python -m sudoku.traces
"""
from __future__ import annotations
import warnings
from collections import Counter
from pathlib import Path
from .kb import build_kb, rule_tags
from .experiments import ltn_fn, lbm_fn, LTN_CFG, LBM_CFG, _warmup
from .lbm_solver import LogicalBoltzmannMachine
from .maxsat_repair import repair, violated_clauses
from .exact import solutions, min_relax, is_valid_grid

ROOT = Path(__file__).resolve().parent.parent


def grid(board, marks=()):
    """Tabuleiro 4x4 em texto; células em `marks` ficam entre colchetes."""
    lines = []
    for r in range(4):
        if r == 2:
            lines.append("------+------")
        cells = []
        for c in range(4):
            v = board[r][c]
            s = str(v) if v else "."
            cells.append(f"[{s}]" if (r + 1, c + 1) in marks else f" {s} ")
            if c == 1:
                cells.append("|")
        lines.append("".join(cells))
    return "```\n" + "\n".join(lines) + "\n```"


def rules_of(sol, board):
    kb = build_kb(board)
    tags = rule_tags(kb)
    cnt = Counter(tags[i] for i in violated_clauses(sol, kb))
    return ", ".join(f"{k}: {v}" for k, v in sorted(cnt.items())) or "nenhuma"


def solver_trace_md(base, tr):
    if not tr:
        return "_(sem trace)_"
    if base == "ltn":
        head = "| iteração | perda | SatAgg(R1–R4) | violações (argmax) |\n|---|---|---|---|"
        body = "\n".join(f"| {it} | {loss:.4f} | {sat:.4f} | {nv} |"
                         for it, loss, sat, nv in tr)
    else:
        # mostra a cada 2500 passos, além do primeiro e do último
        tr = [t for k, t in enumerate(tr)
              if k in (0, len(tr) - 1) or t[0] % 2500 == 0]
        head = ("| passo SA | energia | cláusulas violadas |\n"
                "|---|---|---|")
        body = "\n".join(f"| {st} | {e:.0f} | {nv} |" for st, e, nv in tr)
    return head + "\n" + body


def case(title, board, base, heuristic, seed, intro):
    warnings.filterwarnings("ignore")
    solver = ltn_fn if base == "ltn" else lbm_fn
    res = repair(board, solver, heuristic=heuristic, max_iter=10, seed=seed,
                 verbose=False)
    clues = [(r + 1, c + 1) for r in range(4) for c in range(4) if board[r][c]]
    out = [f"## {title}", "", intro, "",
           f"Solver: **{base.upper()}**, heurística: **{heuristic}**, "
           f"semente {seed}. Soluções do tabuleiro original: "
           f"{len(solutions(board))}; ótimo MaxSAT: relaxar "
           f"{min_relax(board)} pista(s).", "",
           "**Tabuleiro inicial** (pistas entre colchetes):", "",
           grid(board, clues), ""]
    for h in res["history"]:
        it = h["iter"]
        out += [f"### Iteração {it} do MaxSAT", "",
                f"Tabuleiro enviado ao solver: "
                f"`{'/'.join(''.join(str(v) if v else '.' for v in row) for row in h['relaxed'])}`", "",
                f"Trace do {base.upper()}"
                + (" (último dos até 3 reinícios do SA; a solução é a de menor "
                   "energia entre eles):" if base == "lbm" else ":"), "",
                solver_trace_md(base, h["solver_trace"]), "",
                "Solução proposta (pistas ativas entre colchetes):", "",
                grid(h["board"], [(r + 1, c + 1) for r in range(4) for c in range(4)
                                  if h["relaxed"][r][c]]), "",
                f"Violações: **{h['n_viol']}** ({rules_of(h['board'], h['relaxed'])}).", ""]
        if h["reset_cells"]:
            cells = ", ".join(f"({r},{c})={h['relaxed'][r-1][c-1]}" for r, c in h["reset_cells"])
            out += [f"Heurística {heuristic} reseta: **{cells}**.", ""]
        elif h["n_viol"]:
            out += ["Nenhuma pista ativa nas cláusulas violadas: re-invoca o "
                    "solver com outra semente.", ""]
    out += ["### Resultado", "",
            f"- Resolvido: **{'sim' if res['solved'] else 'não'}** em "
            f"{res['iters']} iteração(ões) do MaxSAT, {res['solver_calls']} "
            f"chamada(s) ao solver, {res['time']:.2f} s.",
            f"- Pistas relaxadas (reparos): **{res['n_repairs']}** "
            f"{[f'({r},{c})' for r, c in res['reset_cells']]}; "
            f"ótimo = {min_relax(board)}.", "",
            "**Solução final:**", "", grid(res["board"]), ""]
    return "\n".join(out)


def generative(n=30):
    """LBM a partir do tabuleiro vazio: quantas grades válidas distintas gera?"""
    empty = [[0] * 4 for _ in range(4)]
    lbm = LogicalBoltzmannMachine(build_kb(empty))
    sols, ok = [], 0
    for s in range(n):
        r = lbm.solve(empty, seed=s, **LBM_CFG)
        if r["n_viol"] == 0 and is_valid_grid(r["board"]):
            ok += 1
            sols.append("".join(str(v) for row in r["board"] for v in row))
    distinct = len(set(sols))
    ltn = [ltn_fn(empty, seed=s) for s in range(5)]
    ltn_sols = {"".join(str(v) for row in r["board"] for v in row) for r in ltn
                if r["n_viol"] == 0}
    out = ["## Geração a partir do tabuleiro vazio (LBM generativo)", "",
           f"LBM com {n} sementes sobre o tabuleiro vazio (só R1–R4, nenhuma "
           f"pista): **{ok}/{n} amostras são grades válidas**, **{distinct} "
           f"distintas** (o 4x4 tem 288 grades válidas no total).", "",
           "Primeiras amostras:", ""]
    for s in sols[:4]:
        out += [grid([[int(s[r * 4 + c]) for c in range(4)] for r in range(4)]), ""]
    out += [f"Para comparar, o LTN com 5 sementes no tabuleiro vazio produziu "
            f"{sum(r['n_viol'] == 0 for r in ltn)}/5 grades válidas, "
            f"{len(ltn_sols)} distintas.", ""]
    return "\n".join(out)


def main():
    _warmup()   # tempos sem o custo de inicialização do PyTorch
    B = lambda s: [[int(s[r * 4 + c]) for c in range(4)] for r in range(4)]
    parts = [
        "# Traces de resolução",
        "",
        "Gerado por `python -m sudoku.traces`. Configuração: "
        f"LTN {LTN_CFG}; LBM {LBM_CFG}; MaxSAT até 10 iterações, 1 pista por iteração.",
        "",
        case("Caso 1: tabuleiro fácil resolvido direto pelo LTN",
             B("1000004003000002"), "ltn", "degree", 0,
             "Primeiro tabuleiro do exemplo do professor (solução única). O LTN "
             "converge na primeira chamada e o MaxSAT não precisa agir."),
        case("Caso 2: tabuleiro sem solução reparado com LBM + degree",
             B("0001300002000030"), "lbm", "degree", 0,
             "Terceiro tabuleiro do exemplo do professor (rótulo 'medium'). As "
             "4 pistas não têm conflito visível, mas o conjunto é insatisfatível."),
        case("Caso 3: tabuleiro sem solução reparado com LTN + degree",
             B("0002100000300040"), "ltn", "degree", 0,
             "Quinto tabuleiro do exemplo (rótulo 'hard'), também sem solução. "
             "Aqui o degree relaxa mais pistas do que o necessário."),
        case("Caso 4: o mesmo tabuleiro com LTN + greedy",
             B("0002100000300040"), "ltn", "greedy", 0,
             "Mesmo tabuleiro do caso 3. O greedy testa cada pista candidata "
             "re-invocando o solver e escolhe a que deixa menos violações."),
        generative(),
    ]
    out = ROOT / "docs" / "traces.md"
    out.write_text("\n".join(parts), encoding="utf-8")
    print(f"escrito {out}")


if __name__ == "__main__":
    main()
