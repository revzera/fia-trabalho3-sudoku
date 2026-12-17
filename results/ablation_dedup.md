# Teste: duplicatas da KB e o padrão de erro do LBM

10 tabuleiros sem solução × 10 sementes. A KB original tem 452 cláusulas, 64 delas duplicadas. Conflito = par de células com o mesmo valor na mesma linha, coluna ou bloco, contado no tabuleiro final.

| KB | conflitos dentro de blocos | conflitos fora de blocos | fração dentro |
|---|---|---|---|
| original | 59 | 211 | 22% |
| sem duplicatas | 48 | 206 | 19% |

Referência: dos 56 pares de células que compartilham linha, coluna ou bloco, 24 ficam no mesmo bloco (43%).
