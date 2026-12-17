# Análise Crítica — Trabalho 3

**Aluno:** Paulo Ricardo Lima de Souza (entrega individual; todas as seções são minhas)
**Repositório:** https://github.com/revzera/fia-trabalho3-sudoku

Todos os números abaixo saem de `results/results.csv` (720 execuções: 30
tabuleiros × 8 métodos × 3 sementes) e de `docs/traces.md`. As tabelas
completas estão em [`results/tabelas.md`](../results/tabelas.md) e são
regeneradas com `python -m sudoku.analysis`.

## 1. Contexto e abordagens

O Sudoku é um problema de raciocínio porque a solução decorre de regras. As
64 proposições x[r,c,k] e as cláusulas R1–R5 descrevem o tabuleiro, e
resolver é achar um modelo dessa KB. Uma busca cega teria 4^12 tabuleiros
para testar num 4×4 com 4 pistas. Já cada pista, combinada com as regras,
elimina candidatos em linha, coluna e bloco, e é isso que os três mecanismos
exploram de formas diferentes.

- **LTN** troca o verdadeiro/falso por graus em [0,1], transforma R1–R4 em
  fórmulas fuzzy e ajusta os 64 graus por gradiente até a KB ficar
  satisfeita. Raciocinar é otimizar uma função diferenciável.
- **LBM** dá a cada configuração binária uma energia proporcional ao número
  de cláusulas violadas. A distribuição p(x) ∝ exp(−E(x)) põe quase toda a
  massa nas soluções, e o simulated annealing amostra dela. Raciocinar é
  amostrar.
- **MaxSAT** trata R1–R4 como cláusulas *hard* e as pistas como *soft*.
  Quando o solver devolve uma solução que viola a KB, ele olha quais
  cláusulas falharam e decide quais pistas relaxar antes de chamar o solver
  de novo.

O LBM é **generativo** porque não aprende "a resposta" de um tabuleiro: ele
define uma distribuição sobre todas as configurações. Sem nenhuma pista, a
distribuição continua lá, e amostrar dela produz grades novas (seção 3.2,
pergunta 10).

### Decisões de implementação que afetam os resultados

1. **KB.** As 448 cláusulas do enunciado contêm 64 duplicatas: um par de
   células do mesmo bloco que também estão na mesma linha (ou coluna) gera
   em R4 a mesma cláusula binária de R2 (R3). São 384 cláusulas distintas
   mais as pistas. Mantive as 448, como pede o enunciado, e por isso a regra
   de cada cláusula é registrada pela posição na KB. O MiniSat concorda com
   a enumeração exata das 288 grades nos 30 tabuleiros
   (`python -m sudoku.validate_kb`).
2. **LTN.** O template indica o pacote `ltn`, que é a versão TensorFlow. Usei
   o `LTNtorch`. Com o ∃ por média-p, **nenhum** tabuleiro era resolvido
   (0/8 numa varredura de 8 configurações, com p = 2, 6 e 10). O motivo é que,
   numa célula one-hot, a média-p de (1,0,0,0) vale (1/4)^(1/p), menor que 1
   para qualquer p: 0,50 com p = 2 (o padrão do LTNtorch) e 0,79 com p = 6.
   A própria solução correta não era o ótimo. Troquei o ∃ pela soma
   probabilística 1 − ∏(1 − xᵢ), que vale 1 nesse caso. Com o resto padrão
   (∀ = média-p do erro com p = 2, produto, Reichenbach) e inicialização
   pequena (desvio 0,01), passou a resolver 8/8 em até 90 iterações.
3. **LBM.** Estados binários; as pistas ficam fixas (condicionamento na
   evidência). Com λ = 10 e τ inicial 5 (padrões do template), o SA resolvia
   só 7/20 execuções. A temperatura tem de ser comparável a λ: τ de 10 a 0,5
   resolveu 20/20.
