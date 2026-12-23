# FaceSynth verification run

> **STUB ONLY — NOT FOR ACCURACY REPORTING.** This run uses deterministic stub colour images and StubEmbedder to exercise the pipeline and KC-1 mechanics. Do not cite these numbers as face-recognition accuracy.

## Run

| field | value |
|---|---|
| run_id | `stub-demo` |
| created_at | 2026-12-23T14:19:04Z |
| git_commit | 162d9e7 |
| dataset | `stub-mini-v1` |
| model | `stub` (48-d) |
| protocol | verification |

## Calibration (calibration identities only)

| field | value |
|---|---|
| calibration identities / pairs | 4 / 12 genuine, 54 impostor |
| target FAR | 0.2000 |
| achieved FAR at tau | 0.1852 |
| FRR at tau | 0.0000 |
| tau / tau_lo / delta | 0.8864 / 0.8864 / 0.0000 |
| auto FAR / auto FRR (review excluded) | 0.0000 / 0.0000 |
| review rate | 0.0000 (budget 0.1000) |
| constraint met | True |

## Test (thresholds frozen from calibration)

| metric | value |
|---|---|
| test identities | 2 |
| genuine / impostor pairs | 6 / 9 |
| FAR at tau | 0.0000 |
| FRR at tau | 0.0000 |
| accuracy at tau | 1.0000 |
| AUC | 1.0000 |
| EER (approx.) | 0.0000 |
| TAR@FAR=1% | 1.0000 (FAR 0.0000) |
| TAR@FAR=10% | 1.0000 (FAR 0.0000) |
| 95% CI for FAR (identity bootstrap) | [0.0000, 0.0000] |
| 95% CI for FRR (identity bootstrap) | [0.0000, 0.0000] |

## Gray zone and errors on test

| item | value |
|---|---|
| accepted genuine | 6 |
| rejected genuine (FR) | 0 |
| genuine in review | 0 |
| accepted impostor (FA) | 0 |
| rejected impostor | 9 |
| impostor in review | 0 |
| review rate | 0.0000 |
| auto FAR / auto FRR | 0.0000 / 0.0000 |

## Ethnicity slices (frozen threshold tau)

| slice | genuine pairs | FRR@tau | impostor pairs | FAR@tau | AUC | TAR@FAR=1% |
|---|---|---|---|---|---|---|
| all | 6 | 0.0000 | 9 | 0.0000 | 1.0000 | 1.0000 |
| asian | 0 | - | 0 | - | - | - |
| non_asian | 0 | - | 0 | - | - | - |
| unspecified | 6 | 0.0000 | 9 | 0.0000 | 1.0000 | 1.0000 |

## Identification 1:N (frozen tau, margin=0.0500)

| item | value |
|---|---|
| gallery identities | 6 |
| known probes / unknown probes | 4 / 0 |
| closed-set Rank-1 / Rank-5 | 1.0000 / 1.0000 |
| known identification rate | 0.0000 |
| known misidentification rate | 0.0000 |
| known review / not identified | 4 / 0 |
| unknown false-identify rate | - |
| unknown review / not identified | 0 / 0 |

Artifacts: `run.json`, `calibration.json`, `metrics.json`, `pairs.csv`, `errors.json`, `slices.json`, `identification.json`, embeddings.
