# Resultados do 9x9

Gerado por `python -m sudoku_9x9.experiments`. 315 execuções (15 tabuleiros × 7 métodos × 3 sementes). Duas rodadas em paralelo: os 6 primeiros métodos (270 execuções, 30,8 min de parede, 14 processos) e o `lbm+maxsat:greedy` (45 execuções, 5,0 min, 15 processos). Os tempos por execução foram medidos com os processos concorrendo pela CPU.

`Taxa`: grade válida que respeita as pistas mantidas. `Pistas orig.`: também respeita todas as pistas originais. `Iterações`: épocas (LTN), passos de SA somando os reinícios (LBM), iterações do laço (MaxSAT). `Viol. resid.`: cláusulas de R1–R4 violadas no tabuleiro final.

## Fácil (5 tabuleiros × 3 sementes)

| Método | Taxa | Pistas orig. | Tempo médio (s) | Iterações | Viol. resid. | Reparos | Chamadas ao solver |
|---|---|---|---|---|---|---|---|
| ltn | 7% | 7% | 22.5 | 947 | 9.73 | 0.00 | 1.0 |
| lbm | 87% | 87% | 7.6 | 2,452,549 | 0.53 | 0.00 | 1.0 |
| ltn+maxsat:degree | 27% | 13% | 213.0 | 8 | 9.73 | 8.20 | 9.2 |
| lbm+maxsat:degree | 100% | 87% | 8.5 | 0 | 0.00 | 0.13 | 1.1 |
| ltn+maxsat:random | 27% | 13% | 208.2 | 8 | 17.33 | 8.07 | 9.1 |
| lbm+maxsat:random | 100% | 100% | 9.7 | 0 | 0.00 | 0.20 | 1.2 |
| lbm+maxsat:greedy | 100% | 87% | 14.7 | 0 | 0.00 | 0.13 | 1.7 |

## Médio (5 tabuleiros × 3 sementes)

| Método | Taxa | Pistas orig. | Tempo médio (s) | Iterações | Viol. resid. | Reparos | Chamadas ao solver |
|---|---|---|---|---|---|---|---|
| ltn | 0% | 0% | 22.5 | 1,000 | 23.07 | 0.00 | 1.0 |
| lbm | 7% | 7% | 16.9 | 5,837,745 | 6.00 | 0.00 | 1.0 |
| ltn+maxsat:degree | 13% | 0% | 216.2 | 9 | 20.00 | 8.80 | 9.8 |
| lbm+maxsat:degree | 100% | 7% | 39.1 | 2 | 0.00 | 1.80 | 2.8 |
| ltn+maxsat:random | 7% | 0% | 230.9 | 9 | 27.53 | 9.40 | 10.4 |
| lbm+maxsat:random | 100% | 7% | 44.1 | 2 | 0.00 | 1.93 | 2.9 |
| lbm+maxsat:greedy | 100% | 7% | 90.0 | 1 | 0.00 | 1.27 | 7.2 |

## Difícil (5 tabuleiros × 3 sementes)

| Método | Taxa | Pistas orig. | Tempo médio (s) | Iterações | Viol. resid. | Reparos | Chamadas ao solver |
|---|---|---|---|---|---|---|---|
| ltn | 0% | 0% | 22.4 | 1,000 | 20.93 | 0.00 | 1.0 |
| lbm | 0% | 0% | 17.9 | 6,000,000 | 6.00 | 0.00 | 1.0 |
| ltn+maxsat:degree | 13% | 0% | 239.1 | 9 | 20.00 | 9.47 | 10.5 |
| lbm+maxsat:degree | 100% | 0% | 58.9 | 3 | 0.00 | 2.80 | 3.8 |
| ltn+maxsat:random | 0% | 0% | 254.4 | 10 | 24.93 | 10.00 | 11.0 |
| lbm+maxsat:random | 100% | 0% | 75.6 | 4 | 0.00 | 3.73 | 4.7 |
| lbm+maxsat:greedy | 100% | 0% | 129.4 | 1 | 0.00 | 1.40 | 8.0 |

## Heurísticas nos tabuleiros sem solução (ótimo = soltar 1 pista)

| Método | Resolvidos | Reparo ótimo | Reparos médios | Chamadas ao solver |
|---|---|---|---|---|
| ltn+maxsat:degree | 13% | 0% | 9.47 | 10.5 |
| lbm+maxsat:degree | 100% | 27% | 2.80 | 3.8 |
| ltn+maxsat:random | 0% | 0% | 10.00 | 11.0 |
| lbm+maxsat:random | 100% | 0% | 3.73 | 4.7 |
| lbm+maxsat:greedy | 100% | 60% | 1.40 | 8.0 |

## LTN × LBM (mesma semente)

|  | LBM resolve | LBM falha |
|---|---|---|
| LTN resolve | 0 | 1 |
| LTN falha | 14 | 30 |
