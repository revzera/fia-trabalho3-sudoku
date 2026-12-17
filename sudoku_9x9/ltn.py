"""LTN 9x9: as mesmas fórmulas e a mesma semântica do 4x4, com N = 9.

Reaproveita sudoku/ltn_ops.py (independente de N, sem alterações): produto,
Reichenbach, ∀ por média-p do erro (p = 2) e ∃ por soma probabilística.
Perda: 1 - SatAgg(R1..R4) + lambda * L_pistas; solução: argmax por célula.
A única mudança estrutural é o bloco: reshape(3, 3, 3, 3, N) em vez de
(2, 2, 2, 2, N).
"""
from __future__ import annotations
import time
import torch
from sudoku import ltn_ops as ltn
from .kb import N, BLOCK, rules_cached
from .maxsat import count_violations


class LTNSudoku9(torch.nn.Module):
    def __init__(self, init_std: float = 0.01):
        super().__init__()
        self.x_tensor = torch.nn.Parameter(init_std * torch.randn(N, N, N))

    def x(self, r, c, k):
        return torch.sigmoid(self.x_tensor[r.long(), c.long(), k.long()])

    def x_block(self, b, dr, dc, k):
        xb = (self.x_tensor.reshape(BLOCK, BLOCK, BLOCK, BLOCK, N)
              .permute(0, 2, 1, 3, 4).reshape(N, BLOCK, BLOCK, N))
        return torch.sigmoid(xb[b.long(), dr.long(), dc.long(), k.long()])


class _Vars:
    def __init__(self):
        v = ltn.idx_var
        self.r, self.c, self.k = v("r", N), v("c", N), v("k", N)
        self.k1, self.k2 = v("k1", N), v("k2", N)
        self.c1, self.c2 = v("c1", N), v("c2", N)
        self.r1, self.r2 = v("r1", N), v("r2", N)
        self.b = v("b", N)
        self.dr, self.dc = v("dr", BLOCK), v("dc", BLOCK)
        self.dr1, self.dc1 = v("dr1", BLOCK), v("dc1", BLOCK)
        self.dr2, self.dc2 = v("dr2", BLOCK), v("dc2", BLOCK)


_V = None


def rule_sats(model):
    global _V
    V = _V = _V or _Vars()
    x = ltn.Predicate(func=lambda r, c, k: model.x(r, c, k))
    xb = ltn.Predicate(func=lambda b, dr, dc, k: model.x_block(b, dr, dc, k))
    A, Nt, F, E, I, eq = ltn.And, ltn.Not, ltn.Forall, ltn.Exists, ltn.Implies, ltn.eq
    R1 = F(V.r, F(V.c, A(E(V.k, x(V.r, V.c, V.k)),
            F(V.k1, F(V.k2, I(Nt(eq(V.k1, V.k2)), Nt(A(x(V.r, V.c, V.k1), x(V.r, V.c, V.k2)))))))))
    R2 = F(V.r, F(V.k, A(E(V.c, x(V.r, V.c, V.k)),
            F(V.c1, F(V.c2, I(Nt(eq(V.c1, V.c2)), Nt(A(x(V.r, V.c1, V.k), x(V.r, V.c2, V.k)))))))))
    R3 = F(V.c, F(V.k, A(E(V.r, x(V.r, V.c, V.k)),
            F(V.r1, F(V.r2, I(Nt(eq(V.r1, V.r2)), Nt(A(x(V.r1, V.c, V.k), x(V.r2, V.c, V.k)))))))))
    neq_b = Nt(A(eq(V.dr1, V.dr2), eq(V.dc1, V.dc2)))
    R4 = F(V.b, F(V.k, A(E([V.dr, V.dc], xb(V.b, V.dr, V.dc, V.k)),
            F([V.dr1, V.dc1, V.dr2, V.dc2],
              I(neq_b, Nt(A(xb(V.b, V.dr1, V.dc1, V.k), xb(V.b, V.dr2, V.dc2, V.k))))))))
    return R1.value, R2.value, R3.value, R4.value


def prefilled_loss(x_tensor, mask):
    return ((1.0 - torch.sigmoid(x_tensor)) * mask).pow(2).sum()


def _mask(board):
    m = torch.zeros(N, N, N)
    for r in range(N):
        for c in range(N):
            if board[r][c]:
                m[r, c, board[r][c] - 1] = 1.0
    return m


def extract_solution(model, board):
    with torch.no_grad():
        best = torch.argmax(model.x_tensor, dim=2).numpy() + 1
    return [[board[r][c] or int(best[r, c]) for c in range(N)] for r in range(N)]


def solve(board, max_iter=1000, lr=5e-2, lambda_prefilled=10.0, seed=0,
          init_std=0.01, check_every=10, trace_every=100) -> dict:
    t0 = time.perf_counter()
    torch.manual_seed(seed)
    model = LTNSudoku9(init_std)
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    mask = _mask(board)
    rules = rules_cached()
    trace, converged, it, n_viol = [], False, 0, None
    for it in range(1, max_iter + 1):
        opt.zero_grad()
        sat = ltn.SatAgg(*rule_sats(model))
        loss = (1.0 - sat) + lambda_prefilled * prefilled_loss(model.x_tensor, mask)
        loss.backward()
        opt.step()
        if it % check_every == 0 or it == 1:
            sol = extract_solution(model, board)
            n_viol = count_violations(sol, rules)
            if it % trace_every == 0 or it == 1 or n_viol == 0:
                trace.append((it, float(loss), float(sat), n_viol))
            if n_viol == 0:
                converged = True
                break
    sol = extract_solution(model, board)
    return {"board": sol, "sat": float(sat), "iters": it, "converged": converged,
            "n_viol": count_violations(sol, rules), "trace": trace,
            "probs": torch.sigmoid(model.x_tensor).detach().numpy().copy(),
            "time": time.perf_counter() - t0}