4. **MaxSAT.** Só pistas ainda ativas são candidatas a reset, porque
   resetar uma célula vazia não muda nada. Se nenhuma pista aparece nas
   cláusulas violadas (o solver só não convergiu), o laço chama o solver de
   novo com outra semente. O **greedy** testa cada candidata resetando-a e
   chamando o solver (lookahead de um passo). Contar violações só na
   solução atual daria exatamente o grau, ou seja, o mesmo que o degree.

## 2. Resultados

"Resolvido" = grade válida (R1–R4) que respeita as pistas mantidas. Os
tabuleiros fáceis têm solução única com 4–6 pistas. Os médios têm solução
única com 4 pistas, exceto um do exemplo do professor, que não tem solução.
Os difíceis são 9 tabuleiros **sem solução** (basta relaxar 1 pista) e 1 com
2 soluções. A tabela usa a semente 0, e a taxa considera as 3 sementes. "Pistas
originais" é a fração das execuções cuja grade também bate com todas as
pistas do enunciado. Ela é menor que a taxa quando o MaxSAT relaxou uma
pista. "Iterações" conta épocas do Adam no LTN, passos de SA no LBM
(somando os reinícios) e iterações do laço de reparo no MaxSAT.

### 2.1 Tabuleiros fáceis (10)

| Método | Resolvidos | Taxa (3 sem.) | Pistas originais | Tempo (s) | Iterações | Violações residuais | Reparos |
|---|---|---|---|---|---|---|---|
| LTN | 9/10 | 93% | 93% | 2,19 | 66 épocas | 0,67 | 0 |
| LBM | 10/10 | 100% | 100% | 0,11 | 1 223 passos | 0,00 | 0 |
| LTN + MaxSAT(degree) | 10/10 | 100% | 93% | 2,81 | 0,10 | 0,00 | 0,07 |
| LBM + MaxSAT(degree) | 10/10 | 100% | 100% | 0,10 | 0,00 | 0,00 | 0,00 |

### 2.2 Tabuleiros médios (10)

| Método | Resolvidos | Taxa (3 sem.) | Pistas originais | Tempo (s) | Iterações | Violações residuais | Reparos |
|---|---|---|---|---|---|---|---|
| LTN | 9/10 | 90% | 90% | 2,60 | 82 épocas | 1,20 | 0 |
| LBM | 9/10 | 90% | 90% | 0,97 | 14 032 passos | 0,80 | 0 |
| LTN + MaxSAT(degree) | 10/10 | 100% | 90% | 3,73 | 0,20 | 0,00 | 0,20 |
| LBM + MaxSAT(degree) | 10/10 | 100% | 90% | 1,01 | 0,10 | 0,00 | 0,10 |

### 2.3 Tabuleiros difíceis (10)

| Método | Resolvidos | Taxa (3 sem.) | Pistas originais | Tempo (s) | Iterações | Violações residuais | Reparos |
|---|---|---|---|---|---|---|---|
| LTN | 1/10 | 10% | 10% | 10,36 | 278 épocas | 8,80 | 0 |
| LBM | 1/10 | 10% | 10% | 4,24 | 54 091 passos | 5,27 | 0 |
| LTN + MaxSAT(degree) | 10/10 | 100% | 10% | 17,75 | 1,23 | 0,00 | 1,20 |
| LBM + MaxSAT(degree) | 10/10 | 100% | 10% | 4,40 | 0,90 | 0,00 | 0,90 |

Sozinhos, LTN e LBM só resolvem o tabuleiro difícil que tem solução. Os
outros 9 são impossíveis, e nenhum método que respeite todas as pistas
consegue resolvê-los. Quando resolvem, o LTN converge em 49 a 80 épocas em
média (máximo 90) e o LBM em 905 a 8 924 passos de SA (mediana de 656 a
1 734). Quando falham, os dois esgotam o orçamento: 300 épocas e 60 000
passos.

### 2.4 Heurísticas do MaxSAT

Médias nos 10 tabuleiros sem solução × 3 sementes. O ótimo, calculado por
enumeração, é relaxar 1 pista em todos.

