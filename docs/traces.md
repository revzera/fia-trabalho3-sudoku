# Traces de resolução

Gerado por `python -m sudoku.traces`. Configuração: LTN {'max_iter': 300, 'lr': 0.05, 'lambda_prefilled': 10.0, 'init_std': 0.01}; LBM {'n_restarts': 3, 'n_steps': 20000}; MaxSAT até 10 iterações, 1 pista por iteração.

## Caso 1: tabuleiro fácil resolvido direto pelo LTN

Primeiro tabuleiro do exemplo do professor (solução única). O LTN converge na primeira chamada e o MaxSAT não precisa agir.

Solver: **LTN**, heurística: **degree**, semente 0. Soluções do tabuleiro original: 1; ótimo MaxSAT: relaxar 0 pista(s).

**Tabuleiro inicial** (pistas entre colchetes):

```
[1] . | .  . 
 .  . |[4] . 
------+------
 . [3]| .  . 
 .  . | . [2]
```

### Iteração 0 do MaxSAT

Tabuleiro enviado ao solver: `1.../..4./.3../...2`

Trace do LTN:

| iteração | perda | SatAgg(R1–R4) | violações (argmax) |
|---|---|---|---|
| 1 | 10.3046 | 0.7340 | 42 |
| 30 | 2.0979 | 0.7558 | 0 |

Solução proposta (pistas ativas entre colchetes):

```
[1] 4 | 2  3 
 3  2 |[4] 1 
------+------
 2 [3]| 1  4 
 4  1 | 3 [2]
```

Violações: **0** (nenhuma).

### Resultado

- Resolvido: **sim** em 0 iteração(ões) do MaxSAT, 1 chamada(s) ao solver, 0.52 s.
- Pistas relaxadas (reparos): **0** []; ótimo = 0.

**Solução final:**

```
 1  4 | 2  3 
 3  2 | 4  1 
------+------
 2  3 | 1  4 
 4  1 | 3  2 
```

## Caso 2: tabuleiro sem solução reparado com LBM + degree

Terceiro tabuleiro do exemplo do professor (rótulo 'medium'). As 4 pistas não têm conflito visível, mas o conjunto é insatisfatível.

Solver: **LBM**, heurística: **degree**, semente 0. Soluções do tabuleiro original: 0; ótimo MaxSAT: relaxar 1 pista(s).

**Tabuleiro inicial** (pistas entre colchetes):

```
 .  . | . [1]
[3] . | .  . 
------+------
 . [2]| .  . 
 .  . |[3] . 
```

### Iteração 0 do MaxSAT

Tabuleiro enviado ao solver: `...1/3.../.2../..3.`

Trace do LBM (último dos até 3 reinícios do SA; a solução é a de menor energia entre eles):

| passo SA | energia | cláusulas violadas |
|---|---|---|
| 0 | 460 | 46 |
| 2500 | 80 | 8 |
| 5000 | 60 | 6 |
| 7500 | 60 | 6 |
| 10000 | 60 | 6 |
| 12500 | 60 | 6 |
| 15000 | 60 | 6 |
| 17500 | 60 | 6 |
| 20000 | 60 | 6 |

Solução proposta (pistas ativas entre colchetes):

```
 2  3 | 4 [1]
[3] 1 | 2  3 
------+------
 3 [2]| 1  4 
 1  4 |[3] 2 
```

Violações: **6** (R2: 2, R3: 2, R4: 2).

Heurística degree reseta: **(2,1)=3**.

### Iteração 1 do MaxSAT

Tabuleiro enviado ao solver: `...1/..../.2../..3.`

Trace do LBM (último dos até 3 reinícios do SA; a solução é a de menor energia entre eles):

| passo SA | energia | cláusulas violadas |
|---|---|---|
| 0 | 440 | 44 |
| 490 | 0 | 0 |

Solução proposta (pistas ativas entre colchetes):

```
 4  3 | 2 [1]
 2  1 | 4  3 
------+------
 3 [2]| 1  4 
 1  4 |[3] 2 
```

Violações: **0** (nenhuma).

### Resultado

- Resolvido: **sim** em 1 iteração(ões) do MaxSAT, 2 chamada(s) ao solver, 1.91 s.
- Pistas relaxadas (reparos): **1** ['(2,1)']; ótimo = 1.

