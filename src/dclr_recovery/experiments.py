"""Benchmark helpers for Algorithm A recovery."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
import random
import statistics
import time

from .ratchet import derive_key, generate_chain, random_nonzero_field_element
from .recovery import RecoveryError, RecoveryResult, recover_history
from .transcript import TranscriptEntry, encrypt_frame


@dataclass(frozen=True)
class TrialResult:
    success: bool
    elapsed_s: float
    recovered_states: int
    false_branch_count: int
    aead_tag_collision_count: int


def _rng_bytes(rng: random.Random, nbytes: int) -> bytes:
    return rng.getrandbits(nbytes * 8).to_bytes(nbytes, "big")


def _make_transcripts(states: list[int], rng: random.Random) -> list[TranscriptEntry]:
    forward_entries: list[TranscriptEntry] = []
    for i, state in enumerate(states[:-1]):
        ctx = b"dclr-key-context|" + i.to_bytes(8, "big")
        ad = b"dclr-transcript|" + i.to_bytes(8, "big")
        plaintext = b"toy frame|" + i.to_bytes(8, "big")
        key = derive_key(state, ctx)
        forward_entries.append(
            encrypt_frame(
                key,
                plaintext,
                ad,
                ctx_i=ctx,
                nonce=_rng_bytes(rng, 12),
            )
        )
    return list(reversed(forward_entries))


def run_trial(depth: int, rng: random.Random) -> TrialResult:
    lam = random_nonzero_field_element(rng)
    seed = random_nonzero_field_element(rng)
    states = generate_chain(seed, lam, depth)
    transcripts = _make_transcripts(states, rng)

    start = time.perf_counter()
    try:
        result = recover_history(
            states[-1], lam, transcripts, depth, return_stats=True
        )
    except RecoveryError:
        return TrialResult(False, time.perf_counter() - start, 0, 0, 0)

    elapsed = time.perf_counter() - start
    assert isinstance(result, RecoveryResult)
    expected = list(reversed(states[:-1]))
    success = result.states == expected
    return TrialResult(
        success=success,
        elapsed_s=elapsed,
        recovered_states=len(result.states) if success else 0,
        false_branch_count=result.stats.false_branch_count,
        aead_tag_collision_count=result.stats.aead_tag_collision_count,
    )


def run_trials(depth: int, trials: int, seed: int | None = None) -> dict[str, int | float]:
    """Run deterministic trials when seed is supplied."""
    if depth <= 0:
        raise ValueError("depth must be positive")
    if trials <= 0:
        raise ValueError("trials must be positive")

    rng = random.Random(seed)
    results = [run_trial(depth, rng) for _ in range(trials)]
    elapsed = [result.elapsed_s for result in results]
    successes = sum(1 for result in results if result.success)
    recovered = sum(result.recovered_states for result in results)
    false_branches = sum(result.false_branch_count for result in results)
    tag_collisions = sum(result.aead_tag_collision_count for result in results)

    return {
        "depth": depth,
        "trials": trials,
        "mean_time_s": statistics.fmean(elapsed),
        "median_time_s": statistics.median(elapsed),
        "success_rate": successes / trials,
        "states_recovered_percent": 100.0 * recovered / (depth * trials),
        "false_branch_count": false_branches,
        "aead_tag_collision_count": tag_collisions,
    }


def export_csv(rows: list[dict[str, int | float]], out: str | Path) -> None:
    path = Path(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "depth",
        "trials",
        "mean_time_s",
        "median_time_s",
        "success_rate",
        "states_recovered_percent",
        "false_branch_count",
        "aead_tag_collision_count",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
