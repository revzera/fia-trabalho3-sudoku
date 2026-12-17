# Tabelas geradas por `python -m sudoku.analysis`

Fonte: `results/results.csv` (720 execuções: 30 tabuleiros × 8 métodos × 3 sementes).

## 1. Resultados por dificuldade

`Resolvidos`/`Taxa`: grade válida que respeita as pistas mantidas (o MaxSAT pode ter relaxado algumas). `Respeita todas as pistas`: também bate com todas as pistas originais. `Iterações`: LTN = épocas do Adam; LBM = passos de SA somando os reinícios; +MaxSAT = iterações do laço de reparo.

### Fácil (10 tabuleiros × 3 sementes)

| Método | Resolvidos (sem. 0) | Taxa (3 sementes) | Respeita todas as pistas | Tempo médio (s) | Iterações | Violações residuais (R1–R4) | Reparos |
|---|---|---|---|---|---|---|---|
| ltn | 9/10 | 93% | 93% | 2.19 | 65.67 | 0.67 | 0.00 |
| lbm | 10/10 | 100% | 100% | 0.11 | 1223.17 | 0.00 | 0.00 |
| ltn+maxsat:degree | 10/10 | 100% | 93% | 2.81 | 0.10 | 0.00 | 0.07 |
| ltn+maxsat:random | 10/10 | 100% | 93% | 3.05 | 0.13 | 0.00 | 0.07 |
| ltn+maxsat:greedy | 10/10 | 100% | 93% | 3.40 | 0.07 | 0.00 | 0.07 |
| lbm+maxsat:degree | 10/10 | 100% | 100% | 0.10 | 0.00 | 0.00 | 0.00 |
| lbm+maxsat:random | 10/10 | 100% | 100% | 0.10 | 0.00 | 0.00 | 0.00 |
| lbm+maxsat:greedy | 10/10 | 100% | 100% | 0.10 | 0.00 | 0.00 | 0.00 |

### Médio (10 tabuleiros × 3 sementes)

| Método | Resolvidos (sem. 0) | Taxa (3 sementes) | Respeita todas as pistas | Tempo médio (s) | Iterações | Violações residuais (R1–R4) | Reparos |
|---|---|---|---|---|---|---|---|
| ltn | 9/10 | 90% | 90% | 2.60 | 82.00 | 1.20 | 0.00 |
| lbm | 9/10 | 90% | 90% | 0.97 | 14031.77 | 0.80 | 0.00 |
| ltn+maxsat:degree | 10/10 | 100% | 90% | 3.73 | 0.20 | 0.00 | 0.20 |
| ltn+maxsat:random | 10/10 | 100% | 90% | 4.41 | 0.27 | 0.00 | 0.23 |
| ltn+maxsat:greedy | 10/10 | 100% | 90% | 4.78 | 0.20 | 0.00 | 0.20 |
| lbm+maxsat:degree | 10/10 | 100% | 90% | 1.01 | 0.10 | 0.00 | 0.10 |
| lbm+maxsat:random | 10/10 | 100% | 90% | 0.94 | 0.10 | 0.00 | 0.10 |
| lbm+maxsat:greedy | 10/10 | 100% | 90% | 1.17 | 0.10 | 0.00 | 0.10 |

### Difícil (10 tabuleiros × 3 sementes)

| Método | Resolvidos (sem. 0) | Taxa (3 sementes) | Respeita todas as pistas | Tempo médio (s) | Iterações | Violações residuais (R1–R4) | Reparos |
|---|---|---|---|---|---|---|---|
| ltn | 1/10 | 10% | 10% | 10.36 | 278.00 | 8.80 | 0.00 |
| lbm | 1/10 | 10% | 10% | 4.24 | 54090.53 | 5.27 | 0.00 |
| ltn+maxsat:degree | 10/10 | 100% | 10% | 17.75 | 1.23 | 0.00 | 1.20 |
| ltn+maxsat:random | 10/10 | 100% | 10% | 19.09 | 1.40 | 0.00 | 1.37 |
| ltn+maxsat:greedy | 10/10 | 100% | 10% | 23.73 | 1.17 | 0.00 | 1.17 |
| lbm+maxsat:degree | 10/10 | 100% | 10% | 4.40 | 0.90 | 0.00 | 0.90 |
| lbm+maxsat:random | 10/10 | 100% | 10% | 4.88 | 1.00 | 0.00 | 1.00 |
| lbm+maxsat:greedy | 10/10 | 100% | 10% | 6.19 | 0.90 | 0.00 | 0.90 |

