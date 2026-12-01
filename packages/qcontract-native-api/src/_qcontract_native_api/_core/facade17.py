"""Private typed contract helpers."""


from .contract_forms11 import spec,label_mask,Transition


def signed(p,n):
    """Admit only the current strict Pauli specification."""
    return spec(p,n)

