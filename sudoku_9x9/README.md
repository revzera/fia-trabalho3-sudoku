# Bônus: Sudoku 9x9 com LTN, LBM e MaxSAT

Extensão do trabalho 4x4 para o Sudoku 9x9, com a mesma base de regras, os
mesmos três mecanismos e as mesmas métricas. O código do 4x4 (`sudoku/`) não
foi alterado; o único módulo reaproveitado é `sudoku/ltn_ops.py` (a semântica
fuzzy do LTN), importado sem mudanças.

**Resumo:** a KB e a validação escalaram sem problema. A LBM resolve os
tabuleiros fáceis (87%), mas quase não resolve os médios (7%). O LTN não
escalou (7% nos fáceis, 0% nos demais). O MaxSAT sempre devolve uma grade
válida com a LBM, mas nos médios isso não conta como resolver: a LBM falha e
o laço completa o tabuleiro soltando pistas corretas, e só 7% das soluções
respeitam as pistas originais. Onde o MaxSAT é de fato necessário (tabuleiros
sem solução), o greedy acertou o reparo mínimo em 60% das execuções, contra
27% do degree e 0% do random.

## Como rodar

Da raiz do repositório, com o mesmo ambiente do 4x4:

```bash
python -m sudoku_9x9.kb            # contagem de cláusulas da KB
python -m sudoku_9x9.benchmark     # (re)gera data/benchmark_9x9.csv (semente 2026)
python -m sudoku_9x9.validate_kb   # valida a KB e o benchmark com MiniSat e RC2
python -m sudoku_9x9.experiments   # 15 tabuleiros x 6 métodos x 3 sementes (~31 min, 14 processos)
python -m sudoku_9x9.experiments --methods lbm+maxsat:greedy --workers 15   # acrescenta ao CSV (~5 min)
```

Saídas: `results/results_9x9.csv` (uma linha por tabuleiro, método e
semente), `results/tabelas_9x9.md` e os logs `results/run_log.txt` e
`results/run_log_lbm_greedy.txt`.

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `kb.py` | KB com N = 9 e blocos 3x3: 729 variáveis `x[r,c,k]`, R1–R4 com 2 997 cláusulas cada (81 grupos × (1 "pelo menos um" + 36 pares "no máximo um")), total 11 988 + 1 por pista |
| `sat.py` | Referência exata com PySAT: contagem de soluções (MiniSat), solução e ótimo MaxSAT (RC2, R1–R4 hard e pistas soft) |
| `validate_kb.py` | Confere a contagem, um tabuleiro vazio SAT, uma grade válida que satisfaz a KB e outra inválida que a viola, e cada tabuleiro do benchmark |
| `benchmark.py` | Gera os 15 tabuleiros com semente fixa |
| `ltn.py` | LTN 9x9 (mesmo padrão do 4x4) |
| `lbm.py` | LBM 9x9 com cálculo incremental da energia |
| `maxsat.py` | Laço de reparo com degree, random e greedy |
| `experiments.py` | Experimento e geração das tabelas |

## Benchmark

5 tabuleiros por dificuldade, gerados com a semente 2026 e conferidos com o
MiniSat (unicidade e ausência de solução) e o RC2 (ótimo MaxSAT):

- **fácil:** solução única, 36 pistas;
- **médio:** solução única, 26 pistas;
- **difícil:** sem solução, 30 pistas, sem número repetido visível em linha,
  coluna ou bloco. Parte de um tabuleiro com solução única e troca o valor de
  uma pista por outro sem conflito visível, até o MiniSat dizer que não há
  solução. Basta soltar 1 pista (ótimo = 1, conferido com o RC2).

O critério de "difícil" é o mesmo do 4x4: o caso em que o MaxSAT é necessário.
A enumeração exata do 4x4 (288 grades) é impossível no 9x9 (cerca de
6,7 × 10²¹ grades); a referência passa a ser o MiniSat e o RC2.

## Resultados

315 execuções: 15 tabuleiros × 7 métodos × 3 sementes, as mesmas para LTN e
LBM. Rodaram em duas levas, com vários processos em paralelo: os 6 primeiros
métodos (270 execuções, 30,8 min de tempo de parede, 14 processos) e o LBM +
greedy (45 execuções, 5,0 min, 15 processos). Os tempos por execução foram
medidos com os processos concorrendo pela CPU; somados, dão bem mais que o
tempo de parede.

### Tabela principal: quantas execuções resolveram de fato

"Resolveu de fato" = grade válida que respeita **todas** as pistas originais.
Entre parênteses, a fração com grade válida depois de o MaxSAT soltar
pistas. Nos fáceis e médios (solução única), soltar uma pista correta para
completar o tabuleiro **não conta como resolver**. Nos difíceis nenhuma
solução respeita todas as pistas; o critério é soltar só 1 pista (reparo
mínimo).

