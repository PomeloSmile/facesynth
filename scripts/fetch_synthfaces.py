"""Download SynthFaces dataset files with mirror fallback and resume.

Why this script exists
----------------------
``hf download`` (huggingface_hub 2.x) fails on some campus networks / Windows
setups with::

    [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed:
    unable to get local issuer certificate

That is a TLS problem on the local machine (or a network middlebox), not a
dataset problem.  This script keeps the download path tiny and observable:

* tries huggingface.co first, then hf-mirror.com (Chinese mirror);
* resumes partial files with HTTP Range requests (the tar shard is ~1 GB, so an
  interrupted download does not start over);
* on an SSL error prints the certificate issuer actually presented by the server
  so you can tell "network interception" from "missing CA bundle";
* ``--cafile`` lets you trust a local CA PEM, ``--insecure`` skips verification
  as a last resort (read-only public dataset; prefer the mirror first).

The files and their layout match what ``python -m facesynth import --source
synthfaces`` expects: ``<local-dir>/labels.jsonl`` and
``<local-dir>/data/train-00000-of-00061.tar``.

Usage (PowerShell, inside facesynth)::

    .\\.venv\\Scripts\\python.exe scripts\\fetch_synthfaces.py
    .\\.venv\\Scripts\\python.exe scripts\\fetch_synthfaces.py --endpoint https://hf-mirror.com
    .\\.venv\\Scripts\\python.exe scripts\\fetch_synthfaces.py --insecure
"""

from __future__ import annotations

import argparse
import hashlib
import socket
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

DEFAULT_REPO = "shredder67/synthfaces-faces-balanced"
DEFAULT_ENDPOINTS = ("https://huggingface.co", "https://hf-mirror.com")
DEFAULT_FILES = ("labels.jsonl", "data/train-00000-of-00061.tar")
CHUNK_SIZE = 1 << 20  # 1 MiB
TIMEOUT_SECONDS = 60


def build_file_url(endpoint: str, repo_id: str, file_path: str, revision: str = "main") -> str:
    """Return the resolve URL of one file in a Hugging Face dataset repository."""

    endpoint = endpoint.rstrip("/")
    return f"{endpoint}/datasets/{repo_id}/resolve/{revision}/{file_path.lstrip('/')}"


def _build_ssl_context(cafile: str | None, insecure: bool) -> ssl.SSLContext:
    if insecure:
        context = ssl.create_default_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        return context
    if cafile:
        return ssl.create_default_context(cafile=cafile)
    try:  # prefer certifi's Mozilla bundle when the venv ships it
        import certifi

        return ssl.create_default_context(cafile=certifi.where())
    except Exception:  # noqa: BLE001 - fall back to the interpreter default store
        return ssl.create_default_context()


def _describe_peer_certificate(host: str, port: int = 443) -> str:
    """Best-effort report of the certificate a host presents, without verifying."""

    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    try:
        with socket.create_connection((host, port), timeout=15) as raw:
            with context.wrap_socket(raw, server_hostname=host) as tls:
                # With CERT_NONE, getpeercert() returns {} unless binary_form is requested.
                der = tls.getpeercert(binary_form=True)
    except OSError as exc:
        return f"  (could not inspect {host}: {exc})"
    if not der:
        return f"  (connected to {host} but the peer sent no certificate)"
    cert: dict[str, object] = {}
    try:
        import tempfile

        with tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False) as handle:
            handle.write(ssl.DER_cert_to_PEM_cert(der))
            pem_path = handle.name
        try:
            # Private but stdlib-only; parses a PEM into the same dict getpeercert() returns.
            cert = ssl._ssl._test_decode_cert(pem_path)  # type: ignore[attr-defined]
        finally:
            Path(pem_path).unlink(missing_ok=True)
    except Exception:  # noqa: BLE001 - diagnostics must never raise
        cert = {}
    issuer = ", ".join(f"{key}={value}" for rdn in cert.get("issuer", ()) for key, value in rdn)
    subject = ", ".join(f"{key}={value}" for rdn in cert.get("subject", ()) for key, value in rdn)
    if not issuer and not subject:
        return f"  presented by {host}: certificate received ({len(der)} bytes), fields could not be decoded"
    return f"  presented by {host}: subject=[{subject}] issuer=[{issuer}]"


