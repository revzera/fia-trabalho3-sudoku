"""Solucionador LTN para Sudoku 4x4 (raciocínio por diferenciação).

Os 64 graus de verdade x[r,c,k] = sigmoid(x_tensor[r,c,k]) são os parâmetros.
As regras R1–R4 viram fórmulas fuzzy (ver ``ltn_ops``), e o Adam ajusta os
parâmetros para maximizar a satisfação agregada; as pistas (R5) entram como
termo de perda separado, com peso lambda.
"""
from __future__ import annotations
import time
import numpy as np
import torch
from typing import List
from . import ltn_ops as ltn
from .kb import N, build_rules
from .maxsat_repair import count_violations


class LTNSudoku(torch.nn.Module):
    def __init__(self, init_std: float = 0.0):
        super().__init__()
        # init_std > 0 quebra a simetria entre os valores k (com zeros,
        # todos os k recebem o mesmo gradiente e o treino fica num ponto de sela)
        self.x_tensor = torch.nn.Parameter(init_std * torch.randn(N, N, N))

    def x(self, r, c, k):
        return torch.sigmoid(self.x_tensor[r.long(), c.long(), k.long()])

    def x_block(self, b, dr, dc, k):
        xb = (self.x_tensor
              .reshape(2, 2, 2, 2, N)
              .permute(0, 2, 1, 3, 4)
              .reshape(4, 2, 2, N))
        return torch.sigmoid(xb[b.long(), dr.long(), dc.long(), k.long()])


def compute_R1(x_fn, r, c, k, k1, k2) -> torch.Tensor:
    """R1: cada célula tem exatamente um número (FORNECIDO como referência)."""
    at_least = ltn.Exists(k, x_fn(r, c, k))
    neq      = ltn.Not(ltn.eq(k1, k2))
    both     = ltn.And(x_fn(r, c, k1), x_fn(r, c, k2))
    at_most  = ltn.Forall(k1, ltn.Forall(k2, ltn.Implies(neq, ltn.Not(both))))
    return ltn.Forall(r, ltn.Forall(c, ltn.And(at_least, at_most)))


def compute_R2(x_fn, r, c, k, c1, c2) -> torch.Tensor:
    """R2: cada número 1x por linha. Para todo (r,k): existe c com x(r,c,k)
    e não há duas colunas c1 != c2 com k."""
    at_least = ltn.Exists(c, x_fn(r, c, k))
    neq      = ltn.Not(ltn.eq(c1, c2))
    both     = ltn.And(x_fn(r, c1, k), x_fn(r, c2, k))
    at_most  = ltn.Forall(c1, ltn.Forall(c2, ltn.Implies(neq, ltn.Not(both))))
    return ltn.Forall(r, ltn.Forall(k, ltn.And(at_least, at_most)))


def compute_R3(x_fn, r, c, k, r1, r2) -> torch.Tensor:
    """R3: cada número 1x por coluna. Para todo (c,k): existe r com x(r,c,k)
    e não há duas linhas r1 != r2 com k."""
    at_least = ltn.Exists(r, x_fn(r, c, k))
    neq      = ltn.Not(ltn.eq(r1, r2))
    both     = ltn.And(x_fn(r1, c, k), x_fn(r2, c, k))
    at_most  = ltn.Forall(r1, ltn.Forall(r2, ltn.Implies(neq, ltn.Not(both))))
    return ltn.Forall(c, ltn.Forall(k, ltn.And(at_least, at_most)))


def compute_R4(x_fn_block, b, k, dr, dc, dr1, dc1, dr2, dc2) -> torch.Tensor:
    """R4: cada número 1x por bloco 2x2. Posições do bloco são (dr,dc);
    duas posições são diferentes se diferem em dr ou em dc."""
    at_least = ltn.Exists([dr, dc], x_fn_block(b, dr, dc, k))
    neq      = ltn.Not(ltn.And(ltn.eq(dr1, dr2), ltn.eq(dc1, dc2)))
    both     = ltn.And(x_fn_block(b, dr1, dc1, k), x_fn_block(b, dr2, dc2, k))
    at_most  = ltn.Forall([dr1, dc1, dr2, dc2],
                          ltn.Implies(neq, ltn.Not(both)))
    return ltn.Forall(b, ltn.Forall(k, ltn.And(at_least, at_most)))


