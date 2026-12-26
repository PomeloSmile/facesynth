# Changelog

All notable changes to this project are recorded here.
Format follows Keep a Changelog; versions follow the milestone tags in the task book.

## [Unreleased] - 2026-12-26

### Changed
- Cover aligned to `E:/ShiXun/deeplearn/实训报告模板.doc`: cloned the template's
  cover XML (`scripts/cover_template.xml`) — 华文行楷 36 pt for 校名/《大数据综合实训》/实训报告,
  宋体 16 pt with single underline for all field values, labels spaced as in the template,
  first-line indent 2057 twips (4.11 cm), 1.5 line spacing, document grid linePitch 312.
  The long title wraps and is hanging-aligned to the underline start; one trailing spacer
  paragraph was dropped so the cover still fits page 1 with the date at the template's y.

### Removed
- Duplicate report copy `docs/实训报告_基于深度学习的人脸识别系统_改版.docx`
  (byte-identical to the main docx; main file kept as the single canonical report).
- Second AI tool actually run: Claude Code CLI 2.1.346 read-only repo
evidence check (58.49 s; replaced VS Code + CodeBuddy which is not installed),
`evidence/ai-tool-comparison.md` + raw prompt/output in `evidence/ai-tool-comparison/`.
- Model-name UI screenshot: `evidence/screenshots/E4_workbuddy_model_name.png` (and
zoomed `E4_workbuddy_model_name_bar.png`) showing DeepSeek-V4.1-Flash in the model selector;
embedded in the report as figures 7-20 / 7-21 after figure 7-19, existing numbering unchanged
(report now 25 images, 21 tables, 5.62 MB).

### Added
- `pytest-cov` in dev dependencies and CI (`pytest --cov=facesynth --cov-report=term-missing`);
  local run: 137 passed, total coverage 85% (domain 93-98%, eval 85-97%, store 86%,
  ml/quality 97%, ml/arcface 24% covered by model-smoke) -> `evidence/coverage-v1.0.0.txt`.
- Negative/boundary suite execution: 42 cases (36 test functions) run separately,
  42 passed in 7.62 s -> `evidence/ai-test-review-run.txt`, `docs/ai-test-review.md`.
- Same-task model comparison: DeepSeek-V4.1-Flash (12.93 s, three points correct) vs
  local Ollama deepseek-r1:8b (91.34 s, eval_count 527, two conceptual errors) ->
  `evidence/ai-model-comparison.md` + raw prompt/answers in `evidence/ai-model-comparison/`.
- GitHub finalisation (2026-12-26): main pushed, v1.0.0 tag moved and pushed, PR #11
  author review submitted, #10 and #9 closed, M1-M4 closed with due dates, Release
  v1.0.0 published. GitHub Projects board blocked by token scope (`INSUFFICIENT_SCOPES`),
  mirrored by `docs/board.md`.
- Remote-tag replay log `evidence/replay-v1.0.0-remote.txt` (clone from GitHub v1.0.0).

### Changed
- Report and delivery docs updated with the sync state, coverage, 42-case run and
  model comparison; re-generated docx (23 images, 21 tables, no placeholders).

### Fixed
- Nothing code-related; docs previously listed "no coverage report" and "no cross-model
  comparison" as limitations, now resolved.

## [Unreleased] - 2026-12-26

### Added
- `pytest-cov` in dev dependencies and CI (`pytest --cov=facesynth --cov-report=term-missing`);
  local run: 137 passed, total coverage 85% (domain 93-98%, eval 85-97%, store 86%,
  ml/quality 97%, ml/arcface 24% covered by model-smoke) -> `evidence/coverage-v1.0.0.txt`.
- Negative/boundary suite execution: 42 cases (36 test functions) run separately,
  42 passed in 7.62 s -> `evidence/ai-test-review-run.txt`, `docs/ai-test-review.md`.
- Same-task model comparison: DeepSeek-V4.1-Flash (12.93 s, three points correct) vs
  local Ollama deepseek-r1:8b (91.34 s, eval_count 527, two conceptual errors) ->
  `evidence/ai-model-comparison.md` + raw prompt/answers in `evidence/ai-model-comparison/`.
- GitHub finalisation (2026-12-26): main pushed, v1.0.0 tag moved and pushed, PR #11
  author review submitted, #10 and #9 closed, M1-M4 closed with due dates, Release
  v1.0.0 published. GitHub Projects board blocked by token scope (`INSUFFICIENT_SCOPES`),
  mirrored by `docs/board.md`.
