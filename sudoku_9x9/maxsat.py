"""Laço de reparo MaxSAT para o 9x9: o mesmo de sudoku/maxsat_repair.py.

R1–R4 hard, pistas soft. A cada iteração: resolve o tabuleiro relaxado com
LTN ou LBM, identifica as cláusulas violadas, a heurística escolhe uma pista
envolvida nelas para resetar, e o tabuleiro relaxado é resolvido de novo, até
zerar as violações ou atingir max_iter. Se nenhuma pista aparece nas cláusulas
violadas (o solver só não convergiu), o solver é chamado de novo com outra
semente, sem resetar nada.
"""
from __future__ import annotations
import copy
import random
import time
from typing import Dict, List, Tuple
from .kb import N, build_kb, rules_cached


def _lit_true(board, lit) -> bool:
    r, c, k, s = lit
    v = board[r - 1][c - 1]
    if v == 0:
        return False
    return (v == k) if s == 1 else (v != k)


def violated_clauses(board, clauses) -> List[int]:
    return [i for i, cl in enumerate(clauses) if not any(_lit_true(board, l) for l in cl)]


def count_violations(board, clauses) -> int:
    return len(violated_clauses(board, clauses))


def clue_cells(board) -> List[Tuple[int, int]]:
    return [(r, c) for r in range(1, N + 1) for c in range(1, N + 1) if board[r - 1][c - 1]]


def _degrees(clauses, viol) -> Dict[Tuple[int, int], int]:
    deg: Dict[Tuple[int, int], int] = {}
    for i in viol:
        for cell in {(r, c) for (r, c, _, _) in clauses[i]}:
            deg[cell] = deg.get(cell, 0) + 1
    return deg


def _candidates(clauses, viol, active):
    deg = _degrees(clauses, viol)
    allowed = set(active)
    return sorted(c for c in deg if c in allowed), deg


def heuristic_degree(sol, clauses, viol, active, **_):
    """Pista em mais cláusulas violadas; empate pela ordem de leitura."""
    cells, deg = _candidates(clauses, viol, active)
    cells.sort(key=lambda c: (-deg[c], c))
    return cells[:1]


def heuristic_random(sol, clauses, viol, active, rng=None, **_):
    """Pista sorteada entre as envolvidas em cláusulas violadas."""
    cells, _ = _candidates(clauses, viol, active)
    return rng.sample(cells, 1) if cells else []


def heuristic_greedy(sol, clauses, viol, active, relaxed=None, solver_fn=None,
                     cache=None, max_candidates=None, **_):
    """Reseta cada candidata, chama o solver e escolhe a que deixa menos
    violações de R1–R4 (lookahead de um passo). Com `max_candidates`, testa só
    as de maior grau (no 9x9 pode haver dezenas de candidatas)."""
    cells, deg = _candidates(clauses, viol, active)
    cells.sort(key=lambda c: (-deg[c], c))
    if max_candidates:
        cells = cells[:max_candidates]
    scores = {}
    for cell in cells:
        trial = copy.deepcopy(relaxed)
        trial[cell[0] - 1][cell[1] - 1] = 0
        res = solver_fn(trial)
        scores[cell] = count_violations(res["board"], rules_cached())
        cache[cell] = res
    cells.sort(key=lambda c: (scores[c], -deg[c], c))
    return cells[:1]


HEURISTICS = {"degree": heuristic_degree, "random": heuristic_random,
              "greedy": heuristic_greedy}


def _call(solver_fn, board, seed):
    return solver_fn(board, seed=seed)


def repair(board, solver_fn, heuristic="degree", max_iter=10, seed=0,
           verbose=False, greedy_max_candidates=None) -> Dict:
    """Mesmo contrato de sudoku.maxsat_repair.repair."""
    t0 = time.perf_counter()
    rng = random.Random(seed)
    hfn = HEURISTICS[heuristic]
    relaxed = copy.deepcopy(board)
    original = clue_cells(board)
    history, reset_all = [], []
    calls, pending, solved, sol, it = 0, None, False, None, 0
    cache: Dict[Tuple[int, int], dict] = {}
    for it in range(max_iter + 1):
        if pending is not None:
            res, pending = pending, None
        else:
            res = _call(solver_fn, relaxed, seed + it)
            calls += 1
        sol = res["board"]
        kb = build_kb(relaxed)
        viol = violated_clauses(sol, kb)
        history.append({"iter": it, "n_viol": len(viol), "reset_cells": [],
                        "solver_trace": res.get("trace")})
        if not viol:
            solved = True
            break
        if it == max_iter:
            break
        kw = dict(active=clue_cells(relaxed), rng=rng)
        if heuristic == "greedy":
            cache.clear()
            kw.update(relaxed=relaxed, cache=cache, max_candidates=greedy_max_candidates,
                      solver_fn=lambda b: _call(solver_fn, b, seed + it + 1))
        chosen = hfn(sol, kb, viol, **kw)
        if heuristic == "greedy":
            calls += len(cache)
            if chosen and chosen[0] in cache:
                pending = cache[chosen[0]]
        for (r, c) in chosen:
            relaxed[r - 1][c - 1] = 0
        reset_all += chosen
        history[-1]["reset_cells"] = list(chosen)
        if verbose:
            print(f"  iter {it}: {len(viol)} violações; reset {chosen or '— (re-invoca)'}")
    return {
        "solved": solved, "board": sol, "n_repairs": len(reset_all),
        "reset_cells": reset_all, "history": history, "iters": it,
        "relaxed": relaxed, "clues_kept": len(original) - len(reset_all),
        "consistent_with_original": all(sol[r - 1][c - 1] == board[r - 1][c - 1]
                                        for (r, c) in original),
        "solver_calls": calls, "time": time.perf_counter() - t0,
    }
