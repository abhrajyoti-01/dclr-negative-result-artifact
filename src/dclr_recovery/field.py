"""Finite-field helpers for F_p with p = 2^255 - 19."""

from __future__ import annotations

P = 2**255 - 19
FIELD_BYTES = 32


def mod_inv(a: int) -> int:
    """Return a^{-1} mod P."""
    a %= P
    if a == 0:
        raise ZeroDivisionError("zero has no inverse in F_p")
    return pow(a, -1, P)


def mod_sqrt_p_5_mod_8(a: int) -> tuple[int, ...]:
    """Return the square roots of a in F_p, or raise ValueError.

    For p = 2^255 - 19, p == 5 mod 8. The algorithm first computes
    a^((p+3)//8), then multiplies by sqrt(-1) when needed.
    """
    a %= P
    if a == 0:
        return (0,)

    candidate = pow(a, (P + 3) // 8, P)
    if (candidate * candidate - a) % P != 0:
        candidate = (candidate * pow(2, (P - 1) // 4, P)) % P

    if (candidate * candidate - a) % P != 0:
        raise ValueError("element is not a quadratic residue in F_p")

    other = (-candidate) % P
    if other == candidate:
        return (candidate,)
    return tuple(sorted((candidate, other)))


def serialize_field_element(x: int) -> bytes:
    """Serialize a canonical field element as 32-byte big-endian."""
    if not 0 <= x < P:
        raise ValueError("field element must be in canonical range 0 <= x < P")
    return x.to_bytes(FIELD_BYTES, "big")

