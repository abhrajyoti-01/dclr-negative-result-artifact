"""Authenticated transcript frames for the toy DCLR artifact."""

from __future__ import annotations

from dataclasses import dataclass
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


TAG_BYTES = 16
NONCE_BYTES = 12


@dataclass(frozen=True)
class TranscriptEntry:
    """One authenticated transcript frame bound to a DCLR context."""

    ciphertext: bytes
    nonce: bytes
    associated_data: bytes
    tag: bytes
    ctx_i: bytes


def encrypt_frame(
    key: bytes,
    plaintext: bytes,
    associated_data: bytes,
    ctx_i: bytes = b"",
    nonce: bytes | None = None,
) -> TranscriptEntry:
    """Encrypt one AES-256-GCM frame and store tag separately."""
    if len(key) != 32:
        raise ValueError("AES-256-GCM requires a 32-byte key")
    nonce = os.urandom(NONCE_BYTES) if nonce is None else nonce
    if len(nonce) != NONCE_BYTES:
        raise ValueError("AES-GCM nonce must be 12 bytes")

    encrypted = AESGCM(key).encrypt(nonce, plaintext, associated_data)
    return TranscriptEntry(
        ciphertext=encrypted[:-TAG_BYTES],
        nonce=nonce,
        associated_data=associated_data,
        tag=encrypted[-TAG_BYTES:],
        ctx_i=ctx_i,
    )


def verify_frame(key: bytes, transcript_entry: TranscriptEntry) -> bytes:
    """Verify and decrypt an AES-256-GCM transcript frame."""
    if len(key) != 32:
        raise ValueError("AES-256-GCM requires a 32-byte key")
    try:
        return AESGCM(key).decrypt(
            transcript_entry.nonce,
            transcript_entry.ciphertext + transcript_entry.tag,
            transcript_entry.associated_data,
        )
    except InvalidTag:
        raise