- Remote-tag replay log `evidence/replay-v1.0.0-remote.txt` (clone from GitHub v1.0.0).

### Changed
- Report and delivery docs updated with the sync state, coverage, 42-case run and
  model comparison; re-generated docx (23 images, 21 tables, no placeholders).

### Fixed
- Nothing code-related; docs previously listed "no coverage report" and "no cross-model
  comparison" as limitations, now resolved.

## [1.0.0] - 2026-12-25

### Added
- Delivery docs for the new task-book requirements: `docs/progress.md` (M1–M4 plan vs
  actual, deviations, blockers), `docs/code-review.md` (12-point review checklist, six
  fixed defects, 40+ negative tests, regression and result-verification tables),
  `docs/board.md` (Kanban mirror), `docs/defense-prep.md` (five defense answers and a
  live-change drill), `docs/design-vs-implementation.md`, plus concise
  `docs/overall-design-brief.md` / `docs/detailed-design-brief.md`.
- Live-change drill runs: `casia-hf-mini-far0001` (target FAR 0.01 → 0.001: tau
  0.277389 → 0.428324 in 8.6 s) and `casia-hf-mini-margin015` (margin 0.15); evidence log
  for a fresh-clone replay from the v1.0.0 tag (`evidence/replay-v1.0.0.txt`).
- `evidence/ai-collaboration.md` §0-A/B/C: tool comparison (capability, cost, convenience,
  scenarios), agent responsibilities/permissions/human approval, model selection
  (DeepSeek-V4.1-Flash) with the no-cross-model-comparison limitation stated explicitly.

### Changed
- Report progress section now follows the task-book 10-working-day schedule (10.12–10.23)
  as a simulated plan table (表7-4); actual-date/deviation text removed from the report. Figures
  7-2 and 7-3 are forced onto one page (9.5 cm / 10.5 cm wide, page-break-before + keep-with-next).
  Section 五 (实训小结与体会) rewritten around AI tool/agent/model choice, human–AI division and
  GitHub management (1734 Chinese characters, >1500 required).
- Report aligned with `实训报告模板.doc`: A4 with 2 cm margins on all sides, template chapter
  titles (一、实训时间 … 七、指导教师评阅（手写）), dot-numbered 4.1 / 4.1.1 sub-sections, no
  abstract pages (template has none), TOC still auto-updates; S08/S09 embedded in full as
  figures 7-2–7-19 (18 screenshots incl. two tables) instead of first-screen excerpts.
- Report prose humanised (58 body paragraphs, 2026-12-26): rewritten with plainer wording,
  extra function words, fewer mechanical connectives and varied sentence length; all numbers,
  terms, limitations and tables kept unchanged (same numeric token multiset; total text +8.6%).
  Rewrites live in `scripts/report_rewrites.json` and are applied at build time by SHA-1 key;
  the rebuilt copy is `docs/实训报告_基于深度学习的人脸识别系统_改版.docx` (the original file
  was locked by the preview panel during the rewrite).
- Report reformatted to the thesis style guide: A4 with 2.54/2.5/3.0/2.5 cm margins,
  Xiaosi Song + Times New Roman body with 1.5 line spacing and 2-char first-line indent,
  Roman page numbers for front matter and Arabic from the body, Chinese/English abstracts
  and keywords, three-line tables, per-chapter figure/table numbering (表4-1…表7-7,
  图4-1…图7-1), GB/T 7714-2015 references, and filled-in author/student ID/machine specs.
- Report builder: test count 125 → 137, model display name filled, limitations and
  summary updated (R100 / Stress-240 are complete), new tables 17–20 for progress,
  quality control, delivery and defense preparation.
- Tooling scripts for final GitHub sync and clone replay.

### Fixed
- Stale docs claim that Stress-240 / second backbone were unfinished (they shipped in
  `62609ab`).

## [Unreleased]

### Added
- Web UI restyled to a "Printstream" (印花集) print-sheet look, replacing the CS2 dark
  variant: pearl-white paper background with white gradient cards, black ink 1px borders
  and black-inverted table headers, magenta #e4007f accents (brand bar, tags, tau cursor,
  dashed tau-delta mark), 4px CMYK colour bar along the top edge, print crop marks in the
  composer corners, halftone dots in the page header, hard offset shadows on hover. DOM,
  API fields and interactions unchanged; UI previews retaken and the report docx rebuilt.