| Heurística | Nº médio de reparos (LTN / LBM) | Reparo ótimo (LTN / LBM) | Chamadas ao solver (LTN / LBM) | Tempo médio (s) (LTN / LBM) |
|---|---|---|---|---|
| degree | 1,40 / 1,00 | 70% / 100% | 2,43 / 2,00 | 19,6 / 4,8 |
| random | 1,60 / 1,10 | 63% / 90% | 2,67 / 2,10 | 21,7 / 5,3 |
| greedy | 1,37 / 1,00 | 73% / 100% | 3,50 / 3,37 | 26,7 / 6,8 |

Os tempos absolutos foram medidos com 12 processos em paralelo (1 thread
cada). Isolados, os casos rodam mais rápido (o caso D da seção 4 leva
0,52 s sozinho). As comparações entre métodos valem, porque todos rodaram nas
mesmas condições.

## 3. Discussão

### 3.1 Comparação direta LTN × LBM

**1. Solução idêntica?** Na semente 0, LTN e LBM chegaram ao mesmo tabuleiro
final em **18 de 30** tabuleiros. Nos 19 em que os dois resolveram, 18 são
idênticos, o que é esperado: quando a solução é única, dois métodos corretos
têm de coincidir. A exceção é o tabuleiro 21, que tem **2 soluções**: o LTN
achou uma e o LBM a outra (**12 células diferentes**), ambas válidas. Nos 11
casos restantes pelo menos um falhou, e as soluções diferem em 1 a 8 células:
cada método termina num mínimo local diferente. A tabela
"tabuleiro × células diferentes" completa está em `results/tabelas.md`
(seção Q1). Resumo:

| Células diferentes | Tabuleiros |
|---|---|
| 0 | 0–5, 7–9, 11–19 (18 tabuleiros) |
| 1–4 | 6 (4), 10 (3), 22 (4), 25 (1), 26 (2), 27 (4), 28 (4), 29 (2) |
| 6–8 | 20 (7), 23 (6), 24 (8) |
| 12 | 21 (2 soluções, ambas válidas) |

**2. Qual chegou primeiro?** O LBM, em **88 dos 90 pares** (mesmo tabuleiro,
mesma semente). A diferença depende da dificuldade. Nos fáceis o LTN foi
**20× mais lento** (2,19 s contra 0,11 s). Nos médios e difíceis a razão cai
para cerca de 2,5×, porque o LBM também gasta o orçamento inteiro (3
reinícios × 20 000 passos) quando o tabuleiro não tem solução. Considerando
só os casos resolvidos, o LBM leva 0,07 a 0,62 s e o LTN 1,63 a 1,93 s. Parte
da diferença é custo de implementação, não de raciocínio: cada iteração do
LTN reconstrói as fórmulas no LTNtorch (10–15 ms), enquanto o passo do SA só
recalcula as cerca de 16 cláusulas que contêm a variável trocada.

**3. Estabilidade.** Com 3 sementes:

| Método | Tabuleiros com solução variando | Var. tempo (s²) | Var. violações residuais |
|---|---|---|---|
| LTN | 8/30 | 0,59 | 4,37 |
| LBM | 10/30 | 0,27 | 1,78 |

Nos tabuleiros de solução única, as soluções só variam quando o método
falha. O LTN falhou no tabuleiro fácil 6 com as sementes 0 e 1 e resolveu
com a 2. O LBM resolveu todos em todas as sementes. A variação aparece
mesmo nos tabuleiros sem solução: o LBM termina num estado diferente em
9/10 difíceis, e o LTN em 7/10. O LBM varia mais *qual* tabuleiro devolve,
porque amostrar é aleatório por natureza. Já o LTN varia mais em *quantas*
violações sobram (variância 4,37 contra 1,78), porque a descida de
gradiente fica presa em mínimos de qualidade muito diferente. No tabuleiro
21, de 2 soluções, o LTN devolveu uma solução nas sementes 0 e 1 e a outra
na 2. O LBM devolveu sempre a mesma.