| Método | Fácil: resolveu de fato (grade válida) | Médio: resolveu de fato (grade válida) | Difícil: reparo mínimo (grade válida) |
|---|---|---|---|
| LTN | 7% (7%) | 0% (0%) | não se aplica (0%) |
| LBM | 87% (87%) | 7% (7%) | não se aplica (0%) |
| LTN + degree | 13% (27%) | 0% (13%) | 0% (13%) |
| LTN + random | 13% (27%) | 0% (7%) | 0% (0%) |
| LBM + degree | 87% (100%) | 7% (100%) | 27% (100%) |
| LBM + random | 100% (100%) | 7% (100%) | 0% (100%) |
| LBM + greedy | 87% (100%) | 7% (100%) | **60%** (100%) |

Nos médios, todas as variantes com LBM chegam a uma grade válida, mas em 93%
das execuções isso só acontece porque o laço soltou pistas corretas (1,3 a
1,9 em média) até o tabuleiro ficar fácil.

### Detalhe por dificuldade

`Pistas orig.`: respeita todas as pistas originais. `Grade válida`: grade
válida que respeita as pistas mantidas (o MaxSAT pode ter soltado algumas).
`Iterações`: épocas (LTN), passos de SA somando os reinícios (LBM),
iterações do laço (MaxSAT). `Viol. resid.`: cláusulas de R1–R4 violadas no
tabuleiro final.

#### Fácil (5 tabuleiros × 3 sementes)

| Método | Pistas orig. | Grade válida | Tempo médio (s) | Iterações | Viol. resid. | Reparos | Chamadas ao solver |
|---|---|---|---|---|---|---|---|
| LTN | 7% | 7% | 22,5 | 947 | 9,73 | 0 | 1,0 |
| LBM | 87% | 87% | 7,6 | 2 452 549 | 0,53 | 0 | 1,0 |
| LTN + degree | 13% | 27% | 213,0 | 8 | 9,73 | 8,20 | 9,2 |
| LTN + random | 13% | 27% | 208,2 | 8 | 17,33 | 8,07 | 9,1 |
| LBM + degree | 87% | 100% | 8,5 | 0 | 0 | 0,13 | 1,1 |
| LBM + random | 100% | 100% | 9,7 | 0 | 0 | 0,20 | 1,2 |
| LBM + greedy | 87% | 100% | 14,7 | 0 | 0 | 0,13 | 1,7 |

#### Médio (5 tabuleiros × 3 sementes)

| Método | Pistas orig. | Grade válida | Tempo médio (s) | Iterações | Viol. resid. | Reparos | Chamadas ao solver |
|---|---|---|---|---|---|---|---|
| LTN | 0% | 0% | 22,5 | 1 000 | 23,07 | 0 | 1,0 |
| LBM | 7% | 7% | 16,9 | 5 837 745 | 6,00 | 0 | 1,0 |
| LTN + degree | 0% | 13% | 216,2 | 9 | 20,00 | 8,80 | 9,8 |
| LTN + random | 0% | 7% | 230,9 | 9 | 27,53 | 9,40 | 10,4 |
| LBM + degree | 7% | 100% | 39,1 | 2 | 0 | 1,80 | 2,8 |
| LBM + random | 7% | 100% | 44,1 | 2 | 0 | 1,93 | 2,9 |
| LBM + greedy | 7% | 100% | 90,0 | 1 | 0 | 1,27 | 7,2 |

#### Difícil, sem solução (5 tabuleiros × 3 sementes)

| Método | Reparo mínimo (1 pista) | Grade válida | Tempo médio (s) | Iterações | Viol. resid. | Reparos | Chamadas ao solver |
|---|---|---|---|---|---|---|---|
| LTN | não se aplica | 0% | 22,4 | 1 000 | 20,93 | 0 | 1,0 |
| LBM | não se aplica | 0% | 17,9 | 6 000 000 | 6,00 | 0 | 1,0 |
| LTN + degree | 0% | 13% | 239,1 | 9 | 20,00 | 9,47 | 10,5 |
| LTN + random | 0% | 0% | 254,4 | 10 | 24,93 | 10,00 | 11,0 |
| LBM + degree | 27% | 100% | 58,9 | 3 | 0 | 2,80 | 3,8 |
| LBM + random | 0% | 100% | 75,6 | 4 | 0 | 3,73 | 4,7 |
| LBM + greedy | 60% | 100% | 129,4 | 1 | 0 | 1,40 | 8,0 |

**Concordância LTN × LBM** (45 pares, mesma semente): os dois resolvem em 0,
só o LTN em 1, só a LBM em 14, nenhum em 30.

### O que os números mostram

- **LTN:** só resolveu 1 de 45 execuções sozinho (fácil 0, semente 0, em 200
  épocas). Nas demais termina com cerca de 10 cláusulas violadas nos fáceis e
  mais de 20 nos médios e difíceis. Como cada chamada leva ~22 s, o laço
  MaxSAT com o LTN chega ao limite de 10 iterações, solta 8 a 10 pistas e
  ainda assim quase nunca termina.
