"""DCLR candidate state transition and key extraction."""

from __future__ import annotations

import hashlib
import random
import secrets

from .field import P, serialize_field_element


def random_nonzero_field_element(rng: random.Random | None = None) -> int:
    """Sample a nonzero element of F_p."""
    if rng is None:
        return secrets.randbelow(P - 1) + 1
    return rng.randrange(1, P)


def logistic_step(x: int, lam: int) -> int:
    """Compute lambda * x * (1 - x) mod P."""
    lam %= P
    if lam == 0:
        raise ValueError("lambda must be nonzero in F_p")
    x %= P
    return (lam * x * ((1 - x) % P)) % P


def generate_chain(seed: int, lam: int, depth: int) -> list[int]:
    """Generate x_0, ..., x_depth for the DCLR candidate map."""
    if depth < 0:
        raise ValueError("depth must be nonnegative")
    lam %= P
    if lam == 0:
        raise ValueError("lambda must be nonzero in F_p")

    states = [seed % P]
    for _ in range(depth):
        states.append(logistic_step(states[-1], lam))
    return states


def derive_key(x: int, ctx: bytes) -> bytes:
    """Derive a 32-byte message key as SHA256(serialize(x) || ctx)."""
    return hashlib.sha256(serialize_field_element(x) + ctx).digest()