def prefilled_loss(x_tensor, board):
    mask = torch.zeros(N, N, N)
    for r in range(N):
        for c in range(N):
            k = board[r][c]
            if k > 0:
                mask[r, c, k - 1] = 1.0
    probs = torch.sigmoid(x_tensor)
    return ((1.0 - probs) * mask).pow(2).sum()


class _Vars:
    """Variáveis LTN de índice (0..3 ou 0..1), criadas uma vez."""
    def __init__(self):
        v = ltn.idx_var
        self.r, self.c, self.k = v("r", N), v("c", N), v("k", N)
        self.k1, self.k2 = v("k1", N), v("k2", N)
        self.c1, self.c2 = v("c1", N), v("c2", N)
        self.r1, self.r2 = v("r1", N), v("r2", N)
        self.b = v("b", N)
        self.dr, self.dc = v("dr", 2), v("dc", 2)
        self.dr1, self.dc1 = v("dr1", 2), v("dc1", 2)
        self.dr2, self.dc2 = v("dr2", 2), v("dc2", 2)


_V = None


def _vars():
    global _V
    if _V is None:
        _V = _Vars()
    return _V


def rule_sats(model):
    """Graus de satisfação de R1..R4 (tensores escalares)."""
    V = _vars()
    x_fn = ltn.Predicate(func=lambda r, c, k: model.x(r, c, k))
    xb_fn = ltn.Predicate(func=lambda b, dr, dc, k: model.x_block(b, dr, dc, k))
    return (
        compute_R1(x_fn, V.r, V.c, V.k, V.k1, V.k2).value,
        compute_R2(x_fn, V.r, V.c, V.k, V.c1, V.c2).value,
        compute_R3(x_fn, V.r, V.c, V.k, V.r1, V.r2).value,
        compute_R4(xb_fn, V.b, V.k, V.dr, V.dc, V.dr1, V.dc1, V.dr2, V.dc2).value,
    )


def ltn_loss(model, board, lambda_prefilled=10.0):
    """L = (1 - SatAgg(R1,R2,R3,R4)) + lambda * prefilled_loss.
    Retorna (loss, sat, sats_por_regra)."""
    sats = rule_sats(model)
    sat = ltn.SatAgg(*sats)
    loss = (1.0 - sat) + lambda_prefilled * prefilled_loss(model.x_tensor, board)
    return loss, sat, sats


def solve(board, max_iter=1000, lr=5e-2, lambda_prefilled=10.0, seed=0,
          init_std=0.01, check_every=10, trace_every=50) -> dict:
    """Loop de treino com Adam. Retorna dict com 'board', 'sat', 'iters',
    'converged', 'trace', 'probs', 'n_viol', 'time'.

    Para assim que a solução extraída (argmax) satisfaz R1–R4 e as pistas.
    O trace é lista de (iter, loss, sat, n_viol).
    """
    t0 = time.perf_counter()
    torch.manual_seed(seed)
    model = LTNSudoku(init_std=init_std)
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    rules = build_rules()
    trace = []
    converged = False
    it = 0
    n_viol = None
    for it in range(1, max_iter + 1):
        opt.zero_grad()
        loss, sat, _ = ltn_loss(model, board, lambda_prefilled)
        loss.backward()
        opt.step()
        if it % check_every == 0 or it == 1:
            sol = extract_solution(model, board)
            n_viol = count_violations(sol, rules)
            if it % trace_every == 0 or it == 1 or n_viol == 0:
                trace.append((it, float(loss.detach()), float(sat.detach()), n_viol))
            if n_viol == 0:
                converged = True
                break
    with torch.no_grad():
        _, sat, sats = ltn_loss(model, board, lambda_prefilled)
    sol = extract_solution(model, board)
    return {
        "board": sol,
        "sat": float(sat),
        "rule_sat": [float(s) for s in sats],
        "iters": it,
        "converged": converged,
        "n_viol": count_violations(sol, rules),
        "trace": trace,
        "probs": torch.sigmoid(model.x_tensor).detach().numpy().copy(),
        "time": time.perf_counter() - t0,
    }


def extract_solution(model, board):
    """argmax_k sigmoid(x_tensor[r,c,k]); preserva fixas."""
    with torch.no_grad():
        best = torch.argmax(model.x_tensor, dim=2).numpy() + 1
    return [[board[r][c] if board[r][c] != 0 else int(best[r, c])
             for c in range(N)] for r in range(N)]