- **LBM:** resolve os fáceis em 1 a 5 milhões de passos (mediana 1,2 milhão,
  ~6 s), mas nos médios para quase sempre em 6 cláusulas violadas. Cada
  passo troca um único bit; para mudar o valor de uma célula, a cadeia
  precisa passar por um estado que viola R1 (célula vazia ou com dois
  valores), e com 26 pistas esses vales ficam altos demais.
- **MaxSAT nos médios:** quando a LBM não converge, as violações restantes
  envolvem pistas corretas, e o laço solta essas pistas até o tabuleiro
  ficar fácil. A grade sai válida, mas o problema original não foi
  resolvido. O MaxSAT não distingue pista errada de pista correta quando o
  solver é que falhou.
- **MaxSAT nos difíceis (heurísticas):** no 9x9 o greedy passou a fazer
  diferença: acertou o reparo mínimo em 60% das execuções, contra 27% do
  degree e 0% do random, soltando em média 1,4 pistas onde bastava 1 (degree
  2,8; random 3,7). O custo é cerca do dobro de chamadas ao solver (8,0
  contra 3,8) e do tempo (129 s contra 59 s). No 4x4 a diferença era pequena:
  com a LBM, degree e greedy empataram em 100% de reparo mínimo, e com o LTN
  o greedy ficou só um pouco à frente (73% contra 70%). O greedy testa o
  efeito de soltar cada pista candidata antes de escolher, em vez de olhar
  as violações da solução atual; no 9x9, onde a solução que a LBM devolve
  tem violações espalhadas por pistas corretas, essa diferença pesa mais.
- **LTN + greedy: não foi rodado, por decisão de custo.** O LTN sozinho não
  converge no 9x9 (7% nos fáceis, 0% nos demais), e o greedy chama o solver
  uma vez para cada pista candidata (até 5) a cada iteração. Com ~22 s por
  chamada do LTN e até 10 iterações, seriam até 60 chamadas, cerca de 20 min
  por execução e horas no total, para um resultado que seria quase todo de
  falhas. O código suporta o caso (`--methods ltn+maxsat:greedy`).

## O que foi reajustado em relação ao 4x4

| Item | 4x4 | 9x9 | Motivo |
|---|---|---|---|
| Referência exata | enumeração das 288 grades | MiniSat (contagem com cláusulas de bloqueio) e RC2 (ótimo MaxSAT) | 6,7 × 10²¹ grades |
| LTN: épocas / taxa de aprendizado | 300 / 0,05 | 1 000 / 0,1 | numa varredura com 3 tabuleiros e 2 sementes, só lr = 0,1 com init 0,01 resolveu algum caso (1 de 6) |
| LTN: blocos | `reshape(2,2,2,2,N)` | `reshape(3,3,3,3,9)` com permutação | blocos 3x3 |
| LBM: temperatura τ | 10 → 0,5 | 20 → 2,5 | com 10 → 0,5 a cadeia congela com 4 violações nos fáceis |
| LBM: passos | 3 × 20 000 | 3 × 2 000 000 | 729 bits em vez de 64 |
| LBM: energia | recálculo por cláusula | variação só nas cláusulas que contêm o bit trocado (contagem de literais verdadeiros) | 11 988 cláusulas por passo seria inviável; ~1,4 µs por passo |
| MaxSAT: greedy | todas as pistas candidatas | no máximo 5 (as de maior grau) | custo do lookahead |

A semântica do LTN (`ltn_ops`, com ∃ por soma probabilística), a perda
`1 − SatAgg + λ·L_pistas`, o argmax, a energia λ·(cláusulas violadas) com
λ = 10, a regra de Metropolis e o laço de reparo são os mesmos do 4x4.

## Comparação com o 4x4

| | 4x4 | 9x9 |
|---|---|---|
| Variáveis / cláusulas R1–R4 | 64 / 448 | 729 / 11 988 |
| LTN sozinho (fácil / médio) | 93% / 90% | 7% / 0% |
| LBM sozinha (fácil / médio) | 100% / 90% | 87% / 7% |
| Reparo mínimo nos sem solução, LBM + degree / greedy | 100% / 100% | 27% / 60% |

**Escalou:** a KB, a validação com SAT, a geração do benchmark e a LBM nos
tabuleiros fáceis. O laço MaxSAT funciona como mecanismo, sempre devolvendo
uma grade válida com a LBM, e o greedy passa a se destacar das outras
heurísticas.

**Não escalou:** o LTN, cuja descida de gradiente fica presa em ótimos
locais com muitas violações; a LBM com 26 pistas, por causa dos passos de
um bit; e, por consequência, a qualidade do reparo, porque quando o solver
não converge o MaxSAT solta pistas corretas.

**Possível melhoria (não implementada):** na LBM, propor a troca do valor de
uma célula inteira (dois bits de uma vez) em vez de um bit. Isso evita os
estados que violam R1 e deve ajudar muito nos médios, mas muda o esquema de
amostragem pedido no enunciado; por isso ficou só registrada.