**4. Qualidade e concordância.** Quando os dois resolvem, as soluções são
igualmente válidas (0 violações; idênticas quando a solução é única).
Matriz de concordância nos 90 pares:

|  | LBM resolve | LBM falha |
|---|---|---|
| **LTN resolve** | 58 | 0 |
| **LTN falha** | 2 | 30 |

Os fracassos se aninham: **sempre que o LBM falha, o LTN também falha**, e
esses 30 casos são exatamente os tabuleiros sem solução. Os 2 casos
discordantes são o tabuleiro 6 (sementes 0 e 1), um tabuleiro com solução que
só o LBM resolveu.

**5. Padrão de erro.** Medi as cláusulas violadas em dois momentos: no
estado binário que o método produz (LTN: grau > 0,5; LBM: os bits) e no
tabuleiro decodificado, depois de escolher um valor por célula.

| Falhas | estado R1 | estado R2 | estado R3 | estado R4 | tabuleiro R2 | tabuleiro R3 | tabuleiro R4 |
|---|---|---|---|---|---|---|---|
| LTN (32) | 2,41 | 0,91 | 0,91 | 0,91 | 3,25 | 3,31 | 3,44 |
| LTN em tabuleiro com solução (2) | 4,00 | 0 | 0 | 0 | 3,00 | 4,00 | 3,00 |
| LBM (30) | 0,90 | 1,83 | 1,37 | 0,30 | 2,67 | 2,20 | 1,20 |

O **LTN falha em R1**. Quando não acha a solução, o estado fuzzy fica com
células indecisas, com dois valores acima de 0,5 ou nenhum. Nos dois casos
de tabuleiro com solução, *todas* as violações do estado eram de R1. O
argmax então escolhe um valor, e a indecisão vira conflito em linha, coluna
e bloco quase por igual (3,25 / 3,31 / 3,44): o ∀ com média-p espalha o erro
entre as regras em vez de concentrá-lo.

O **LBM falha em R2 e R3 e quase nunca em R4**. Minha primeira hipótese foi
a duplicação da KB: um conflito dentro de um bloco viola duas cláusulas
idênticas (a de R2 ou R3 e a de R4) e custaria 2λ, contra λ de um conflito
entre blocos. **Testei e a hipótese não se confirmou**
(`python -m sudoku.ablation_dedup`, 10 tabuleiros sem solução × 10
sementes). Com a KB original, 22% dos conflitos finais ficam dentro de um
bloco; sem as 64 duplicatas, 19%. Os dois valores ficam abaixo dos 43%
esperados ao acaso, então os conflitos do LBM ficam fora dos blocos por
outro motivo. Não testei o motivo. Minha suspeita é a forma como as pistas
foram trocadas nos tabuleiros impossíveis, que pode deixar o conflito
inevitável sempre numa linha ou coluna.

Isso revela a natureza de cada mecanismo. O gradiente do LTN distribui a
insatisfação de forma suave e falha por **indecisão**. O SA do LBM sempre
decide (o estado é binário) e falha por **conflito** entre células já
decididas.

### 3.2 Discussão geral

**6. Quando o LTN foi melhor?** Em nenhuma métrica agregada. Duas
qualidades, porém: a perda e o SatAgg medem *quanto* da KB está satisfeito,
o que dá um sinal contínuo de progresso (no Caso B, a satisfação sobe de
0,73 para 0,85 mesmo sem resolver). E nos tabuleiros com várias soluções
ele explorou as duas (tabuleiro 21). Num cenário de NeSy com dados, onde x
viria de uma rede que lê dígitos, só o LTN permite propagar o gradiente das
regras para essa rede.

**7. Quando o LBM foi melhor?** Em todos os tabuleiros com solução: 100% em
todas as sementes, de 3× (médios) a 15× (fáceis) mais rápido que o LTN nos casos resolvidos e nunca falhando onde o LTN
acertou. Num 4×4, com 64 variáveis, amostrar estados discretos de uma
energia exata é mais eficiente que otimizar uma relaxação contínua.

