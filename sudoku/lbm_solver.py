"""Solucionador LBM para Sudoku 4x4 (raciocínio por amostragem).

Estado: x em {0,1}^64, com x[var_index(r,c,k)-1] = 1 sse "célula (r,c) contém k".
Energia: E(x) = lambda * SUM_i phi_i(x), phi_i(x) = PROD_{l em C_i} (1 - val_x(l)).
Para x binário, phi_i(x) = 1 se C_i está violada e 0 se está satisfeita, então
E(x) = lambda * (número de cláusulas violadas). A distribuição
p(x) proporcional a exp(-E(x)/tau) concentra massa nas soluções; o simulated
annealing amostra dela baixando tau aos poucos.

As pistas (R5) entram na energia como cláusulas unitárias e, além disso, são
fixadas (condicionamento na evidência): o SA só troca variáveis de células
livres. Assim, se as pistas forem inconsistentes, o conflito aparece como
violação de R2–R4, e é isso que o laço MaxSAT usa para decidir o que relaxar.
"""
from __future__ import annotations
import time
import numpy as np
from typing import List
from .kb import Clause, var_index, N

N_VARS = N * N * N


class LogicalBoltzmannMachine:
    def __init__(self, clauses: List[Clause], lam: float = 10.0):
        self.clauses = clauses
        self.lam = lam
        self._clause_idx = self._precompute()
        # índice reverso: variável -> [(cláusula, sinal)]
        self._var_clauses = [[] for _ in range(N_VARS)]
        for i, lits in enumerate(self._clause_idx):
            for (v, s) in lits:
                self._var_clauses[v].append((i, s))

    def _precompute(self):
        """Para cada cláusula, lista de (idx0, sign)."""
        return [[(var_index(r, c, k) - 1, sign) for (r, c, k, sign) in cl]
                for cl in self.clauses]

    @staticmethod
    def _val(x, v, s):
        """Valor de verdade do literal (v, s) em x (aceita x em [0,1])."""
        return x[v] if s == +1 else 1.0 - x[v]

    def clause_violation(self, x: np.ndarray, i: int) -> float:
        """phi_i(x) = PROD (1 - val_x(l))."""
        phi = 1.0
        for (v, s) in self._clause_idx[i]:
            phi *= 1.0 - self._val(x, v, s)
        return float(phi)

    def energy(self, x: np.ndarray) -> float:
        """E(x) = lambda * SUM_i phi_i(x)."""
        return self.lam * sum(self.clause_violation(x, i)
                              for i in range(len(self.clauses)))

    def n_violations(self, x: np.ndarray) -> int:
        """Número de cláusulas violadas (x binário)."""
        return sum(1 for i in range(len(self.clauses))
                   if self.clause_violation(x, i) > 0.5)

    def violated(self, x: np.ndarray) -> List[int]:
        """Índices das cláusulas violadas (x binário)."""
        return [i for i in range(len(self.clauses))
                if self.clause_violation(x, i) > 0.5]

    # ---- simulated annealing -------------------------------------------
    def _true_counts(self, x):
        """Número de literais verdadeiros em cada cláusula."""
        return np.array([sum(1 for (v, s) in lits if (x[v] == 1) == (s == 1))
                         for lits in self._clause_idx], dtype=np.int64)

    def _delta(self, x, cnt, v):
        """Variação no nº de cláusulas violadas ao trocar o bit v."""
        d = 0
        for (i, s) in self._var_clauses[v]:
            lit_true = (x[v] == 1) == (s == 1)
            if lit_true and cnt[i] == 1:
                d += 1          # o único literal verdadeiro vira falso
            elif not lit_true and cnt[i] == 0:
                d -= 1          # cláusula violada passa a ser satisfeita
        return d

    def _flip(self, x, cnt, v):
        for (i, s) in self._var_clauses[v]:
            lit_true = (x[v] == 1) == (s == 1)
            cnt[i] += -1 if lit_true else 1
        x[v] = 1 - x[v]

    def sample(self, x_init, n_steps=20_000, tau_init=10.0, tau_final=0.5,
               rng=None, free_vars=None, trace_every=500):
        """SA com Metropolis-Hastings. Retorna (best_x, best_energy, trace).

        O trace é lista de (step, energy, n_viol). Para quando E = 0.
        A temperatura é relativa a lambda: um passo que viola uma cláusula a
        mais custa dE = lambda, aceito com prob. exp(-lambda/tau). Com
        lambda = 10, tau vai de 10 (aceita ~37%) a 0,5 (~2e-9).
        """
        rng = rng if rng is not None else np.random.default_rng()
        x = np.array(x_init, dtype=np.int64).copy()
        free = np.arange(N_VARS) if free_vars is None else np.asarray(free_vars)
        cnt = self._true_counts(x)
        n_viol = int((cnt == 0).sum())
        best_x, best_v = x.copy(), n_viol
        # resfriamento geométrico: tau_init -> tau_final em n_steps
        rho = (tau_final / tau_init) ** (1.0 / max(1, n_steps))
        tau = tau_init
        trace = [(0, self.lam * n_viol, n_viol)]
        if len(free) == 0 or n_viol == 0:
            return best_x, self.lam * best_v, trace
        picks = rng.integers(0, len(free), size=n_steps)
        us = rng.random(n_steps)
        for t in range(1, n_steps + 1):
            v = int(free[picks[t - 1]])
            dE = self.lam * self._delta(x, cnt, v)
            if dE <= 0 or us[t - 1] < np.exp(-dE / tau):
                self._flip(x, cnt, v)
                n_viol += int(dE / self.lam)
                if n_viol < best_v:
                    best_x, best_v = x.copy(), n_viol
            tau = max(tau_final, rho * tau)
            if t % trace_every == 0 or best_v == 0:
                trace.append((t, self.lam * n_viol, n_viol))
            if best_v == 0:
                break
        return best_x, self.lam * best_v, trace

    def solve(self, board, n_restarts=3, n_steps=20_000, seed=0,
              noise=0.1, **sa_kw) -> dict:
        """Retorna dict com 'x', 'board', 'energy', 'n_viol', 'trace',
        'restarts', 'steps', 'time'. 'steps' = passos de SA somados em
        todos os reinícios (até achar energia 0 ou esgotar)."""
        t0 = time.perf_counter()
        rng = np.random.default_rng(seed)
        free = free_variables(board)
        best = None
        traces = []
        steps = 0
        for rep in range(n_restarts):
            x0 = board_to_state(board, noise=noise, rng=rng)
            x, e, tr = self.sample(x0, n_steps=n_steps, rng=rng,
                                   free_vars=free, **sa_kw)
            traces.append(tr)
            steps += tr[-1][0]
            if best is None or e < best[1]:
                best = (x, e)
            if e == 0:
                break
        x, e = best
        return {
            "x": x,
            "board": state_to_board(x, board),
            "energy": e,
            "n_viol": int(round(e / self.lam)),
            "trace": traces[-1],
            "restarts": len(traces),
            "steps": steps,
            "time": time.perf_counter() - t0,
        }


