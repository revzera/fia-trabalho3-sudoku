# Trabalho 3 — Raciocínio em NeSy AI: Sudoku 4x4 com LTN, LBM e MaxSAT

**Disciplina:** Fundamentos de IA — ICOMP/UFAM, Prof. Edjard Mota
**Aluno:** Paulo Ricardo Lima de Souza (entrega individual)

Três formas de raciocinar sobre a mesma KB do Sudoku 4x4 (64 variáveis
x[r,c,k], 448 cláusulas R1–R4 + uma por pista):

1. **LTN**: raciocínio por diferenciação (LTNtorch + Adam).
2. **LBM**: raciocínio por amostragem (energia = λ · cláusulas violadas,
   simulated annealing). Gera grades válidas até a partir do tabuleiro vazio.
3. **MaxSAT repair**: R1–R4 hard, pistas soft; relaxa pistas com as
   heurísticas degree, random e greedy e re-invoca o solver.

A análise crítica (as 5 perguntas da comparação LTN × LBM e os traces) está em
[`docs/ANALISE.md`](docs/ANALISE.md).

**Bônus 9x9:** código, benchmark e resultados em [`sudoku_9x9/README.md`](sudoku_9x9/README.md).

Relatório no formato SBC (bônus +5): [`relatorio.pdf`](relatorio.pdf) — fonte LaTeX em [`relatorio/`](relatorio/)

---

## Instalação

Requer Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

O template pedia o pacote `ltn`, mas ele é a versão TensorFlow da biblioteca.
O código usa PyTorch, então o `requirements.txt` instala o **`LTNtorch`**
(importado como `ltn`).

## Como reproduzir

Todos os comandos rodam a partir da raiz do repositório.

```bash
python -m sudoku.kb              # conta as cláusulas da KB (448 + pistas)
python -m sudoku.validate_kb     # valida a KB com MiniSat nos 30 tabuleiros
python -m sudoku.benchmark       # (re)gera data/benchmark.csv (semente fixa)

# experimentos: 30 tabuleiros x 8 métodos x 3 sementes (~5 min com 12 processos)
python -m sudoku.experiments --benchmark data/benchmark.csv \
    --out results/results.csv --seeds 0 1 2

python -m sudoku.analysis        # results/tabelas.md (todas as tabelas da análise)
python -m sudoku.traces          # docs/traces.md (casos completos + LBM generativo)
python -m sudoku.ablation_dedup  # results/ablation_dedup.md (teste da pergunta 5)
```

Para rodar só alguns métodos, use `--methods ltn lbm ltn+maxsat lbm+maxsat`
(MaxSAT com degree) ou escolha a heurística: `lbm+maxsat:greedy`.

Uso direto:

```python
from sudoku.kb import build_kb
from sudoku.ltn_solver import solve as ltn_solve
from sudoku.lbm_solver import LogicalBoltzmannMachine
from sudoku.maxsat_repair import repair

board = [[0,0,0,1],[3,0,0,0],[0,2,0,0],[0,0,3,0]]     # sem solução
lbm = lambda b, seed=0: LogicalBoltzmannMachine(build_kb(b)).solve(b, seed=seed)
res = repair(board, lbm, heuristic="degree")          # imprime o trace
print(res["board"], res["n_repairs"])
```

## Benchmark

[`data/benchmark.csv`](data/benchmark.csv) contém os 6 tabuleiros de
`data/sample_boards.csv`, com o rótulo original, mais 24 gerados por
`sudoku/benchmark.py` para chegar a 10 por dificuldade:

| Dificuldade | Critério dos gerados | Observação |
|---|---|---|
| easy | solução única, 6 pistas | |
| medium | solução única, 4 pistas (mínimo no 4x4) | 1 tabuleiro do professor não tem solução |
| hard | sem solução, sem repetição visível; basta relaxar 1 pista | 1 tabuleiro do professor tem 2 soluções |

O número de soluções e o ótimo MaxSAT de cada tabuleiro são calculados por
enumeração das 288 grades válidas (`sudoku/exact.py`). Essa enumeração é usada
só como referência; os solvers não a usam.

## Resultados

