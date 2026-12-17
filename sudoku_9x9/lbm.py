"""LBM 9x9: a mesma energia e o mesmo simulated annealing do 4x4.

E(x) = lambda * (nº de cláusulas violadas), lambda = 10, sobre x ∈ {0,1}^729.
SA com a regra de Metropolis: propõe trocar um bit de célula livre (as pistas
ficam fixas); aceita se a energia cai e, se sobe dE, com prob. exp(-dE/tau).
tau decresce geometricamente de tau_init a tau_final (da ordem de lambda).

Diferença de implementação em relação ao 4x4: a variação de energia de uma
troca é calculada só nas cláusulas que contêm o bit trocado (cerca de 36 das
11 988), mantendo para cada cláusula o número de literais verdadeiros. O laço
usa listas Python em vez de arrays numpy, que custam mais por acesso escalar.
"""
from __future__ import annotations
import math
import random
import time
from .kb import N, N_VARS, var_index


class LBM9:
    def __init__(self, clauses, lam: float = 10.0):
        self.lam = lam
        self.clauses = [[(var_index(r, c, k) - 1, s) for (r, c, k, s) in cl] for cl in clauses]
        self.pos = [[] for _ in range(N_VARS)]   # cláusulas com o literal x_v
        self.neg = [[] for _ in range(N_VARS)]   # cláusulas com o literal ¬x_v
        for i, cl in enumerate(self.clauses):
            for v, s in cl:
                (self.pos if s == 1 else self.neg)[v].append(i)

    def counts(self, x):
        return [sum(1 for v, s in cl if x[v] == (1 if s == 1 else 0)) for cl in self.clauses]

    def violated(self, x):
        return [i for i, n in enumerate(self.counts(x)) if n == 0]

    def sample(self, x, free, n_steps, tau_init=10.0, tau_final=0.5, rng=None,
               trace_every=10_000):
        """SA a partir de x (lista 0/1, alterada no lugar). Retorna
        (melhor_x, melhor_nº_violadas, trace, passos)."""
        rng = rng or random.Random()
        pos, neg, lam = self.pos, self.neg, self.lam
        cnt = self.counts(x)
        nv = sum(1 for n in cnt if n == 0)
        best, best_nv = x[:], nv
        trace = [(0, lam * nv, nv)]
        if nv == 0 or not free:
            return best, best_nv, trace, 0
        rho = (tau_final / tau_init) ** (1.0 / max(1, n_steps))
        tau = tau_init
        nfree = len(free)
        rand = rng.random
        t = 0
        for t in range(1, n_steps + 1):
            v = free[int(rand() * nfree)]
            if x[v]:            # 1 -> 0: literais x_v ficam falsos, ¬x_v verdadeiros
                d = 0
                for i in pos[v]:
                    if cnt[i] == 1:
                        d += 1
                for i in neg[v]:
                    if cnt[i] == 0:
                        d -= 1
                losing, gaining = pos[v], neg[v]
            else:               # 0 -> 1
                d = 0
                for i in neg[v]:
                    if cnt[i] == 1:
                        d += 1
                for i in pos[v]:
                    if cnt[i] == 0:
                        d -= 1
                losing, gaining = neg[v], pos[v]
            if d <= 0 or rand() < math.exp(-lam * d / tau):
                for i in losing:
                    cnt[i] -= 1
                for i in gaining:
                    cnt[i] += 1
                x[v] ^= 1
                nv += d
                if nv < best_nv:
                    best_nv = nv
                    best = x[:]
                    if nv == 0:
                        trace.append((t, 0.0, 0))
                        break
            tau *= rho
            if t % trace_every == 0:
                trace.append((t, lam * nv, nv))
        return best, best_nv, trace, t

    def solve(self, board, n_restarts=3, n_steps=300_000, seed=0, noise=0.1,
              tau_init=10.0, tau_final=0.5):
        t0 = time.perf_counter()
        rng = random.Random(seed)
        free = free_variables(board)
        best, traces, steps = None, [], 0
        for _ in range(n_restarts):
            x0 = board_to_state(board, noise, rng)
            x, nv, tr, st = self.sample(x0, free, n_steps, tau_init, tau_final, rng)
            traces.append(tr)
            steps += st
            if best is None or nv < best[1]:
                best = (x, nv)
            if nv == 0:
                break
        x, nv = best
        return {"x": x, "board": state_to_board(x, board), "energy": self.lam * nv,
                "n_viol": nv, "trace": traces[-1], "restarts": len(traces),
                "steps": steps, "time": time.perf_counter() - t0}


def free_variables(board):
    return [var_index(r, c, k) - 1 for r in range(1, N + 1) for c in range(1, N + 1)
            if board[r - 1][c - 1] == 0 for k in range(1, N + 1)]


def board_to_state(board, noise, rng):
    x = [0] * N_VARS
    for r in range(1, N + 1):
        for c in range(1, N + 1):
            k0 = board[r - 1][c - 1]
            for k in range(1, N + 1):
                x[var_index(r, c, k) - 1] = int(k == k0) if k0 else int(rng.random() < noise)
    return x


def state_to_board(x, original):
    """Célula livre: o menor k ativo; nenhum ativo -> 1 (como no 4x4)."""
    out = [row[:] for row in original]
    for r in range(1, N + 1):
        for c in range(1, N + 1):
            if not original[r - 1][c - 1]:
                ks = [k for k in range(1, N + 1) if x[var_index(r, c, k) - 1]]
                out[r - 1][c - 1] = ks[0] if ks else 1
    return out
