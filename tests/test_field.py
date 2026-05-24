from __future__ import annotations

import random

import pytest

from dclr_recovery.field import P, mod_inv, mod_sqrt_p_5_mod_8, serialize_field_element
from dclr_recovery.ratchet import logistic_step, random_nonzero_field_element
from dclr_recovery.recovery import predecessor_candidates


def test_inverse_correctness() -> None:
    values = [1, 2, 3, P - 1, 2**200 + 12345]
    for value in values:
        assert (value * mod_inv(value)) % P == 1


def test_inverse_rejects_zero() -> None:
    with pytest.raises(ZeroDivisionError):
        mod_inv(0)


def test_square_root_correctness() -> None:
    for value in [0, 1, 2, 123456789, P - 7]:
        residue = (value * value) % P
        roots = mod_sqrt_p_5_mod_8(residue)
        assert all((root * root) % P == residue for root in roots)
        assert value % P in roots


def test_square_root_rejects_non_residue() -> None:
    non_residue = next(
        value for value in range(2, 100) if pow(value, (P - 1) // 2, P) == P - 1
    )
    with pytest.raises(ValueError):
        mod_sqrt_p_5_mod_8(non_residue)


def test_serialize_field_element() -> None:
    encoded = serialize_field_element(42)
    assert len(encoded) == 32
    assert int.from_bytes(encoded, "big") == 42
    with pytest.raises(ValueError):
        serialize_field_element(P)


def test_logistic_predecessor_correctness() -> None:
    rng = random.Random(7)
    for _ in range(20):
        lam = random_nonzero_field_element(rng)
        x = rng.randrange(0, P)
        y = logistic_step(x, lam)
        candidates = predecessor_candidates(y, lam)
        assert x in candidates
        assert all(logistic_step(candidate, lam) == y for candidate in candidates)
