from __future__ import annotations

from dataclasses import replace
import random

import pytest

from dclr_recovery.ratchet import derive_key, generate_chain, random_nonzero_field_element
from dclr_recovery.recovery import RecoveryError, recover_history
from dclr_recovery.transcript import TranscriptEntry, encrypt_frame


def _rng_bytes(rng: random.Random, nbytes: int) -> bytes:
    return rng.getrandbits(nbytes * 8).to_bytes(nbytes, "big")


def _instance(depth: int, seed: int) -> tuple[list[int], int, list[TranscriptEntry]]:
    rng = random.Random(seed)
    lam = random_nonzero_field_element(rng)
    x0 = random_nonzero_field_element(rng)
    states = generate_chain(x0, lam, depth)
    forward_entries: list[TranscriptEntry] = []

    for i, state in enumerate(states[:-1]):
        ctx = b"test-ctx|" + i.to_bytes(8, "big")
        ad = b"test-ad|" + i.to_bytes(8, "big")
        key = derive_key(state, ctx)
        forward_entries.append(
            encrypt_frame(
                key,
                b"test plaintext|" + i.to_bytes(8, "big"),
                ad,
                ctx_i=ctx,
                nonce=_rng_bytes(rng, 12),
            )
        )

    return states, lam, list(reversed(forward_entries))


def test_recovery_works_for_k_10() -> None:
    states, lam, transcripts = _instance(10, 10)
    recovered = recover_history(states[-1], lam, transcripts, 10)
    assert recovered == list(reversed(states[:-1]))


def test_recovery_works_for_k_100() -> None:
    states, lam, transcripts = _instance(100, 100)
    recovered = recover_history(states[-1], lam, transcripts, 100)
    assert recovered == list(reversed(states[:-1]))


def test_wrong_transcript_fails() -> None:
    states, lam, transcripts = _instance(10, 11)
    bad_tag = bytes([transcripts[0].tag[0] ^ 1]) + transcripts[0].tag[1:]
    corrupted = [replace(transcripts[0], tag=bad_tag), *transcripts[1:]]
    with pytest.raises(RecoveryError):
        recover_history(states[-1], lam, corrupted, 10)


def test_random_trials_recover_100_percent() -> None:
    for seed in range(20):
        states, lam, transcripts = _instance(32, seed)
        recovered = recover_history(states[-1], lam, transcripts, 32)
        assert recovered == list(reversed(states[:-1]))
