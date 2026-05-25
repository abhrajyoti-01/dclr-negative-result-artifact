# DCLR Negative Result Artifact

Prototype artifact for the paper:

> "A Negative Result on Low-Degree Finite-Field Chaotic Maps for Forward-Secure Ratcheting"

This repository contains a small predecessor-recovery prototype for the DCLR candidate construction studied in the paper. Given a later disclosed DCLR state `x_n` from the finite-field logistic map

```text
x_{i+1} = lambda * x_i * (1 - x_i) mod p
p = 2^255 - 19
```

the artifact recovers earlier states `x_{n-1}, ..., x_{n-k}` by enumerating modular square-root predecessors and pruning branches with AEAD transcript verification.

This is a toy research artifact for the DCLR candidate construction only.

## Artifact Version

Public repository:

```text
https://github.com/abhrajyoti-01/dclr-negative-result-artifact
```

Evaluated version tag:

```text
v0.1.0-artifact
```

## Security Scope

This code makes no claim about Signal, ML-KEM, HKDF, AES-GCM, ChaCha20-Poly1305, or any deployed messaging protocol. The demonstrated limitation is specific to using a fixed low-degree finite-field polynomial as the DCLR candidate state transition. Transcript pruning uses ordinary AEAD tag verification as a branch filter once a later DCLR candidate state is disclosed.

The artifact uses AES-256-GCM only to model authenticated transcript entries. The experiment does not evaluate AES-GCM security.

## Why DCLR is insecure

1. Failure of forward secrecy.
A secure messaging ratchet must prevent an attacker who compromises the current state from recovering past message keys. DCLR fails this requirement because its finite-field chaotic update is a low-degree algebraic map. Given a later state, an attacker can efficiently enumerate predecessor states by solving polynomial equations over the finite field. For the quadratic logistic map, this reduces to modular square-root extraction. Public authenticated transcripts then let the attacker prune false branches and recover the historical state path.

2. The obvious fixes collapse the design.
Using an extractor or hash only to derive message keys may improve key uniformity, but it does not make the state transition one-way. If the attacker recovers earlier states, they can simply rerun the same public extractor and obtain the same message keys. To actually restore forward secrecy, the hash/KDF must be placed inside the state update itself, for example x_{i+1} = H(f(x_i) || ctx_i). But then the security comes from the hash/KDF, not from the chaotic map, and the construction effectively becomes a conventional hash-based ratchet. That removes the original performance argument for DCLR.

## DCLR Recovery Setting

The recovery procedure is given:

- a later disclosed DCLR state `x_n`,
- the public finite-field parameter `p = 2^255 - 19`,
- the public nonzero map parameter `lambda in F_p`,
- transcript entries `T_{n-1}, ..., T_{n-k}` containing `nonce`, `ciphertext`, `associated_data`, `tag`, and `ctx_i`.

The earlier DCLR candidate states are not given. For each predecessor step, the recovery procedure solves

```text
lambda * x * (1 - x) = current_state mod p
```

using

```text
Delta = 1 - 4 * lambda^{-1} * current_state mod p
roots = (1 +/- sqrt(Delta)) / 2 mod p
```

and derives candidate message keys as

```text
key_i = SHA256(serialize(x_i) || ctx_i)
```

AEAD verification selects the transcript-consistent branch.

## Installation

Python 3.10 or newer is required.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

On Unix-like systems, activate the virtual environment with `source .venv/bin/activate`.

## Run Tests

```powershell
python -m pytest
```

Expected result:

```text
10 passed
```

The exact runtime depends on the machine because each predecessor step performs a modular square-root computation in `F_p`.

## Reproduce Benchmark

Default artifact benchmark over the requested depths:

```powershell
python scripts/run_benchmark.py --depth 10 100 1000 --trials 1000 --seed 1 --out results/benchmark.csv
```

Longer paper-scale benchmark:

```powershell
python scripts/run_benchmark.py --depth 10 100 1000 --trials 10000 --seed 1 --out results/benchmark_10000.csv
```

Short smoke benchmark:

```powershell
python scripts/run_benchmark.py --depth 10 100 1000 --trials 3 --seed 1 --out results/benchmark_sample.csv
```

The committed `results/benchmark_sample.csv` was produced by the smoke benchmark command above. It is included as a quick reproducibility check, not as a substitute for the longer benchmark run.

Expected output format:

```text
depth,trials,mean_time_s,median_time_s,success_rate,states_recovered_percent,false_branch_count,aead_tag_collision_count
10,1000,...
100,1000,...
1000,1000,...
```

The expected success rate is `1.0`, the expected recovered-state percentage is `100.0`, and the expected AEAD tag collision count is `0`.

## Repository Layout

```text
src/dclr_recovery/field.py        finite-field arithmetic and square roots
src/dclr_recovery/ratchet.py      DCLR state transition and key extraction
src/dclr_recovery/transcript.py   AES-GCM transcript entries
src/dclr_recovery/recovery.py     Algorithm A predecessor recovery
src/dclr_recovery/experiments.py  deterministic benchmark trials
tests/                         correctness and recovery tests
scripts/run_benchmark.py       benchmark CLI
ARTIFACT.md                    paper-to-code mapping
```