## 2. Heurísticas do MaxSAT

| Solver + heurística | Reparos médios (sem solução) | Reparo ótimo (= 1 pista) | Resolvidos (sem solução) | Chamadas ao solver (sem solução) | Tempo médio sem solução (s) | Tempo médio geral (s) | Reparos médios (geral) |
|---|---|---|---|---|---|---|---|
| ltn+maxsat:degree | 1.40 | 70% | 100% | 2.43 | 19.63 | 8.09 | 0.49 |
| ltn+maxsat:random | 1.60 | 63% | 100% | 2.67 | 21.66 | 8.85 | 0.56 |
| ltn+maxsat:greedy | 1.37 | 73% | 100% | 3.50 | 26.67 | 10.64 | 0.48 |
| lbm+maxsat:degree | 1.00 | 100% | 100% | 2.00 | 4.84 | 1.84 | 0.33 |
| lbm+maxsat:random | 1.10 | 90% | 100% | 2.10 | 5.25 | 1.97 | 0.37 |
| lbm+maxsat:greedy | 1.00 | 100% | 100% | 3.37 | 6.79 | 2.49 | 0.33 |

## 3. LTN × LBM par a par

### Q1. Solução idêntica? (semente 0)

Mesma solução final em 18/30 tabuleiros. Entre os 19 em que os dois resolveram, 18 são idênticos.

| Tab. | Dif. | Pistas | Nº soluções | LTN | LTN válido | LBM | LBM válido | Células diferentes |
|---|---|---|---|---|---|---|---|---|
| 0 | fácil | 1000004003000002 | 1 | 1423324123144132 | sim | 1423324123144132 | sim | 0 |
| 1 | fácil | 0034001020000300 | 1 | 1234341221434321 | sim | 1234341221434321 | sim | 0 |
| 2 | fácil | 0402000030400023 | 1 | 1432231432414123 | sim | 1432231432414123 | sim | 0 |
| 3 | fácil | 4100300404001000 | 1 | 4123321424311342 | sim | 4123321424311342 | sim | 0 |
| 4 | fácil | 1000000400303240 | 1 | 1423231441323241 | sim | 1423231441323241 | sim | 0 |
| 5 | fácil | 0230010020040020 | 1 | 4231314223141423 | sim | 4231314223141423 | sim | 0 |
| 6 | fácil | 0020000103120003 | 1 | 3124323143122143 | não | 3124243143121243 | sim | 4 |
| 7 | fácil | 4013000004002004 | 1 | 4213134234212134 | sim | 4213134234212134 | sim | 0 |
| 8 | fácil | 0000102020300042 | 1 | 4213132424313142 | sim | 4213132424313142 | sim | 0 |
| 9 | fácil | 0304020120000010 | 1 | 1324423121433412 | sim | 1324423121433412 | sim | 0 |
| 10 | médio | 0001300002000030 | 0 | 2441312442141432 | não | 2341312332141432 | não | 3 |
| 11 | médio | 1004000000200300 | 1 | 1234341241232341 | sim | 1234341241232341 | sim | 0 |
| 12 | médio | 0000000140001030 | 1 | 2143342143121234 | sim | 2143342143121234 | sim | 0 |
| 13 | médio | 1000003000003400 | 1 | 1324423121433412 | sim | 1324423121433412 | sim | 0 |
| 14 | médio | 0420000010040000 | 1 | 3421214312344312 | sim | 3421214312344312 | sim | 0 |
| 15 | médio | 0210000040010000 | 1 | 3214143243212143 | sim | 3214143243212143 | sim | 0 |
| 16 | médio | 3002000100000200 | 1 | 3142243113244213 | sim | 3142243113244213 | sim | 0 |
| 17 | médio | 0010200000003040 | 1 | 4312213414233241 | sim | 4312213414233241 | sim | 0 |
| 18 | médio | 0401000000004030 | 1 | 3421124323144132 | sim | 3421124323144132 | sim | 0 |
| 19 | médio | 0020010004000003 | 1 | 4321213434121243 | sim | 4321213434121243 | sim | 0 |
| 20 | difícil | 0002100000300040 | 0 | 4412121441312141 | não | 4312124324313142 | não | 7 |
| 21 | difícil | 2000010000030040 | 2 | 2314413214233241 | sim | 2431312442131342 | sim | 12 |
| 22 | difícil | 0030200000200400 | 0 | 4132234114244413 | não | 4132234112233414 | não | 4 |
| 23 | difícil | 0000040200403000 | 0 | 2314143221433221 | não | 1234341221433421 | não | 6 |
| 24 | difícil | 0000000220003040 | 0 | 1234431224133141 | não | 4213134224313142 | não | 8 |
| 25 | difícil | 0001300001200000 | 0 | 4231344241232314 | não | 1231344241232314 | não | 1 |
| 26 | difícil | 0000040330000010 | 0 | 2341142331424214 | não | 2341142331124213 | não | 2 |
| 27 | difícil | 1000003003000002 | 0 | 1424423123144142 | não | 1423323123114132 | não | 4 |
| 28 | difícil | 0010030000002003 | 0 | 4211131234212143 | não | 1214433234212143 | não | 4 |
| 29 | difícil | 0210300000030000 | 0 | 4214314214232341 | não | 4211313214232341 | não | 2 |