**Solução final:**

```
 4  3 | 2  1 
 2  1 | 4  3 
------+------
 3  2 | 1  4 
 1  4 | 3  2 
```

## Caso 3: tabuleiro sem solução reparado com LTN + degree

Quinto tabuleiro do exemplo (rótulo 'hard'), também sem solução. Aqui o degree relaxa mais pistas do que o necessário.

Solver: **LTN**, heurística: **degree**, semente 0. Soluções do tabuleiro original: 0; ótimo MaxSAT: relaxar 1 pista(s).

**Tabuleiro inicial** (pistas entre colchetes):

```
 .  . | . [2]
[1] . | .  . 
------+------
 .  . |[3] . 
 .  . |[4] . 
```

### Iteração 0 do MaxSAT

Tabuleiro enviado ao solver: `...2/1.../..3./..4.`

Trace do LTN:

| iteração | perda | SatAgg(R1–R4) | violações (argmax) |
|---|---|---|---|
| 1 | 10.1918 | 0.7340 | 33 |
| 50 | 0.9846 | 0.7739 | 18 |
| 100 | 0.4245 | 0.8343 | 18 |
| 150 | 0.2983 | 0.8452 | 18 |
| 200 | 0.2461 | 0.8476 | 18 |
| 250 | 0.2175 | 0.8495 | 24 |
| 300 | 0.2005 | 0.8502 | 24 |

Solução proposta (pistas ativas entre colchetes):

```
 4  4 | 1 [2]
[1] 2 | 1  4 
------+------
 4  1 |[3] 1 
 2  1 |[4] 1 
```

Violações: **24** (R2: 8, R3: 8, R4: 8).

Heurística degree reseta: **(2,1)=1**.

### Iteração 1 do MaxSAT

Tabuleiro enviado ao solver: `...2/..../..3./..4.`

Trace do LTN:

| iteração | perda | SatAgg(R1–R4) | violações (argmax) |
|---|---|---|---|
| 1 | 7.7439 | 0.7342 | 38 |
| 50 | 0.8064 | 0.7657 | 24 |
| 100 | 0.3874 | 0.8078 | 18 |
| 150 | 0.2521 | 0.8560 | 14 |
| 200 | 0.1907 | 0.8799 | 12 |
| 250 | 0.1642 | 0.8864 | 12 |
| 300 | 0.1514 | 0.8870 | 12 |

Solução proposta (pistas ativas entre colchetes):

```
 3  1 | 2 [2]
 2  2 | 1  3 
------+------
 1  4 |[3] 2 
 2  3 |[4] 1 
```

Violações: **12** (R2: 4, R3: 4, R4: 4).

Heurística degree reseta: **(1,4)=2**.

### Iteração 2 do MaxSAT

Tabuleiro enviado ao solver: `..../..../..3./..4.`

Trace do LTN:

| iteração | perda | SatAgg(R1–R4) | violações (argmax) |
|---|---|---|---|
| 1 | 5.3066 | 0.7342 | 40 |
| 50 | 0.6244 | 0.7622 | 16 |
| 100 | 0.3126 | 0.8189 | 8 |
| 150 | 0.1798 | 0.8928 | 6 |
| 200 | 0.1349 | 0.9122 | 6 |
| 250 | 0.1198 | 0.9138 | 6 |
| 300 | 0.1108 | 0.9146 | 6 |

Solução proposta (pistas ativas entre colchetes):

```
 1  2 | 2  3 
 2  3 | 1  4 
------+------
 2  4 |[3] 1 
 3  1 |[4] 2 
```

Violações: **6** (R2: 2, R3: 2, R4: 2).

Nenhuma pista ativa nas cláusulas violadas: re-invoca o solver com outra semente.

### Iteração 3 do MaxSAT

Tabuleiro enviado ao solver: `..../..../..3./..4.`

Trace do LTN:

| iteração | perda | SatAgg(R1–R4) | violações (argmax) |
|---|---|---|---|
| 1 | 5.2421 | 0.7339 | 35 |
| 50 | 0.6181 | 0.7623 | 20 |
| 100 | 0.3041 | 0.8256 | 0 |

