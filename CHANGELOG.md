# Changelog

All notable changes to this project are recorded here.
Format follows Keep a Changelog; versions follow the milestone tags in the task book.

## [Unreleased]

### Added
- Repository skeleton: package layout, CLI, stub dataset/embedder, tests, CI workflow, configs.
- KC-1 domain layer: identity-level split with overlap assertion, FAR-constrained threshold
  selection, gray-zone selection, identity-cluster bootstrap, verification/identification
  decision rules, score metrics.
- Stub verification pipeline writing `run.json`, `calibration.json`, `metrics.json`,
  `pairs.csv`, `errors.json`, `report.md` (stub-only, not for accuracy reporting).
- Skeleton FastAPI app with `/health` and `/api/v1/meta`.

## [0.2.0] - 2026-12-23

### Added
- Asian face data support: dataset registry (`dataset/registry.py`) with SynthFaces
  (synthetic Asian primary), DigiFace-1M, RFW, CASIA-FaceV5, CASIA-WebFace, Asian-Celeb,
  FairFace and SynthPar-Zero; licence, scale, preset and ethnicity metadata per source.
- Dataset importers (`dataset/builders.py`): SynthFaces tar shards (`labels.jsonl` or tar
  JSON fallback), generic identity-folder datasets and RFW group layout; deterministic
  identity sampling, ethnicity normalisation, real-face opt-in gate.
- ArcFace R50 ONNX embedder (`ml/arcface.py`), preprocessing/crop (`ml/preprocess.py`),
  soft quality flags (`ml/quality.py`), embedder factory (`ml/factory.py`) and
  `scripts/fetch_models.py` (downloads buffalo_l + writes `models.lock.json`).
- Evaluation v2: ethnicity slices (`eval/slices.py`), open-set 1:N evaluation
  (`eval/identification.py`), deterministic impostor-pair cap (`eval/pairs.py`),
  embeddings artifact, `slices.json`, `identification.json`, numpy-vectorised scoring.
- Review storage (`store/reviews.py`, SQLite) and complete API (`api/app.py`): runs,
  images, error gallery, verify, identify, reviews, identification detail.
- Vue web UI: evaluation overview with Asian slice table, compare/identify view with
  score gauge, misjudgement gallery with review actions, review log.
- CLI: `datasets`, `import`, `serve`; `eval` gains `--model`, `--model-path`,
  `--data-root`, `--margin`, `--max-impostor-pairs`, `--skip-slices`,
  `--skip-identification`, model-aware `--target-far` default.
- Tests: 108 passing (registry, preprocess, slices, identification, pair sampling,
  importers with tar/RFW/CASIA fixtures, API endpoints, end-to-end imported Asian run).

### Changed
- Stub demo run now also writes `slices.json`, `identification.json`, `embeddings.npy`;
  `run.json` records `data_root` and `manifest_path`.
- API `/api/v1/meta` reports stage `initial` and the implemented endpoint list.
- Dependencies: Pillow + NumPy as core; `ml` extra is onnxruntime + OpenCV 4.x headless.

### Notes
- SynthFaces / RFW / CASIA downloads and ArcFace weights are not executed in this
  environment (network restricted); all real-data numbers remain to be measured.

## [0.1.0] - 2026-12-23
- Initial skeleton (M1 baseline, development started after the task-book window).
