"""Laço de reparo inspirado em MaxSAT (raciocínio simbólico sobre a KB).

Uso:
    from .maxsat_repair import repair
    result = repair(
        board     = [[1,0,0,0],[0,0,4,0],[0,3,0,0],[0,0,0,2]],
        solver_fn = lambda b: ltn_solve(b, max_iter=500),
        clauses   = build_kb(board),
        heuristic = 'degree',    # 'degree' | 'random' | 'greedy'
        max_iter  = 10,
    )
"""
from __future__ import annotations
import copy
import random
import time
from typing import Callable, Dict, List, Tuple
from .kb import Clause, build_kb, N


def _eval_literal(board, lit):
    r, c, k, sign = lit
    cell = board[r - 1][c - 1]
    if cell == 0:
        return 0
    is_true = (cell == k)
    return int(is_true) if sign == +1 else int(not is_true)


def clause_satisfied(board, clause) -> bool:
    return any(_eval_literal(board, lit) for lit in clause)


def count_violations(board, clauses) -> int:
    return sum(1 for cl in clauses if not clause_satisfied(board, cl))


def violated_clauses(board, clauses) -> List[int]:
    return [i for i, cl in enumerate(clauses)
            if not clause_satisfied(board, cl)]


def _cells_of_clause(clause):
    seen = set()
    cells = []
    for (r, c, _, _) in clause:
        if (r, c) not in seen:
            seen.add((r, c))
            cells.append((r, c))
    return cells


def clue_cells(board) -> List[Tuple[int, int]]:
    """Células (1-indexadas) preenchidas no tabuleiro (as pistas)."""
    return [(r, c) for r in range(1, N + 1) for c in range(1, N + 1)
            if board[r - 1][c - 1] != 0]


def cell_degrees(clauses, violadas) -> Dict[Tuple[int, int], int]:
    """Nº de cláusulas violadas em que cada célula aparece."""
    deg: Dict[Tuple[int, int], int] = {}
    for i in violadas:
        for cell in _cells_of_clause(clauses[i]):
            deg[cell] = deg.get(cell, 0) + 1
    return deg


def _candidates(clauses, violadas, candidates=None):
    """Células das cláusulas violadas, restritas a `candidates` (as pistas
    ainda ativas, pois resetar célula vazia não muda o tabuleiro)."""
    deg = cell_degrees(clauses, violadas)
    cells = sorted(deg)
    if candidates is not None:
        allowed = set(candidates)
        cells = [cell for cell in cells if cell in allowed]
    return cells, deg


# Heurísticas
def heuristic_degree(board, clauses, violadas, k=1, candidates=None, **_):
    """Reseta as k células em mais cláusulas violadas.
    Empate: ordem de leitura (linha, coluna), para ser determinística."""
    cells, deg = _candidates(clauses, violadas, candidates)
    cells.sort(key=lambda cell: (-deg[cell], cell))
    return cells[:k]


def heuristic_random(board, clauses, violadas, k=1, rng=None, candidates=None,
                     **_):
    """Escolhe k células aleatórias entre as violadas.
    Aceita `rng` como random.Random ou numpy.random.Generator."""
    rng = rng if rng is not None else random.Random(0)
    cells, _deg = _candidates(clauses, violadas, candidates)
    k = min(k, len(cells))
    if hasattr(rng, "sample"):                 # random.Random
        return rng.sample(cells, k)
    idx = rng.permutation(len(cells))[:k]      # numpy Generator
    return [cells[int(i)] for i in idx]


def heuristic_greedy(board, clauses, violadas, k=1, candidates=None,
                     relaxed=None, solver_fn=None, cache=None, **_):
    """Para cada célula candidata, testa reset e conta violações restantes;
    escolhe as k que mais reduzem.

    "Testar o reset" = resetar a pista no tabuleiro relaxado, chamar o
    solver de novo e contar as violações da nova solução (lookahead de um
    passo). Sem `solver_fn`, a contagem é feita na própria solução atual,
    o que equivale a tirar as cláusulas da célula (vira o degree).
    Os resultados do lookahead ficam em `cache` para o laço reaproveitar.
    Empate: maior grau, depois ordem de leitura.
    """
    cells, deg = _candidates(clauses, violadas, candidates)
    scores = {}
    for cell in cells:
        if solver_fn is not None and relaxed is not None:
            trial = copy.deepcopy(relaxed)
            trial[cell[0] - 1][cell[1] - 1] = 0
            res = solver_fn(trial)
            hard = build_rules_cached()
            scores[cell] = count_violations(res["board"], hard)
            if cache is not None:
                cache[cell] = res
        else:
            scores[cell] = len(violadas) - deg[cell]
    cells.sort(key=lambda cell: (scores[cell], -deg[cell], cell))
    return cells[:k]


