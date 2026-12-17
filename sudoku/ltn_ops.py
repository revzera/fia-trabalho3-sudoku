"""Operadores LTN no estilo do enunciado, construídos sobre o LTNtorch.

O enunciado escreve as fórmulas como ``ltn.Exists(k, ...)``,
``ltn.And(...)``, ``ltn.eq(k1, k2)``. O LTNtorch (pacote ``LTNtorch``,
importado como ``ltn``) não expõe essas funções prontas: conectivos e
quantificadores são objetos que se instanciam com um operador fuzzy.
Este módulo faz essa instanciação uma vez, para que as regras R1–R4 em
``ltn_solver.py`` fiquem idênticas à notação do enunciado.

Semântica escolhida (padrão dos exemplos do LTNtorch, exceto o Exists):
  Not      -> 1 - a                    (NotStandard)
  And      -> a * b                    (produto)
  Implies  -> 1 - a + a*b              (Reichenbach)
  Forall   -> p-mean do erro, p = 2    (aproxima o mínimo)
  Exists   -> soma probabilística 1 - PROD(1 - a_i)  (disjunção fuzzy)
  SatAgg   -> p-mean do erro, p = 2

Por que não a p-mean no Exists (o agregador que o LTNtorch oferece para o
Exists, com p = 2 por padrão): numa célula one-hot (um valor 1, três 0) a
p-mean dá (1/4)^(1/p) < 1 (0,50 com p = 2; 0,79 com p = 6). A solução correta não seria o ótimo e o gradiente empurraria todos
os valores para "um pouco verdadeiros". A soma probabilística dá
exatamente 1 nesse caso.
"""
import ltn as _ltn
import torch

_fz = _ltn.fuzzy_ops

class AggregProbSum(_fz.AggregationOperator):
    """Agregação existencial 1 - PROD_i (1 - x_i) (t-conorma produto)."""

    def __call__(self, xs, dim=None, keepdim=False, mask=None):
        if mask is not None:
            xs = torch.where(~mask, 0.0, xs)   # excluídos não contam
        if dim is None:
            return 1.0 - torch.prod(1.0 - xs)
        dims = (dim,) if isinstance(dim, int) else tuple(dim)
        out = 1.0 - xs
        for d in sorted(dims, reverse=True):
            out = torch.prod(out, dim=d, keepdim=keepdim)
        return 1.0 - out


Not = _ltn.Connective(_fz.NotStandard())
And = _ltn.Connective(_fz.AndProd())
Or = _ltn.Connective(_fz.OrProbSum())
Implies = _ltn.Connective(_fz.ImpliesReichenbach())
Forall = _ltn.Quantifier(_fz.AggregPMeanError(p=2), quantifier="f")
Exists = _ltn.Quantifier(AggregProbSum(), quantifier="e")
_sat_agg = _fz.SatAgg(_fz.AggregPMeanError(p=2))

# igualdade entre índices: 1 se iguais, 0 se diferentes (predicado crisp)
eq = _ltn.Predicate(func=lambda a, b: (a == b).float())

Variable = _ltn.Variable
Predicate = _ltn.Predicate


def SatAgg(*formulas) -> torch.Tensor:
    """Satisfação agregada da KB (escalar em [0,1])."""
    return _sat_agg(*formulas)


def idx_var(label: str, n: int) -> "_ltn.Variable":
    """Variável LTN cujos indivíduos são os índices 0..n-1."""
    return _ltn.Variable(label, torch.arange(n), add_batch_dim=False)