**8. Qual heurística do MaxSAT foi melhor?** O **degree**, pelo custo-
benefício. Com o LBM ele atinge o ótimo (1 pista) em 100% dos casos, com 2
chamadas ao solver. O **greedy** empata ou ganha um pouco (73% de ótimo com
o LTN, contra 70% do degree), mas faz uma chamada extra ao solver por pista
candidata (3,4–3,5 chamadas) e foi o mais lento. O **random** é o pior,
como esperado de um baseline: 1,60 reparos com o LTN e o único que errou
com o LBM (90%). O degree funciona porque a pista errada é a que mais
"briga" com as outras: ela está em mais cláusulas violadas, a mesma
intuição do *breakout* de Morris.

**9. Qual método se beneficia mais do MaxSAT?** Em taxa, os dois vão de
10% para 100% nos difíceis. Em qualidade do reparo, o **LBM** se beneficia
mais, porque o sinal que ele entrega é limpo: suas violações apontam para a
pista realmente conflitante. O LTN entrega soluções com muitas violações
espalhadas (24 no Caso B), o que confunde as heurísticas: elas resetam
pistas corretas (até 4 reparos num tabuleiro onde bastava 1). Há também
um efeito colateral. No tabuleiro 6, que tem solução, o LTN travou e o
MaxSAT relaxou uma pista **correta**. O resultado foi uma grade válida, mas
diferente da solução do tabuleiro (por isso "respeita todas as pistas" fica
em 93% nos fáceis). O MaxSAT não distingue "pistas inconsistentes" de
"solver que não convergiu".

**10. O LBM gerou soluções a partir do vazio?** Sim. Com 30 sementes no
tabuleiro vazio, **30/30 amostras foram grades válidas, 28 distintas**
(entre as 288 possíveis). O LTN, com 5 sementes, deu 4 válidas. Isso mostra
que a LBM não resolve um tabuleiro específico: ela representa a distribuição
de todos os Sudokus válidos, e as pistas apenas condicionam essa
distribuição. É o mesmo princípio do RBM como modelo generativo (slide 16),
com as regras no lugar dos pesos aprendidos.

**11. Limitações.**
- *LTN:* lento por iteração e sensível à semântica fuzzy (a troca de um
  único operador levou de 0% para 100%). Ele para assim que o argmax é
  válido, então o estado fuzzy raramente fica nítido: no caso 1, o SatAgg é
  só 0,76 com a solução correta já encontrada.
- *LBM:* depende da calibração de τ em relação a λ (7/20 com os padrões do
  template). Os movimentos de 1 bit criam barreiras: trocar o valor de uma
  célula exige passar por um estado que viola R1. O tempo gasto até desistir
  é fixo, mesmo quando o tabuleiro é impossível.
- *MaxSAT:* um reset por iteração, sem garantia de ótimo, e cego para a
  causa da falha (caso do tabuleiro 6). O greedy multiplica o custo pelo
  número de candidatas.
- *Experimento:* 4×4 é pequeno (288 grades), o benchmark tem 30 tabuleiros
  e 3 sementes, e as dificuldades foram definidas por mim, salvo os 6
  tabuleiros do professor.

## 4. Trace de resolução

Os traces completos, com todas as linhas de energia e satisfação, estão em
[`docs/traces.md`](traces.md) (`python -m sudoku.traces`). Abaixo, três
casos completos e resumidos. Tabuleiros escritos por linha, `.` = vazio.

### Caso A: LBM + MaxSAT(degree), tabuleiro sem solução (exemplo do professor, "medium")

Inicial: `...1 / 3... / .2.. / ..3.` (4 pistas, 0 soluções, ótimo = relaxar 1).