def free_variables(board):
    """Índices (0-based) das variáveis de células vazias."""
    return [var_index(r, c, k) - 1
            for r in range(1, N + 1) for c in range(1, N + 1)
            if board[r - 1][c - 1] == 0
            for k in range(1, N + 1)]


def board_to_state(board, noise=0.1, rng=None):
    """Tabuleiro 4x4 -> x (64,) com ruído Bernoulli.

    Pistas: one-hot exato (fixas). Células vazias: cada bit é 1 com
    probabilidade `noise` (estado inicial aleatório, quase vazio).
    """
    rng = rng if rng is not None else np.random.default_rng()
    x = np.zeros(N_VARS, dtype=np.int64)
    for r in range(1, N + 1):
        for c in range(1, N + 1):
            k0 = board[r - 1][c - 1]
            for k in range(1, N + 1):
                v = var_index(r, c, k) - 1
                if k0 != 0:
                    x[v] = int(k == k0)
                else:
                    x[v] = int(rng.random() < noise)
    return x


def state_to_board(x, original):
    """x (64,) -> tabuleiro 4x4 preservando fixas.

    Célula livre: o valor k com x=1; se houver nenhum ou mais de um
    (R1 violada no estado), escolhe o menor k ativo, ou 1 se nenhum.
    """
    out = [[0] * N for _ in range(N)]
    for r in range(1, N + 1):
        for c in range(1, N + 1):
            if original[r - 1][c - 1] != 0:
                out[r - 1][c - 1] = original[r - 1][c - 1]
                continue
            ks = [k for k in range(1, N + 1) if x[var_index(r, c, k) - 1] == 1]
            out[r - 1][c - 1] = ks[0] if ks else 1
    return out
