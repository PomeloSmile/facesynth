"""FaceSynth command line interface."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from . import __version__
from .config import current_git_commit
from .dataset.builders import DatasetImportError, describe_sources, import_dataset
from .dataset.manifest import ManifestError, load_manifest
from .dataset.stress import FACTORS as STRESS_FACTORS
from .dataset.stress import generate_stress
from .dataset.stub import make_stub_dataset
from .domain.calibration import CalibrationError
from .eval.artifacts import load_embeddings
from .eval.runner import run_verification
from .eval.stress import evaluate_stress, render_stress_table
from .eval.sweep import DEFAULT_MARGINS, render_sweep_table, run_margin_sweep
from .ml.arcface import ModelFileError
from .ml.factory import SUPPORTED_MODELS, create_embedder


def _cmd_synth(args: argparse.Namespace) -> int:
    if args.preset != "stub-mini":
        print("only --preset stub-mini is available for synthetic stubs", file=sys.stderr)
        return 2
    try:
        manifest = make_stub_dataset(args.out, seed=args.seed)
    except (ValueError, OSError) as exc:
        print(f"failed to build stub dataset: {exc}", file=sys.stderr)
        return 1
    counts = manifest["counts"]
    print(f"dataset: {manifest['dataset_id']} -> {Path(args.out) / 'manifest.json'}")
    print(
        f"identities: {counts['identities_total']} "
        f"(calib {counts['calib_identities']}, test {counts['test_identities']}); "
        f"images: {counts['images_total']}"
    )
    print(f"manifest_sha256: {manifest['manifest_sha256']}")
    print("note: stub colour images for pipeline smoke tests only; not face data")
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    try:
        manifest = load_manifest(args.manifest)
    except ManifestError as exc:
        print(f"invalid manifest: {exc}", file=sys.stderr)
        return 1
    counts = manifest["counts"]
    print("manifest OK")
    print(f"dataset_id: {manifest['dataset_id']}")
    print(
        f"identities: {counts['calib_identities']} calib / "
        f"{counts['test_identities']} test / {counts['unknown_identities']} unknown"
    )
    print(f"images: {counts['images_total']}")
    ethnicities: dict[str, int] = {}
    for identity in manifest["identities"]:
        key = str(identity.get("ethnicity") or "unspecified")
        ethnicities[key] = ethnicities.get(key, 0) + 1
    print("ethnicity: " + ", ".join(f"{key}={value}" for key, value in sorted(ethnicities.items())))
    print(f"sha256: {manifest['manifest_sha256']}")
    return 0


def _cmd_datasets(args: argparse.Namespace) -> int:
    sources = describe_sources()
    if args.json:
        print(json.dumps(sources, ensure_ascii=False, indent=2))
        return 0
    for spec in sources:
        state = "supported" if spec["supported"] else "reference-only"
        print(f"[{spec['key']}] {spec['name']} — {spec['kind']} / {spec['role']} ({state})")
        print(f"  identities: {spec['identities']} | images: {spec['images']}")
        print(f"  ethnicity: {spec['ethnicity_labels']}")
        print(f"  license: {spec['license']}")
        print(f"  url: {spec['url']}")
        if spec["presets"]:
            print("  presets: " + ", ".join(spec["presets"]))
        if spec["real_faces"]:
            print("  gate: requires --allow-real-faces (real faces, evaluation only)")
    return 0


def _cmd_import(args: argparse.Namespace) -> int:
    try:
        result = import_dataset(
            args.source,
            args.root,
            args.out or args.root,
            preset=args.preset,
            allow_real_faces=args.allow_real_faces,
            seed=args.seed,
        )
    except (DatasetImportError, KeyError, OSError, ValueError) as exc:
        print(f"import failed: {exc}", file=sys.stderr)
        return 1
    print(result.summary())
    counts = result.manifest["counts"]
    print(
        f"ethnicity: {', '.join(sorted({str(i.get('ethnicity')) for i in result.manifest['identities']}))} "
        f"| calib identities {counts['calib_identities']} / test {counts['test_identities']}"
    )
    print(
        "next: python -m facesynth eval --manifest "
        f"{result.manifest_path} --model arcface_r50 --target-far 0.01"
    )
    return 0


def _cmd_eval(args: argparse.Namespace) -> int:
    try:
        manifest = load_manifest(args.manifest)
    except ManifestError as exc:
        print(f"invalid manifest: {exc}", file=sys.stderr)
        return 1
    model = args.model
    if model == "auto":
        model = "stub" if manifest.get("preset") == "stub-mini" else "arcface_r50"
    if model == "stub" and manifest.get("preset") != "stub-mini":
        print(
            "warning: stub embedder on a non-stub manifest only exercises the pipeline; "
            "do not report these numbers",
            file=sys.stderr,
        )
    if model not in SUPPORTED_MODELS and model != "auto":
        print(
            f"unknown --model {model!r}; supported: {', '.join(SUPPORTED_MODELS)} (or auto)",
            file=sys.stderr,
        )
        return 2
    target_far = args.target_far
    if target_far is None:
        target_far = 0.2 if model == "stub" else 0.01
    data_root = Path(args.data_root) if args.data_root else Path(args.manifest).parent
    out_dir = args.out or (
        f"artifacts/runs/{args.run_id}" if args.run_id else "artifacts/runs/demo"
    )
    try:
        embedder = create_embedder(model, args.model_path, detector=args.detector)
        metrics = run_verification(
            manifest,
            data_root,
            out_dir,
            embedder,
            target_far=target_far,
            max_review_rate=args.max_review_rate,
            seed=args.seed,
            n_boot=args.bootstrap,
            run_id=args.run_id,
            git_commit=current_git_commit(),
            max_impostor_pairs=args.max_impostor_pairs,
            include_slices=not args.skip_slices,
            include_identification=not args.skip_identification,
            margin=args.margin,
            manifest_path=str(Path(args.manifest).resolve()),
        )
    except (CalibrationError, ModelFileError, ValueError, OSError, RuntimeError) as exc:
        print(f"evaluation failed: {exc}", file=sys.stderr)
        return 1

    test = metrics["test"]
    threshold_metrics = test["threshold_metrics"]
    gray = test["gray_zone"]
    calibration = metrics["calibration"]
    print(
        "STUB PIPELINE RUN — not face-recognition accuracy" if metrics["stub"] else "run complete"
    )
    print(f"run_id: {metrics['run_id']} -> {out_dir}")
    print(f"model: {metrics['model']['model_id']} ({metrics['model']['dim']}-d)")
    print(
        f"calibration: tau={calibration['tau']:.6f} delta={calibration['delta']:.4f} "
        f"tau_lo={calibration['tau_lo']:.6f} "
        f"(target FAR {calibration['target_far']:.3f}, "
        f"achieved {calibration['achieved_calib_far']:.4f})"
    )
    print(
        f"test: FAR={threshold_metrics['far']:.4f} FRR={threshold_metrics['frr']:.4f} "
        f"AUC={test['auc']:.4f} EER={test['eer']:.4f}"
    )
    print(
        f"gray zone: review_rate={gray['review_rate']:.4f} "
        f"auto_far={gray['auto_far']:.4f} auto_frr={gray['auto_frr']:.4f}"
    )
    print(
        f"errors: FA={metrics['error_summary']['false_accepts']} "
        f"FR={metrics['error_summary']['false_rejects']} "
        f"review={metrics['error_summary']['review_pairs']}"
    )
    slices = metrics.get("slices")
    if slices:
        asian = slices.get("asian", {})
        non_asian = slices.get("non_asian", {})
        if asian.get("genuine", {}).get("n_pairs"):
            print(
                "asian slice: "
                f"genuine={asian['genuine']['n_pairs']} FRR={asian['genuine'].get('frr_at_tau')} "
                f"impostor={asian['impostor'].get('n_pairs', 0)} "
                f"FAR={asian['impostor'].get('far_at_tau')}"
            )
        if non_asian.get("genuine", {}).get("n_pairs"):
            print(
                "non-asian slice: "
                f"genuine={non_asian['genuine']['n_pairs']} "
                f"FRR={non_asian['genuine'].get('frr_at_tau')} "
                f"impostor={non_asian['impostor'].get('n_pairs', 0)} "
                f"FAR={non_asian['impostor'].get('far_at_tau')}"
            )
    identification = metrics.get("identification")
    if identification:
        ident_metrics = identification["metrics"]
        print(
            "identification: "
            f"rank1={ident_metrics.get('closed_set_rank1')} "
            f"known_id_rate={ident_metrics.get('known_identification_rate')} "
            f"unknown_false_id_rate={ident_metrics.get('unknown_false_identify_rate')}"
        )
    return 0


def _cmd_sweep_margin(args: argparse.Namespace) -> int:
    if args.run_dir:
        run_dir = Path(args.run_dir)
    elif args.run_id:
        run_dir = Path("artifacts/runs") / args.run_id
    else:
        print("specify --run-id or --run-dir", file=sys.stderr)
        return 2
    try:
        payload = run_margin_sweep(
            run_dir,
            manifest_path=args.manifest,
            margins=args.margins,
            out_name=args.out,
        )
    except (OSError, ValueError, KeyError) as exc:
        print(f"margin sweep failed: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for line in render_sweep_table(payload):
            print(line)
    return 0


def _cmd_stress(args: argparse.Namespace) -> int:
    if args.run_dir:
        run_dir = Path(args.run_dir)
    elif args.run_id:
        run_dir = Path("artifacts/runs") / args.run_id
    else:
        print("specify --run-id or --run-dir", file=sys.stderr)
        return 2
    try:
        run_meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
        calibration = json.loads((run_dir / "calibration.json").read_text(encoding="utf-8"))
        manifest = load_manifest(Path(args.manifest or run_meta["manifest_path"]))
        data_root = Path(args.data_root or run_meta["data_root"])
        embeddings = load_embeddings(run_dir)
    except (OSError, KeyError, ValueError, ManifestError) as exc:
        print(f"stress evaluation failed: {exc}", file=sys.stderr)
        return 1

    run_model = run_meta.get("model") or {}
    model = args.model or run_model.get("model_id") or "arcface_r50"
    detector = args.detector or run_model.get("detector") or "auto"
    probes_dir = Path(args.probes_dir) if args.probes_dir else run_dir / "stress_probes"
    try:
        probe_index = generate_stress(
            manifest, data_root, probes_dir, factors=tuple(args.factors), seed=args.seed
        )
        embedder = create_embedder(model, args.model_path, detector=detector)
        paths = [probes_dir / probe["path"] for probe in probe_index["probes"]]
        vectors = embedder.embed_files(paths)
        probe_vectors = {
            probe["image_id"]: vector
            for probe, vector in zip(probe_index["probes"], vectors, strict=True)
        }
        payload = evaluate_stress(
            manifest,
            embeddings,
            probe_vectors,
            probe_index["probes"],
            tau=float(calibration["tau"]),
            delta=float(calibration.get("delta", 0.0)),
        )
    except (ValueError, KeyError, OSError, ModelFileError, RuntimeError) as exc:
        print(f"stress evaluation failed: {exc}", file=sys.stderr)
        return 1

    payload["run_id"] = run_meta.get("run_id", run_dir.name)
    payload["manifest_sha256"] = manifest.get("manifest_sha256")
    payload["model"] = {
        "model_id": getattr(embedder, "model_id", model),
        "model_sha256": getattr(embedder, "model_sha256", None),
        "detector": detector,
    }
    out_path = run_dir / args.out
    out_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for line in render_stress_table(payload):
            print(line)
        print(f"written: {out_path}")
    return 0


def _cmd_serve(args: argparse.Namespace) -> int:
    try:
        import uvicorn
    except ImportError:
        print("uvicorn is required: pip install -e '.[api]'", file=sys.stderr)
        return 1
    uvicorn.run("facesynth.api.app:app", host=args.host, port=args.port, reload=False)
    return 0


def _cmd_version(_args: argparse.Namespace) -> int:
    print(f"facesynth {__version__}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="facesynth",
        description="FaceSynth: synthetic-sample face verification demo with calibration and review",
    )
    parser.add_argument("--version", action="version", version=f"facesynth {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    synth = subparsers.add_parser("synth", help="generate a deterministic stub dataset + manifest")
    synth.add_argument("--preset", default="stub-mini", choices=["stub-mini"])
    synth.add_argument("--out", default="data/stub-mini")
    synth.add_argument("--seed", type=int, default=7)
    synth.set_defaults(func=_cmd_synth)

    validate = subparsers.add_parser("validate", help="validate and summarise a manifest")
    validate.add_argument("--manifest", required=True)
    validate.set_defaults(func=_cmd_validate)

    datasets = subparsers.add_parser("datasets", help="list supported dataset sources")
    datasets.add_argument("--json", action="store_true")
    datasets.set_defaults(func=_cmd_datasets)

    importer = subparsers.add_parser(
        "import", help="build a manifest from a local public dataset (SynthFaces, RFW, CASIA...)"
    )
    importer.add_argument("--source", required=True, help="dataset key, see `facesynth datasets`")
    importer.add_argument("--root", required=True, help="local dataset directory")
    importer.add_argument(
        "--out", default=None, help="manifest output directory (default: the dataset root)"
    )
    importer.add_argument("--preset", default=None, help="preset name, see `facesynth datasets`")
    importer.add_argument("--seed", type=int, default=20261012)
    importer.add_argument(
        "--allow-real-faces",
        action="store_true",
        help="required for real-face datasets after confirming authorisation",
    )
    importer.set_defaults(func=_cmd_import)

    evaluate = subparsers.add_parser(
        "eval", help="calibrate on calib split, freeze, evaluate test split, slices, 1:N"
    )
    evaluate.add_argument("--manifest", required=True)
    evaluate.add_argument(
        "--out",
        default=None,
        help="output directory (default: artifacts/runs/<run-id>, or artifacts/runs/demo without --run-id)",
    )
    evaluate.add_argument("--data-root", default=None, help="default: the manifest's directory")
    evaluate.add_argument(
        "--model",
        default="auto",
        help="stub | arcface_r50 | arcface_r100 (glintr100) | auto (stub for stub-mini, else arcface)",
    )
    evaluate.add_argument("--model-path", default=None, help="path to the onnx file to load")
    evaluate.add_argument(
        "--detector",
        default="auto",
        choices=["auto", "center", "none"],
        help="face crop before ArcFace: auto (Haar else centre), center, none (pre-cropped images such as ORL)",
    )
    evaluate.add_argument(
        "--target-far",
        type=float,
        default=None,
        help="default: 0.2 for stub, 0.01 for real models",
    )
    evaluate.add_argument("--max-review-rate", type=float, default=0.10)
    evaluate.add_argument("--bootstrap", type=int, default=1000)
    evaluate.add_argument("--seed", type=int, default=20261012)
    evaluate.add_argument("--run-id", default=None)
    evaluate.add_argument("--margin", type=float, default=0.05, help="1:N top1-top2 margin")
    evaluate.add_argument(
        "--max-impostor-pairs",
        type=int,
        default=None,
        help="cap impostor pairs with deterministic sampling (e.g. 100000 for RFW)",
    )
    evaluate.add_argument("--skip-slices", action="store_true")
    evaluate.add_argument("--skip-identification", action="store_true")
    evaluate.set_defaults(func=_cmd_eval)

    serve = subparsers.add_parser("serve", help="run the FastAPI server (API + built web UI)")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    serve.set_defaults(func=_cmd_serve)

    sweep = subparsers.add_parser(
        "sweep-margin",
        help="recompute 1:N identification over a margin grid from stored embeddings (no re-embedding)",
    )
    sweep.add_argument("--run-id", default=None, help="run under artifacts/runs/<run-id>")
    sweep.add_argument(
        "--run-dir", default=None, help="explicit run directory (overrides --run-id)"
    )
    sweep.add_argument(
        "--manifest", default=None, help="manifest path override (default: run.json manifest_path)"
    )
    sweep.add_argument("--margins", nargs="+", type=float, default=list(DEFAULT_MARGINS))
    sweep.add_argument(
        "--out", default="margin_sweep.json", help="output file name inside the run dir"
    )
    sweep.add_argument("--json", action="store_true", help="print JSON payload instead of a table")
    sweep.set_defaults(func=_cmd_sweep_margin)

    stress = subparsers.add_parser(
        "stress",
        help="generate Stress probes (8 degradations) and score them against the run's original gallery",
    )
    stress.add_argument("--run-id", default=None, help="run under artifacts/runs/<run-id>")
    stress.add_argument(
        "--run-dir", default=None, help="explicit run directory (overrides --run-id)"
    )
    stress.add_argument("--manifest", default=None, help="manifest path override")
    stress.add_argument("--data-root", default=None, help="data root override")
    stress.add_argument(
        "--model", default=None, help="embedder for probes (default: run.json model_id)"
    )
    stress.add_argument("--model-path", default=None, help="path to the onnx file to load")
    stress.add_argument(
        "--detector",
        default=None,
        choices=["auto", "center", "none"],
        help="face crop before embedding (default: run.json detector)",
    )
    stress.add_argument(
        "--probes-dir",
        default=None,
        help="where degraded probes are written (run_dir/stress_probes)",
    )
    stress.add_argument("--factors", nargs="+", default=list(STRESS_FACTORS))
    stress.add_argument("--seed", type=int, default=20261012)
    stress.add_argument("--out", default="stress.json", help="output file name inside the run dir")
    stress.add_argument("--json", action="store_true", help="print JSON payload instead of a table")
    stress.set_defaults(func=_cmd_stress)

    version = subparsers.add_parser("version", help="print version")
    version.set_defaults(func=_cmd_version)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))