Solução proposta (pistas ativas entre colchetes):

```
 3  2 | 1  4 
 1  4 | 2  3 
------+------
 4  1 |[3] 2 
 2  3 |[4] 1 
```

Violações: **0** (nenhuma).

### Resultado

- Resolvido: **sim** em 3 iteração(ões) do MaxSAT, 4 chamada(s) ao solver, 17.67 s.
- Pistas relaxadas (reparos): **2** ['(2,1)', '(1,4)']; ótimo = 1.

**Solução final:**

```
 3  2 | 1  4 
 1  4 | 2  3 
------+------
 4  1 | 3  2 
 2  3 | 4  1 
```

## Caso 4: o mesmo tabuleiro com LTN + greedy

Mesmo tabuleiro do caso 3. O greedy testa cada pista candidata re-invocando o solver e escolhe a que deixa menos violações.

Solver: **LTN**, heurística: **greedy**, semente 0. Soluções do tabuleiro original: 0; ótimo MaxSAT: relaxar 1 pista(s).

**Tabuleiro inicial** (pistas entre colchetes):

```
 .  . | . [2]
[1] . | .  . 
------+------
 .  . |[3] . 
 .  . |[4] . 
```

### Iteração 0 do MaxSAT

Tabuleiro enviado ao solver: `...2/1.../..3./..4.`

Trace do LTN:

| iteração | perda | SatAgg(R1–R4) | violações (argmax) |
|---|---|---|---|
| 1 | 10.1918 | 0.7340 | 33 |
| 50 | 0.9846 | 0.7739 | 18 |
| 100 | 0.4245 | 0.8343 | 18 |
| 150 | 0.2983 | 0.8452 | 18 |
| 200 | 0.2461 | 0.8476 | 18 |
| 250 | 0.2175 | 0.8495 | 24 |
| 300 | 0.2005 | 0.8502 | 24 |

Solução proposta (pistas ativas entre colchetes):

```
 4  4 | 1 [2]
[1] 2 | 1  4 
------+------
 4  1 |[3] 1 
 2  1 |[4] 1 
```

Violações: **24** (R2: 8, R3: 8, R4: 8).

Heurística greedy reseta: **(1,4)=2**.

### Iteração 1 do MaxSAT

Tabuleiro enviado ao solver: `..../1.../..3./..4.`

Trace do LTN:

| iteração | perda | SatAgg(R1–R4) | violações (argmax) |
|---|---|---|---|
| 1 | 7.8033 | 0.7342 | 43 |
| 50 | 0.8082 | 0.7694 | 14 |
| 100 | 0.3475 | 0.8490 | 0 |

Solução proposta (pistas ativas entre colchetes):

```
 2  3 | 1  4 
[1] 4 | 2  3 
------+------
 4  1 |[3] 2 
 3  2 |[4] 1 
```

Violações: **0** (nenhuma).

### Resultado

- Resolvido: **sim** em 1 iteração(ões) do MaxSAT, 5 chamada(s) ao solver, 16.32 s.
- Pistas relaxadas (reparos): **1** ['(1,4)']; ótimo = 1.

**Solução final:**

```
 2  3 | 1  4 
 1  4 | 2  3 
------+------
 4  1 | 3  2 
 3  2 | 4  1 
```

## Geração a partir do tabuleiro vazio (LBM generativo)

LBM com 30 sementes sobre o tabuleiro vazio (só R1–R4, nenhuma pista): **30/30 amostras são grades válidas**, **28 distintas** (o 4x4 tem 288 grades válidas no total).

Primeiras amostras:

```
 4  2 | 3  1 
 3  1 | 4  2 
------+------
 1  3 | 2  4 
 2  4 | 1  3 
```

```
 2  1 | 3  4 
 3  4 | 2  1 
------+------
 4  2 | 1  3 
 1  3 | 4  2 
```

```
 4  3 | 1  2 
 1  2 | 3  4 
------+------
 3  4 | 2  1 
 2  1 | 4  3 
```

```
 4  1 | 3  2 
 3  2 | 1  4 
------+------
 2  3 | 4  1 
 1  4 | 2  3 
```

Para comparar, o LTN com 5 sementes no tabuleiro vazio produziu 4/5 grades válidas, 4 distintas.