### Q2. Qual convergiu primeiro?

| Dificuldade | LTN tempo médio (s) | LBM tempo médio (s) | LTN quando resolve (s) | LBM quando resolve (s) | LBM mais rápido (pares) | Razão LTN/LBM |
|---|---|---|---|---|---|---|
| fácil | 2.19 | 0.11 | 1.63 | 0.11 | 30/30 | 19.98 |
| médio | 2.60 | 0.97 | 1.79 | 0.62 | 28/30 | 2.69 |
| difícil | 10.36 | 4.24 | 1.93 | 0.07 | 30/30 | 2.44 |
| todos | 5.05 | 1.77 | 1.72 | 0.34 | 88/90 | 2.85 |

### Q3. Estabilidade (sementes 0, 1, 2)

| Método | Dificuldade | Tabuleiros c/ solução variando | Soluções distintas (média) | Var. tempo (s², média) | Var. violações (média) | Desvio-padrão tempo (s) | Resolução varia entre sementes |
|---|---|---|---|---|---|---|---|
| ltn | fácil | 1/10 | 1.20 | 1.54 | 3.73 | 2.33 | 1/10 |
| ltn | médio | 0/10 | 1.00 | 0.05 | 0.00 | 2.54 | 0/9 |
| ltn | difícil | 7/10 | 2.10 | 0.20 | 9.37 | 3.66 | 0/1 |
| ltn | todos | 8/30 | 1.43 | 0.59 | 4.37 | 4.74 | 1/20 |
| lbm | fácil | 0/10 | 1.00 | 0.01 | 0.00 | 0.11 | 0/10 |
| lbm | médio | 1/10 | 1.20 | 0.67 | 1.20 | 1.34 | 0/9 |
| lbm | difícil | 9/10 | 2.80 | 0.12 | 4.13 | 1.70 | 0/1 |
| lbm | todos | 10/30 | 1.67 | 0.27 | 1.78 | 2.18 | 0/20 |

### Q4. Matriz de concordância

**semente 0** (30 pares)

|  | LBM resolve | LBM falha |
|---|---|---|
| LTN resolve | 19 | 0 |
| LTN falha | 1 | 10 |

**3 sementes** (90 pares)

|  | LBM resolve | LBM falha |
|---|---|---|
| LTN resolve | 58 | 0 |
| LTN falha | 2 | 30 |

### Q5. Padrão de erro (média de cláusulas violadas por falha)

`estado` = estado binário antes da decodificação (LTN: grau > 0,5; LBM: bits amostrados). `tabuleiro` = após escolher um valor por célula.

| Método | Quais falhas | Nº | estado R1 | estado R2 | estado R3 | estado R4 | tabuleiro R1 | tabuleiro R2 | tabuleiro R3 | tabuleiro R4 |
|---|---|---|---|---|---|---|---|---|---|---|
| ltn | todas as falhas | 32 | 2.41 | 0.91 | 0.91 | 0.91 | 0.00 | 3.25 | 3.31 | 3.44 |
| ltn | falhas em tab. com solução | 2 | 4.00 | 0.00 | 0.00 | 0.00 | 0.00 | 3.00 | 4.00 | 3.00 |
| lbm | todas as falhas | 30 | 0.90 | 1.83 | 1.37 | 0.30 | 0.00 | 2.67 | 2.20 | 1.20 |
| lbm | falhas em tab. com solução | 0 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