HEURISTICS = {
    'degree': heuristic_degree,
    'random': heuristic_random,
    'greedy': heuristic_greedy,
}


_RULES = None


def build_rules_cached():
    global _RULES
    if _RULES is None:
        from .kb import build_rules
        _RULES = build_rules()
    return _RULES


def _call_solver(solver_fn, board, seed):
    """Chama solver_fn(board, seed=...) ou, se não aceitar seed, solver_fn(board)."""
    try:
        return solver_fn(board, seed=seed)
    except TypeError:
        return solver_fn(board)


def _show(board):
    return "/".join("".join(str(v) if v else "." for v in row) for row in board)


# Laço principal
def repair(board, solver_fn, clauses=None, heuristic="degree",
           max_iter=10, k_reset=1, seed=0, verbose=True, timeout=None) -> Dict:
    """Laço de reparo estilo MaxSAT.

    R1–R4 são cláusulas hard; as pistas (R5) são soft. A cada iteração:
    resolve o tabuleiro relaxado, conta as violações de R1–R4 + pistas
    ativas, e, se houver, a heurística escolhe pistas envolvidas nas
    cláusulas violadas para resetar. Se nenhuma pista estiver envolvida
    (o solver só não convergiu), nada é resetado e o solver é re-invocado
    com outra semente.

    `solver_fn(board, seed=...)` deve devolver um dict com 'board' completo
    (pode ignorar seed). `clauses` não é usado para decidir a validade: a
    KB é reconstruída a partir do tabuleiro relaxado a cada iteração, para
    que pistas relaxadas deixem de contar.

    Retorna dict: 'solved', 'board', 'n_repairs', 'history', 'iters',
    'relaxed', 'reset_cells', 'clues_kept', 'consistent_with_original',
    'time', 'solver_calls'. O 'history' é lista de dicts com 'iter',
    'n_viol', 'reset_cells', 'board' (e mais detalhes).
    """
    t0 = time.perf_counter()
    rng = random.Random(seed)
    hfn = HEURISTICS[heuristic]
    relaxed = copy.deepcopy(board)
    original_clues = clue_cells(board)
    history = []
    reset_all: List[Tuple[int, int]] = []
    calls = 0
    cache: Dict[Tuple[int, int], dict] = {}
    pending = None          # resultado de lookahead reaproveitado
    solved = False
    sol = None
    it = 0
    for it in range(max_iter + 1):
        if pending is not None:
            res, pending = pending, None
        else:
            res = _call_solver(solver_fn, relaxed, seed + it)
            calls += 1
        sol = res["board"]
        kb = build_kb(relaxed)
        viol = violated_clauses(sol, kb)
        entry = {
            "iter": it,
            "n_viol": len(viol),
            "reset_cells": [],
            "board": copy.deepcopy(sol),
            "relaxed": copy.deepcopy(relaxed),
            "solver_trace": res.get("trace"),
        }
        history.append(entry)
        if not viol:
            solved = True
            break
        if it == max_iter or (timeout and time.perf_counter() - t0 > timeout):
            break
        active = clue_cells(relaxed)
        kw = {"candidates": active}
        if heuristic == "random":
            kw["rng"] = rng
        if heuristic == "greedy":
            cache.clear()
            kw.update(relaxed=relaxed, cache=cache,
                      solver_fn=lambda b: _call_solver(solver_fn, b,
                                                       seed + it + 1))
        chosen = hfn(sol, kb, viol, k=k_reset, **kw)
        if heuristic == "greedy":
            calls += len(cache)
            if len(chosen) == 1 and chosen[0] in cache:
                pending = cache[chosen[0]]
        for (r, c) in chosen:
            relaxed[r - 1][c - 1] = 0
        reset_all.extend(chosen)
        entry["reset_cells"] = list(chosen)
        if verbose:
            print(f"  iter {it}: {len(viol)} violações; "
                  f"reset {chosen or '— (re-invoca)'}; tabuleiro {_show(relaxed)}")
    if verbose:
        print(f"  {'resolvido' if solved else 'NÃO resolvido'} após "
              f"{it} iterações, {len(reset_all)} pistas relaxadas")
    consistent = all(sol[r - 1][c - 1] == board[r - 1][c - 1]
                     for (r, c) in original_clues)
    return {
        "solved": solved,
        "board": sol,
        "n_repairs": len(reset_all),
        "reset_cells": reset_all,
        "history": history,
        "iters": it,
        "relaxed": relaxed,
        "clues_kept": len(original_clues) - len(reset_all),
        "consistent_with_original": consistent,
        "solver_calls": calls,
        "time": time.perf_counter() - t0,
    }
