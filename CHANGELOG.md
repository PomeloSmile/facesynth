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

## [0.1.0] - 2026-12-23
- Initial skeleton (M1 baseline, development started after the task-book window).