| Iteração MaxSAT | Trace do LBM (energia por passo do SA) | Solução proposta | Violações | Reset |
|---|---|---|---|---|
| 0 | 460 → 80 (2 500) → 60 (5 000) → 60 (20 000), 3 reinícios | `2341 / 3123 / 3214 / 1432` | 6 (R2: 2, R3: 2, R4: 2) | (2,1)=3 |
| 1 | 440 → 0 no passo 490 | `4321 / 2143 / 3214 / 1432` | 0 | — |

Final: `4321 / 2143 / 3214 / 1432`. **1 reparo** (o ótimo), 2 chamadas ao
LBM, 1,91 s. As 6 cláusulas violadas cercavam a pista (2,1), que o degree
apontou corretamente.

### Caso B: LTN + MaxSAT(degree), tabuleiro sem solução (exemplo do professor, "hard")

Inicial: `...2 / 1... / ..3. / ..4.` (0 soluções, ótimo = relaxar 1).

| Iteração MaxSAT | Trace do LTN (SatAgg por iteração) | Violações | Reset |
|---|---|---|---|
| 0 | 0,734 (1) → 0,834 (100) → 0,850 (300), sem convergir | 24 (R2: 8, R3: 8, R4: 8) | (2,1)=1 |
| 1 | 0,734 → 0,856 (150) → 0,887 (300) | 12 (4 / 4 / 4) | (1,4)=2 |
| 2 | 0,734 → 0,893 (150) → 0,915 (300) | 6, só em células livres | nenhum: re-invoca |
| 3 | 0,734 → 0,826 (100), argmax válido | 0 | — |

Final: `3214 / 1423 / 4132 / 2341`. **2 reparos** (o ótimo era 1), 4
chamadas ao LTN, 17,7 s. As 24 violações espalhadas não apontavam para a
pista errada, e o degree resetou primeiro uma pista correta. A iteração 2
mostra o outro modo de falha: sem pista envolvida, o laço só pode tentar de
novo.

### Caso C: LTN + MaxSAT(greedy), mesmo tabuleiro do caso B

Inicial: `...2 / 1... / ..3. / ..4.` (0 soluções, ótimo = relaxar 1).

| Iteração MaxSAT | Trace do LTN (SatAgg) | Violações | Reset |
|---|---|---|---|
| 0 | 0,734 → 0,850 (300), sem convergir | 24 | greedy testa as 4 pistas re-invocando o LTN e escolhe (1,4)=2 |
| 1 | (lookahead reaproveitado) 0,734 → 0,849 (100), argmax válido | 0 | — |

Final: `2314 / 1423 / 4132 / 3241`. **1 reparo** (o ótimo), 5 chamadas
ao LTN (1 + 4 de lookahead), 16,3 s. Com a mesma solução ruim da iteração 0,
o lookahead acerta de primeira uma das pistas conflitantes porque olha o
efeito do reset, e não a solução atual.

### Caso D (sem reparo): LTN no tabuleiro fácil `1... / ..4. / .3.. / ...2`

SatAgg 0,734 com 42 violações na iteração 1 → 0,756 e 0 violações na
iteração 30. MaxSAT: 0 iterações, 0 reparos. Final:
`1423 / 3241 / 2314 / 4132`, 0,52 s.

## 5. Referências consultadas

- Material da disciplina: Tran, Mota & d'Avila Garcez (2026), *Reasoning in
  Neurosymbolic AI: Logical Boltzmann Machines* (slides 7–19); `docs/teoria.md`
  e `docs/neurosymbolic_resumo.md` do template.
- Badreddine et al. (2022). Logic Tensor Networks. *Artificial Intelligence*, 303.
- LTNtorch: documentação e código-fonte dos operadores fuzzy
  (https://github.com/logictensornetworks/LTNtorch).
- Morris (1993), The Breakout Method; Selman, Kautz & Cohen (1994); Cai & Lei
  (2020), referências das heurísticas.
- python-sat (MiniSat 2.2) para validar a KB.
- Claude (Anthropic): assistente de IA usado no apoio à implementação e à revisão do texto.
