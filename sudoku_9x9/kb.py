"""KB do Sudoku 9x9: as mesmas regras R1–R5 do 4x4, com N = 9 e blocos 3x3.

729 variáveis x[r,c,k]. Cada regra tem 81 grupos (células, linha×número,
coluna×número, bloco×número), e cada grupo gera 1 cláusula "pelo menos um" e
C(9,2) = 36 cláusulas "no máximo um": 81 × 37 = 2 997 por regra, 11 988 em
R1–R4. R5 acrescenta uma cláusula unitária por pista.

Como no 4x4, pares de células do mesmo bloco que também estão na mesma linha
(ou coluna) geram em R4 a mesma cláusula binária de R2 (R3): são 18 pares por
bloco e número, 18 × 81 = 1 458 duplicatas, 10 530 cláusulas distintas.
"""
from __future__ import annotations
from itertools import combinations
from typing import List, Tuple

N = 9
BLOCK = 3
N_BLOCKS = 9
N_VARS = N * N * N
Literal = Tuple[int, int, int, int]
Clause = List[Literal]
RULE_SIZE = N * N * (1 + N * (N - 1) // 2)     # 2 997


def block_cells(b: int) -> List[Tuple[int, int]]:
    """As 9 células (1-indexadas) do bloco b (1..9)."""
    r0 = ((b - 1) // BLOCK) * BLOCK
    c0 = ((b - 1) % BLOCK) * BLOCK
    return [(r0 + dr, c0 + dc) for dr in range(1, BLOCK + 1)
            for dc in range(1, BLOCK + 1)]


def _group(lits_pos: List[Tuple[int, int, int]]) -> List[Clause]:
    """1 cláusula 'pelo menos um' + pares 'no máximo um' sobre um grupo."""
    out = [[(r, c, k, +1) for (r, c, k) in lits_pos]]
    out += [[(a[0], a[1], a[2], -1), (b[0], b[1], b[2], -1)]
            for a, b in combinations(lits_pos, 2)]
    return out


def build_rules() -> List[Clause]:
    """R1, R2, R3, R4 nessa ordem (11 988 cláusulas)."""
    rng = range(1, N + 1)
    kb: List[Clause] = []
    for r in rng:                                   # R1: célula
        for c in rng:
            kb += _group([(r, c, k) for k in rng])
    for r in rng:                                   # R2: linha
        for k in rng:
            kb += _group([(r, c, k) for c in rng])
    for c in rng:                                   # R3: coluna
        for k in rng:
            kb += _group([(r, c, k) for r in rng])
    for b in range(1, N_BLOCKS + 1):                # R4: bloco
        for k in rng:
            kb += _group([(r, c, k) for (r, c) in block_cells(b)])
    return kb


def clause_prefilled(board) -> List[Clause]:
    """R5: uma cláusula unitária por pista."""
    return [[(r, c, board[r - 1][c - 1], +1)]
            for r in range(1, N + 1) for c in range(1, N + 1)
            if board[r - 1][c - 1] != 0]


_RULES = None


def rules_cached() -> List[Clause]:
    global _RULES
    if _RULES is None:
        _RULES = build_rules()
    return _RULES


def build_kb(board) -> List[Clause]:
    """KB = R1 ∪ R2 ∪ R3 ∪ R4 ∪ R5: 11 988 + nº de pistas."""
    return rules_cached() + clause_prefilled(board)


def rule_tags(kb: List[Clause]) -> List[str]:
    """Regra de cada cláusula, pela posição (as duplicatas impedem pela forma)."""
    base = [f"R{1 + i // RULE_SIZE}" for i in range(4 * RULE_SIZE)]
    return base[:len(kb)] + ["R5"] * max(0, len(kb) - 4 * RULE_SIZE)


def var_index(r: int, c: int, k: int) -> int:
    """(r,c,k) 1-indexado -> 1..729 (DIMACS)."""
    return (r - 1) * N * N + (c - 1) * N + k


def to_dimacs(clauses: List[Clause]) -> List[List[int]]:
    return [[var_index(r, c, k) * s for (r, c, k, s) in cl] for cl in clauses]


def write_cnf(clauses: List[Clause], path: str) -> None:
    with open(path, "w") as f:
        f.write(f"p cnf {N_VARS} {len(clauses)}\n")
        for cl in to_dimacs(clauses):
            f.write(" ".join(map(str, cl)) + " 0\n")


def parse_board(s: str):
    """81 caracteres ('0' ou '.' = vazio) -> lista 9x9."""
    s = s.replace(".", "0")
    return [[int(s[r * N + c]) for c in range(N)] for r in range(N)]


def board_str(board) -> str:
    return "".join(str(v) for row in board for v in row)


if __name__ == "__main__":
    from collections import Counter
    rules = build_rules()
    print(f"R1–R4: {len(rules)} cláusulas (esperado 4 × 2 997 = 11 988)")
    print("por regra:", dict(sorted(Counter(rule_tags(rules)).items())))
    print("distintas:", len({tuple(sorted(cl)) for cl in rules}))
