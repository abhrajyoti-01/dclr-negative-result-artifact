# Paper Artifact Notes

## Correspondence to Algorithm A

Algorithm A takes a later disclosed DCLR candidate state `x_n` and transcript entries
`T_{n-1}, ..., T_{n-k}`. The implementation is `recover_history` in
`src/dclr_recovery/recovery.py`.

For each backward step, `predecessor_candidates` solves

```text
lambda * x * (1 - x) = current_state mod p
```

by reducing it to the quadratic equation

```text
x^2 - x + lambda^{-1} * current_state = 0 mod p
```

and computing

```text
Delta = 1 - 4 * lambda^{-1} * current_state mod p
x = (1 +/- sqrt(Delta)) / 2 mod p
```

The square root routine is implemented directly for `p = 2^255 - 19`,
where `p == 5 mod 8`. Candidate predecessors are then tested against the
corresponding transcript entry using normal AES-GCM tag verification after
deriving

```text
key_i = SHA256(serialize(x_i) || ctx_i)
```

The recovered output order is `x_{n-1}, ..., x_{n-k}`.

## Experimental Parameters

- Field: `F_p`, `p = 2^255 - 19`
- Transition: `x_{i+1} = lambda * x_i * (1 - x_i) mod p`
- `lambda`: random nonzero field element
- State seed: random nonzero field element
- Extractor: SHA-256 over the canonical 32-byte state encoding and `ctx_i`
- Transcript AEAD: AES-256-GCM
- Transcript order for recovery: newest to oldest, `T_{n-1}, ..., T_{n-k}`
- Benchmark depths: `k = 10, 100, 1000`
- Default benchmark trials: `N = 1000`

## Reproducibility

Public repository:

```text
https://github.com/abhrajyoti-01/dclr-negative-result-artifact
```

Evaluated version tag:

```text
v0.1.0-artifact
```

All benchmark generation is deterministic when `--seed` is supplied:

```powershell
python scripts/run_benchmark.py --depth 10 100 1000 --trials 1000 --seed 1 --out results/benchmark.csv
```

For the longer paper-scale benchmark, use:

```powershell
python scripts/run_benchmark.py --depth 10 100 1000 --trials 10000 --seed 1 --out results/benchmark_10000.csv
```

The checked-in `results/benchmark_sample.csv` is produced by:

```powershell
python scripts/run_benchmark.py --depth 10 100 1000 --trials 3 --seed 1 --out results/benchmark_sample.csv
```

The benchmark reports mean runtime, median runtime, success rate, recovered
state percentage, false branch count, and AEAD tag collision count. The
expected AEAD tag collision count is zero.

## Citation

If this artifact is used, cite the accompanying paper:

```bibtex
@misc{dclr-negative-result,
  title  = {A Negative Result on Low-Degree Finite-Field Chaotic Maps for Forward-Secure Ratcheting},
  note   = {Research artifact},
  year   = {2026}
}
```

## Scope Statement

This artifact does not implement any real messaging protocol and makes no
claim about AES-GCM, HKDF, ML-KEM, Signal, or any deployed system. It shows
predecessor recovery for the DCLR candidate state transition because the
low-degree finite-field polynomial admits efficient algebraic predecessor
enumeration.
