"""FaceSynth command line interface (skeleton stage)."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from . import __version__
from .config import current_git_commit
from .dataset.manifest import ManifestError, load_manifest
from .dataset.stub import make_stub_dataset
from .domain.calibration import CalibrationError
from .eval.runner import run_verification
from .ml.stub_backend import StubEmbedder


def _cmd_synth(args: argparse.Namespace) -> int:
    if args.preset != "stub-mini":
        print("only --preset stub-mini is implemented in the skeleton", file=sys.stderr)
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
    print(f"sha256: {manifest['manifest_sha256']}")
    return 0


def _cmd_eval(args: argparse.Namespace) -> int:
    try:
        manifest = load_manifest(args.manifest)
    except ManifestError as exc:
        print(f"invalid manifest: {exc}", file=sys.stderr)
        return 1
    if manifest.get("preset") != "stub-mini":
        print(
            "skeleton supports --preset stub-mini only; "
            "the ArcFace/facenet backends are wired in M3",
            file=sys.stderr,
        )
        return 2
    try:
        metrics = run_verification(
            manifest,
            Path(args.manifest).parent,
            args.out,
            StubEmbedder(),
            target_far=args.target_far,
            max_review_rate=args.max_review_rate,
            seed=args.seed,
            n_boot=args.bootstrap,
            run_id=args.run_id,
            git_commit=current_git_commit(),
        )
    except (CalibrationError, ValueError, OSError) as exc:
        print(f"evaluation failed: {exc}", file=sys.stderr)
        return 1

    test = metrics["test"]
    threshold_metrics = test["threshold_metrics"]
    gray = test["gray_zone"]
    calibration = metrics["calibration"]
    print(
        "STUB PIPELINE RUN — not face-recognition accuracy" if metrics["stub"] else "run complete"
    )
    print(f"run_id: {metrics['run_id']} -> {args.out}")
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
    return 0


def _cmd_version(_args: argparse.Namespace) -> int:
    print(f"facesynth {__version__}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="facesynth",
        description="FaceSynth skeleton CLI: stub pipeline + KC-1 calibration helpers",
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

    evaluate = subparsers.add_parser(
        "eval", help="calibrate on calib split, freeze, evaluate test split (stub only)"
    )
    evaluate.add_argument("--manifest", required=True)
    evaluate.add_argument("--out", default="artifacts/runs/demo")
    evaluate.add_argument(
        "--target-far",
        type=float,
        default=0.2,
        help="stub demo default 0.2; the protocol default for real data is 0.01",
    )
    evaluate.add_argument("--max-review-rate", type=float, default=0.10)
    evaluate.add_argument("--bootstrap", type=int, default=1000)
    evaluate.add_argument("--seed", type=int, default=20261012)
    evaluate.add_argument("--run-id", default=None)
    evaluate.set_defaults(func=_cmd_eval)

    version = subparsers.add_parser("version", help="print version")
    version.set_defaults(func=_cmd_version)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))