Taxa de resolução (grade válida que respeita as pistas mantidas) nas 3
sementes e tempo médio por tabuleiro. Os tempos foram medidos com 12
processos em paralelo.

| Método | Fácil | Médio | Difícil | Tempo médio (s) |
|---|---|---|---|---|
| LTN | 93% | 90% | 10% | 5,05 |
| LBM | 100% | 90% | 10% | 1,77 |
| LTN + MaxSAT (degree) | 100% | 100% | 100% | 8,09 |
| LTN + MaxSAT (random) | 100% | 100% | 100% | 8,85 |
| LTN + MaxSAT (greedy) | 100% | 100% | 100% | 10,64 |
| LBM + MaxSAT (degree) | 100% | 100% | 100% | 1,84 |
| LBM + MaxSAT (random) | 100% | 100% | 100% | 1,97 |
| LBM + MaxSAT (greedy) | 100% | 100% | 100% | 2,49 |

Nos 10 tabuleiros sem solução, o ótimo é relaxar 1 pista. Taxa de reparo
ótimo:

| Heurística | com LTN | com LBM |
|---|---|---|
| degree | 70% | 100% |
| random | 63% | 90% |
| greedy | 73% | 100% |

Principais conclusões (detalhes em `docs/ANALISE.md`):
- O LBM foi mais rápido em 88 de 90 pares e nunca falhou onde o LTN acertou.
- Quando os dois resolvem, a solução é a mesma (18/19); a exceção é um
  tabuleiro com 2 soluções.
- O LTN falha por indecisão (R1 no estado fuzzy). O LBM falha por conflito
  em R2/R3.
- A partir do tabuleiro vazio, o LBM gerou 30/30 grades válidas, 28 distintas.

## Alterações em relação ao template

- `ltn` → `LTNtorch`. As regras R1–R4 mantêm a notação do enunciado
  (`ltn.Exists`, `ltn.And`, `ltn.eq`...) por meio de `sudoku/ltn_ops.py`.
- O ∃ do LTN usa a soma probabilística, não a média-p: com a média-p, a
  solução correta não era o ótimo e o LTN não resolvia nada.
- `LTNSudoku` inicializa com ruído pequeno (com zeros, a simetria entre os
  valores trava o gradiente).
- Temperatura do SA calibrada para λ = 10 (τ de 10 a 0,5).
- `lbm_solver.solve` devolve também `steps` (passos de SA), usado como
  "iterações" do LBM.
- `heuristic_random` aceita `random.Random` ou `numpy.random.Generator`.
- `kb.py` ganhou `build_rules` (R1–R4) e `rule_tags` (regra de cada cláusula).
- Novos módulos: `exact.py`, `benchmark.py`, `analysis.py`, `traces.py`,
  `validate_kb.py`, `ablation_dedup.py`.
- O `_grader.py` citado no template não veio no material.

## Estrutura

```
├── README.md
├── ENUNCIADO.tex / .pdf
├── requirements.txt
├── data/
│   ├── sample_boards.csv      ← 6 tabuleiros do professor
│   └── benchmark.csv          ← 30 tabuleiros usados nos experimentos
├── docs/
│   ├── ANALISE.md             ← análise crítica (entrega)
│   ├── traces.md              ← traces completos gerados
│   ├── teoria.md, neurosymbolic_resumo.md
├── results/
│   ├── results.csv            ← 720 execuções
│   ├── tabelas.md             ← tabelas da análise
│   ├── ablation_dedup.md      ← teste da hipótese da pergunta 5
│   └── run_log.txt
└── sudoku/
    ├── kb.py                  ← R1–R5, DIMACS
    ├── ltn_ops.py             ← operadores LTN sobre o LTNtorch
    ├── ltn_solver.py          ← LTN
    ├── lbm_solver.py          ← LBM (energia + SA)
    ├── maxsat_repair.py       ← laço MaxSAT + 3 heurísticas
    ├── experiments.py         ← protocolo experimental
    ├── analysis.py            ← tabelas (Q1–Q5, heurísticas)
    ├── traces.py              ← casos completos + geração do vazio
    ├── ablation_dedup.py      ← teste: duplicatas da KB x erro do LBM
    ├── benchmark.py, exact.py, validate_kb.py
```