def _explain_ssl_error(url: str, error: BaseException) -> None:
    host = urllib.parse.urlsplit(url).hostname or ""
    print(f"  SSL error while requesting {url}", file=sys.stderr)
    print(f"  detail: {error}", file=sys.stderr)
    print(_describe_peer_certificate(host), file=sys.stderr)
    paths = ssl.get_default_verify_paths()
    print(
        f"  Python default CA file: {paths.openssl_cafile} "
        f"(exists={Path(paths.openssl_cafile).is_file()})",
        file=sys.stderr,
    )
    print(
        "  If the issuer above is an antivirus / campus / corporate proxy, that box is "
        "intercepting TLS. Options: use --endpoint https://hf-mirror.com, pass the proxy "
        "root as --cafile, or (last resort) --insecure.",
        file=sys.stderr,
    )


def _format_size(size: float) -> str:
    for unit in ("B", "KiB", "MiB", "GiB"):
        if abs(size) < 1024 or unit == "GiB":
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} GiB"


def download_file(
    url: str,
    dest: Path,
    *,
    context: ssl.SSLContext | None = None,
    chunk_size: int = CHUNK_SIZE,
    timeout: float = TIMEOUT_SECONDS,
    progress: bool = True,
) -> dict[str, object]:
    """Download ``url`` to ``dest`` with Range-based resume.

    Returns a dict with ``path``, ``size``, ``sha256`` and ``resumed_from``.
    Raises ``urllib.error.URLError`` / ``OSError`` / ``ssl.SSLError`` on failure.
    """

    dest.parent.mkdir(parents=True, exist_ok=True)
    existing = dest.stat().st_size if dest.is_file() else 0
    headers = {"User-Agent": "facesynth-fetch/1.0"}
    if existing > 0:
        headers["Range"] = f"bytes={existing}-"

    request = urllib.request.Request(url, headers=headers)
    try:
        response = urllib.request.urlopen(request, timeout=timeout, context=context)
    except urllib.error.HTTPError as exc:
        if exc.code == 416 and existing > 0:
            # Range not satisfiable: the local file already has the full body.
            digest = hashlib.sha256(dest.read_bytes()).hexdigest()
            return {
                "path": str(dest),
                "size": dest.stat().st_size,
                "sha256": digest,
                "resumed_from": existing,
            }
        raise

    with response:
        status = getattr(response, "status", 200)
        total: int | None = None
        content_range = response.headers.get("Content-Range")
        if content_range and "/" in content_range:
            try:
                total = int(content_range.rsplit("/", 1)[1])
            except ValueError:
                total = None
        elif response.headers.get("Content-Length") is not None:
            try:
                total = existing + int(response.headers["Content-Length"])
            except ValueError:
                total = None

        mode = "ab" if status == 206 and existing > 0 else "wb"
        resumed_from = existing if mode == "ab" else 0
        if mode == "wb":
            existing = 0
        done = existing
        digest = hashlib.sha256()
        if resumed_from:
            # Hash the already-downloaded prefix so the final digest covers the whole file.
            with dest.open("rb") as prefix:
                for block in iter(lambda: prefix.read(chunk_size), b""):
                    digest.update(block)

        started = time.monotonic()
        last_report = started
        with dest.open(mode) as sink:
            while True:
                chunk = response.read(chunk_size)
                if not chunk:
                    break
                sink.write(chunk)
                digest.update(chunk)
                done += len(chunk)
                now = time.monotonic()
                if progress and (now - last_report >= 1.0 or done == total):
                    last_report = now
                    elapsed = max(now - started, 1e-6)
                    speed = (done - resumed_from) / elapsed
                    if total:
                        line = (
                            f"  {dest.name}: {done / total * 100:5.1f}% "
                            f"({_format_size(done)} / {_format_size(total)}, "
                            f"{_format_size(speed)}/s)"
                        )
                    else:
                        line = f"  {dest.name}: {_format_size(done)} ({_format_size(speed)}/s)"
                    print(line, file=sys.stderr, flush=True)
    if progress:
        print("", file=sys.stderr)
    return {
        "path": str(dest),
        "size": dest.stat().st_size,
        "sha256": digest.hexdigest(),
        "resumed_from": resumed_from,
    }


