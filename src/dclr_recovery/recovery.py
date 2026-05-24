"""Predecessor enumeration and transcript-pruned recovery."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from cryptography.exceptions import InvalidTag

from .ratchet import derive_key, logistic_step
from .field import P, mod_inv, mod_sqrt_p_5_mod_8
from .transcript import TranscriptEntry, verify_frame


class RecoveryError(RuntimeError):
    """Raised when transcript pruning cannot identify a unique predecessor."""


@dataclass(frozen=True)
class RecoveryStats:
    steps: int
    false_branch_count: int
    aead_tag_collision_count: int


@dataclass(frozen=True)
class RecoveryResult:
    states: list[int]
    stats: RecoveryStats


def predecessor_candidates(y: int, lam: int) -> tuple[int, ...]:
    """Return all x such that lambda * x * (1 - x) == y mod P."""
    lam %= P
    if lam == 0:
        raise ValueError("lambda must be nonzero in F_p")

    delta = (1 - 4 * mod_inv(lam) * (y % P)) % P
    try:
        sqrt_delta = mod_sqrt_p_5_mod_8(delta)
    except ValueError:
        return ()

    inv_two = (P + 1) // 2
    candidates = {((1 + root) * inv_two) % P for root in sqrt_delta}
    verified = sorted(x for x in candidates if logistic_step(x, lam) == y % P)
    return tuple(verified)


def recover_history(
    x_n: int,
    lam: int,
    transcripts: Sequence[TranscriptEntry],
    depth: int | None = None,
    *,
    return_stats: bool = False,
) -> list[int] | RecoveryResult:
    """Recover x_{n-1}, ..., x_{n-k} from x_n and T_{n-1}, ..., T_{n-k}."""
    if depth is None:
        depth = len(transcripts)
    if depth < 0:
        raise ValueError("depth must be nonnegative")
    if depth > len(transcripts):
        raise ValueError("depth exceeds number of transcript entries")

    current = x_n % P
    recovered: list[int] = []
    false_branches = 0
    tag_collisions = 0

    for entry in transcripts[:depth]:
        valid: list[int] = []
        for candidate in predecessor_candidates(current, lam):
            key = derive_key(candidate, entry.ctx_i)
            try:
                verify_frame(key, entry)
                valid.append(candidate)
            except InvalidTag:
                false_branches += 1

        if len(valid) == 0:
            raise RecoveryError("no predecessor candidate matches transcript tag")
        if len(valid) > 1:
            tag_collisions += len(valid) - 1
            raise RecoveryError("multiple predecessor candidates match transcript tag")

        current = valid[0]
        recovered.append(current)

    stats = RecoveryStats(
        steps=depth,
        false_branch_count=false_branches,
        aead_tag_collision_count=tag_collisions,
    )
    if return_stats:
        return RecoveryResult(states=recovered, stats=stats)
    return recovered
