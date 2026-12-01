"""Bounded exact conjugation of signed Paulis in Q(sqrt(2)), no pruning."""


from dataclasses import dataclass


@dataclass(frozen=True)
class Propagation:
    terms: tuple
    denominator_power: int
    peak_terms: int
    work: int


class BudgetExceeded(RuntimeError): pass