- Web UI redesigned in a CS2 (Counter-Strike 2) style: dark tactical palette (#0e1012 with
  orange #f0a21c / steel-blue #5e9ed6 accents), sticky top nav (slanted brand mark, four
  uppercase tabs, RUN picker + STUB tag), chamfered buttons/badges, HUD corner brackets on
  the compare panel, diamond score cursor on a red-orange-green gauge, tabular numerals.
  Functionality and API fields unchanged; `docs/ui-preview/*.png` retaken with the new UI and
  the report docx figures rebuilt.
- Evidence screenshots completed: GitHub commits page, rendered `docs/overall-design.md` and
  `docs/detailed-design.md`, PR #11 Files changed, and `evidence/ai-collaboration.md`
  rendered page (S10). S08/S09 (the user's own AI conversation screenshots) remain manual.
- Stress-240 degraded-probe evaluation: `dataset/stress.py` (8 deterministic degradations
  of each test identity's median image), `eval/stress.py` (frozen tau/delta, gallery-max and
  single-template 1:1 figures, excluding the probe's source image), CLI `stress` subcommand
  writing `stress.json`; 12 unit tests. digiface-1200: single-template FRR 10.00% baseline ->
  lowres 33.33%, jpeg/noise/rotate 23.33%, blur 20.00%, occlusion 13.33%; mean drop order
  lowres -0.168 > jpeg -0.127 > noise -0.108 > blur -0.065 > rotate -0.061 > occlusion
  -0.058 > dark -0.011 > bright -0.002.
- Second comparison backbone `arcface_r100` (GlintR100, 260,665,334 B, sha256 4ab1d643...):
  `scripts/fetch_glintr100.py`, `models.lock.json.comparison_models`, factory alias.
  digiface-1200-r100: tau=0.315504, test FAR 1.44% / FRR 5.00%, AUC 0.9947, EER 3.43%,
  TAR@FAR=1% 94.14%, 1:N Rank-1 95.76%, unknown false-ID 18.33%; orl-40-r100: tau=0.195580,
  FAR 0% / FRR 0%, unknown false-ID 9.17% (R50 17.50%).
- `model-smoke` GitHub Actions workflow + `scripts/model_smoke.py`: downloads official
  buffalo_l, verifies sha256, embeds two procedural textures through the real ONNX model
  (wiring only; no dataset, no accuracy claim).
- Evidence screenshots captured from the GitHub web UI: repo home, milestones, issues,
  PR #11, CI run, release v0.3.0 (`evidence/screenshots/E*.png`).
- Word report generated from `docs/report-chapters.md` in the layout of
  `E:/ShiXun/deeplearn/实训报告模板.doc` (cover + 目录 + 一 时间 … 七 指导教师评阅):
  `docs/实训报告_基于深度学习的人脸识别系统.docx` (14 tables, 5 embedded UI/GitHub
  screenshots, section 五 > 1500 Chinese characters). Reproducible via
  `python scripts/build_report_docx.py` (needs `python-docx`).
- GitHub publication: repo `PomeloSmile/facesynth` (public, main), 4 milestones, 10 issues,
  PR #11 merged (`386e3f8`, CI run 51608496037 green), release `v0.3.0`; machine-readable
  snapshot in `evidence/github-state.md`; AI collaboration log in
  `evidence/ai-collaboration.md`.
- `sweep-margin` CLI subcommand (`eval/sweep.py`): recomputes 1:N identification over a
  margin grid from a completed run's stored embeddings and frozen tau/delta (no re-embedding),
  writes `margin_sweep.json` next to the run artifacts; 5 new unit tests (125 total).
- Synthetic-sample demo closed: `scripts/fetch_digiface_openxlab.py` streams only the
  tar.gz prefix of the OpenXLab DigiFace-1M mirror (anonymous + Range; ~2.7 GiB, 12m09s),
  verifies the inner `subjects_0-1999_72_imgs.zip` CRC, and extracts 120 identities x 12
  evenly spaced images (112x112) for `digiface-1200`; run `digiface-1200` (ArcFace R50,
  `--detector none`) gives tau=0.292715, delta=0.08, test FAR 1.50%, FRR 5.96%, AUC 0.9932,
  EER 3.59%, gray-zone review 8.72%, 1:N Rank-1 94.24% (unknown false-ID 16.67%, margin
  sweep in `margin_sweep.json`); report tables 6-8b / 6-9b / 6-9c and UI previews
  `overview-digiface1200.png` / `gallery-digiface1200.png`; 3 new unit tests for the
  fetcher (120 tests total).
- First real Asian-face evaluation: `casia_facev5_hf` runs `casia-hf-mini` (24 identities)
  and `casia-hf-500` (300 known + 100 unknown, 2,000 images; tau=0.259592, test FAR 0.94%,
  FRR 0%, AUC 1.0, 946 FA in 209 identity pairs; 1:N unknown false-identify 22.40% at
  margin 0.05, swept to 1.40% at margin 0.15); report tables 6-8 / 6-9 / 6-9a filled with
  measured values; UI previews `overview-casia500.png` / `gallery-casia500.png`.
- `scripts/fetch_synthfaces.py`: resumable SynthFaces file downloader with endpoint fallback
  (huggingface.co -> hf-mirror.com), SSL error diagnostics (prints the server certificate issuer),
  `--cafile` and last-resort `--insecure`; docs use positional filenames for `hf download`
  (the previous `--include "a" "b"` form silently dropped the first file).
- `fetch_synthfaces.py` diagnostics: read the peer certificate via `getpeercert(binary_form=True)`
  and decode it with `ssl._ssl._test_decode_cert`, because `getpeercert()` returns `{}` under
  `CERT_NONE` (earlier output showed `subject=[] issuer=[]`).
- Repository skeleton: package layout, CLI, stub dataset/embedder, tests, CI workflow, configs.
- KC-1 domain layer: identity-level split with overlap assertion, FAR-constrained threshold
  selection, gray-zone selection, identity-cluster bootstrap, verification/identification
  decision rules, score metrics.
- Stub verification pipeline writing `run.json`, `calibration.json`, `metrics.json`,
  `pairs.csv`, `errors.json`, `report.md` (stub-only, not for accuracy reporting).
- Skeleton FastAPI app with `/health` and `/api/v1/meta`.

## [0.2.2] - 2026-12-23

### Added
- `att_orl` dataset source (AT&T / ORL face database, 40 identities x 10 images,
  92x112 grayscale PGM) with presets `orl-40` (28 known + 12 unknown) and `orl-mini`;
  `.pgm` added to importer image extensions.
- CLI `eval --detector auto|center|none` (pre-cropped datasets such as ORL use `none`).
- API image endpoint trans-codes `.pgm` to PNG like `.ppm`, so real ORL images render in the UI.
- Web UI: `?run=<run_id>` query parameter; generic "民族切片" table title.
- First REAL-FACE run: `artifacts/runs/orl-40` (ArcFace R50, tau=0.171781, FAR 0.64%,
  FRR 0%, AUC 1.0, 1:N rank-1 100%, unknown false-identify 17.5% at margin 0.05) and
  `orl-40-margin` (margin 0.15 -> unknown false-identify 1.67%, review 45.8%).

### Changed
- `ArcFaceOnnxEmbedder` sets ONNX Runtime log severity to ERROR (silences batch>1
  shape warnings from the fixed batch-1 graph declaration).
- CLI `eval --out` defaults to `artifacts/runs/<run-id>` when `--run-id` is given
  (previously always `artifacts/runs/demo`, which could overwrite the stub demo).
- `models.lock.json` records the ModelScope mirror used when GitHub was unreachable
  (sha256 4c06341c...c619e43 matches the official w600k_r50.onnx).
- Tests: 113 passing (ORL registry + PGM importer test).

## [0.2.1] - 2026-12-23

### Added
- Real-face-first dataset support (no programmatically generated faces):
  - `casia_facev5_hf`: Clean & Augmented CASIA-FaceV5 Hugging Face mirror (500
    identities, 112x112 JPG, ~138 MB); dedicated importer `casia_hf_folder` that
    uses ONLY the 5 base images per identity (`000_0.jpg..000_4.jpg`) and excludes
    augmented copies (`_blured/_flip/_rotated`), recording the excluded count in
    `selection.augmented_images_excluded`.
  - `lfw`: LFW funneled via the `identity_folder` importer (single-image identities
    skipped automatically), presets `lfw-verify-200` and `lfw-mini`.
  - Registered reference entries: AgeDB (568 subjects / 16,488 images), CelebA
    (10,177 / 202,599), AFAD (160,000+ Asian images, no identity labels).
- Presets `casia-hf-500` (300 known + 100 unknown x 5 base images) and
  `casia-hf-mini` (16 + 8 x 5).
- Tests for CASIA-HF base-image filtering, nested extracted folders, LFW import and
  real-face opt-in gate (112 tests total).

### Changed
- Docs, README and the operating manual now lead with real public datasets; synthetic
  sources (SynthFaces, DigiFace-1M) are optional controls only.
- `module docstring / version` bumped to 0.2.1.

### Notes
- Real datasets and ArcFace weights are still not downloadable from this environment
  (proxy blocks Hugging Face / GitHub); all real-data metrics remain to be measured.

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