def fetch(
    *,
    repo_id: str,
    files: tuple[str, ...],
    local_dir: Path,
    endpoints: tuple[str, ...],
    cafile: str | None = None,
    insecure: bool = False,
    revision: str = "main",
    progress: bool = True,
) -> list[dict[str, object]]:
    """Download every file, trying each endpoint in order (mirror fallback)."""

    context = _build_ssl_context(cafile, insecure)
    results: list[dict[str, object]] = []
    for file_path in files:
        dest = local_dir / file_path
        errors: list[str] = []
        downloaded = False
        for endpoint in endpoints:
            url = build_file_url(endpoint, repo_id, file_path, revision)
            print(f"[fetch] {file_path} <- {endpoint}", file=sys.stderr, flush=True)
            try:
                info = download_file(url, dest, context=context, progress=progress)
            except ssl.SSLError as exc:
                errors.append(f"{endpoint}: {exc}")
                _explain_ssl_error(url, exc)
                continue
            except urllib.error.HTTPError as exc:
                errors.append(f"{endpoint}: HTTP {exc.code} {exc.reason}")
                print(f"  failed on {endpoint}: HTTP {exc.code} {exc.reason}", file=sys.stderr)
                if exc.code >= 500:
                    print(
                        "  A 502/503/504 means the request reached an HTTP gateway that refused to "
                        "forward it (campus firewall / blocked network). --insecure does not bypass "
                        "this; use a proxy (set HTTPS_PROXY), a mobile hotspot, or the mirror endpoint.",
                        file=sys.stderr,
                    )
                elif exc.code in (401, 403, 451):
                    print(
                        "  Access denied by the host (401/403/451); the repo or file may be gated "
                        "or blocked from this network.",
                        file=sys.stderr,
                    )
                continue
            except (urllib.error.URLError, OSError) as exc:
                reason = getattr(exc, "reason", exc)
                errors.append(f"{endpoint}: {reason}")
                print(f"  failed on {endpoint}: {reason}", file=sys.stderr)
                if isinstance(reason, ssl.SSLError):
                    _explain_ssl_error(url, reason)
                continue
            results.append(info)
            print(
                f"[ok] {dest} ({_format_size(info['size'])}, sha256 {str(info['sha256'])[:16]}...)",
                file=sys.stderr,
                flush=True,
            )
            downloaded = True
            break
        if not downloaded:
            detail = "\n  ".join(errors)
            raise SystemExit(
                f"could not download {file_path} from any endpoint:\n  {detail}\n"
                "Try: --endpoint https://hf-mirror.com, --cafile <pem>, or --insecure."
            )
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Download SynthFaces files (labels.jsonl + one tar shard) with resume and mirror fallback."
    )
    parser.add_argument(
        "--repo", default=DEFAULT_REPO, help=f"dataset repo id (default: {DEFAULT_REPO})"
    )
    parser.add_argument(
        "--local-dir",
        default="data/raw/synthfaces",
        help="destination directory (default: data/raw/synthfaces)",
    )
    parser.add_argument(
        "--endpoint",
        action="append",
        dest="endpoints",
        help="override endpoint list (repeatable); default: huggingface.co then hf-mirror.com",
    )
    parser.add_argument(
        "--files",
        nargs="+",
        default=list(DEFAULT_FILES),
        help="files to download relative to the repo root",
    )
    parser.add_argument("--revision", default="main", help="branch/tag/commit (default: main)")
    parser.add_argument(
        "--cafile", default=None, help="custom CA bundle PEM (e.g. proxy root certificate)"
    )
    parser.add_argument(
        "--insecure",
        action="store_true",
        help="skip TLS verification (last resort; prefer --endpoint mirror)",
    )
    parser.add_argument("--quiet", action="store_true", help="no progress output")
    args = parser.parse_args(argv)

    endpoints = tuple(args.endpoints) if args.endpoints else DEFAULT_ENDPOINTS
    if args.insecure:
        print(
            "[warn] TLS verification is DISABLED for this run. Only do this for public "
            "read-only files when no verified path works.",
            file=sys.stderr,
        )
    try:
        results = fetch(
            repo_id=args.repo,
            files=tuple(args.files),
            local_dir=Path(args.local_dir),
            endpoints=endpoints,
            cafile=args.cafile,
            insecure=args.insecure,
            revision=args.revision,
            progress=not args.quiet,
        )
    except SystemExit as exc:
        print(str(exc), file=sys.stderr)
        return 2
    total = sum(int(item["size"]) for item in results)
    print(
        f"[done] {len(results)} file(s), {_format_size(total)} under {args.local_dir}",
        file=sys.stderr,
    )
    print("\nNext steps (PowerShell, inside facesynth):")
    print(
        f"  .\\.venv\\Scripts\\python.exe -m facesynth import --source synthfaces "
        f"--root {args.local_dir} --out data/synthfaces-asian-40 --preset synthfaces-asian-40"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
