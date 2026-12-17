"""Valida a KB 9x9 com o MiniSat.

1. Contagem: R1–R4 = 11 988 cláusulas (2 997 por regra).
2. Tabuleiro vazio: a KB é satisfatível e o modelo decodifica para uma grade
   válida (checada sem a KB, linha/coluna/bloco).
3. Uma grade válida conhecida satisfaz todas as cláusulas; trocar dois números
   dela viola alguma.
4. Para cada tabuleiro do benchmark: o MiniSat confirma o número de soluções
   (1 nos fáceis e médios, 0 nos difíceis), a solução encontrada é uma grade
   válida que respeita as pistas, e o RC2 confirma que basta soltar 1 pista
   nos difíceis.

Uso: python -m sudoku_9x9.validate_kb
"""
from __future__ import annotations
from pathlib import Path
from .kb import build_rules, build_kb, rule_tags, parse_board
from .sat import n_solutions, solve, min_relax, is_valid_grid
from .maxsat import count_violations

BENCH = Path(__file__).parent / "data" / "benchmark_9x9.csv"
GRID = "534678912672195348198342567859761423426853791713924856961537284287419635345286179"


def main():
    rules = build_rules()
    from collections import Counter
    cnt = Counter(rule_tags(rules))
    assert len(rules) == 11_988 and all(v == 2_997 for v in cnt.values()), cnt
    print(f"contagem ok: {len(rules)} cláusulas, {dict(sorted(cnt.items()))}")

    empty = [[0] * 9 for _ in range(9)]
    g = solve(empty)
    assert g is not None and is_valid_grid(g)
    print("tabuleiro vazio: satisfatível, modelo é grade válida")

    grid = parse_board(GRID)
    assert is_valid_grid(grid) and count_violations(grid, build_kb(grid)) == 0
    bad = [row[:] for row in grid]
    bad[0][0], bad[0][1] = bad[0][1], bad[0][0]
    assert count_violations(bad, rules) > 0
    print("grade conhecida satisfaz a KB; com dois números trocados, viola", count_violations(bad, rules))

    if BENCH.exists():
        import csv
        for i, (puz, dif) in enumerate(csv.reader(open(BENCH))):
            if puz == "puzzle":
                continue
            b = parse_board(puz)
            n = n_solutions(b, limit=2)
            exp = 0 if dif == "hard" else 1
            assert n == exp, (i, dif, n)
            if n:
                s = solve(b)
                assert is_valid_grid(s) and count_violations(s, build_kb(b)) == 0
            else:
                assert min_relax(b) == 1, (i, "min_relax")
            print(f"  tabuleiro {puz[:9]}... ({dif}): {n} solução(ões)"
                  + ("" if n else ", ótimo MaxSAT = soltar 1 pista"))
    print("KB 9x9 validada")


if __name__ == "__main__":
    main()
