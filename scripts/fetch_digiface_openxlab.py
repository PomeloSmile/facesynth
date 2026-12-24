"""Download a DigiFace-1M subset from the OpenXLab mirror (domestic, anonymous).

Why this exists
---------------
Campus networks that block huggingface.co / hf-mirror.com / Azure also block the
official DigiFace-1M download host.  OpenXLab (Shanghai AI Lab) mirrors the
same dataset as one 24.7 GB ``DigiFace1M.tar.gz`` whose first member is
``DigiFace1M/subjects_0-1999_72_imgs.zip`` (2,938,553,163 bytes, 2,000 synthetic
identities x 72 images).  The mirror's resolve URL is anonymous and supports
HTTP Range, so this script streams only the tar.gz prefix needed for that first
zip (about 2.9 GB), verifies it, and extracts a small deterministic subset of
identities/images into the ``identity_folder`` layout expected by
``python -m facesynth import --source digiface``.

Layout produced (default)::

    data/raw/digiface/<id>/<k>.png   # <id> = original subject id, k = 0..11

Interrupted runs resume: already-fetched compressed bytes are kept in
``data/raw/digiface/_DigiFace1M.tar.gz.part`` and the tar reader replays them
from disk before requesting more.

Usage::

    .venv/Scripts/python.exe scripts/fetch_digiface_openxlab.py
    .venv/Scripts/python.exe scripts/fetch_digiface_openxlab.py --identities 200 --images-per-id 12
    .venv/Scripts/python.exe scripts/fetch_digiface_openxlab.py --verify   # CRC-test the zip
"""

from __future__ import annotations

import argparse
import io
import re
import shutil
import tarfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

RESOLVE_URL = "https://openxlab.org.cn/datasets/resolve/5523/main/raw/DigiFace1M.tar.gz"
DEFAULT_ZIP_NAME = "subjects_0-1999_72_imgs.zip"
FETCH_CHUNK = 8 * 1024 * 1024
COPY_CHUNK = 4 * 1024 * 1024
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg"}
USER_AGENT = "facesynth-digiface-openxlab/1.0"


def _fmt_size(size: float) -> str:
    for unit in ("B", "KiB", "MiB", "GiB"):
        if abs(size) < 1024 or unit == "GiB":
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} GiB"


class RangeStream(io.RawIOBase):
    """Sequential read-only stream over an HTTP resource using Range requests.

    Bytes already fetched are cached in ``part_path`` (append-only).  A new run
    replays that prefix from disk and only requests the remainder, which makes
    interrupted downloads resumable without re-downloading 2.9 GB.
    """

    def __init__(
        self,
        resolve_url: str,
        part_path: Path,
        *,
        chunk: int = FETCH_CHUNK,
        timeout: float = 90.0,
        log=print,
    ) -> None:
        self.resolve_url = resolve_url
        self.part_path = Path(part_path)
        self.part_path.parent.mkdir(parents=True, exist_ok=True)
        self.chunk = int(chunk)
        self.timeout = float(timeout)
        self.log = log
        self._pos = 0
        self._disk_len = 0
        self._total: int | None = None
        self._cdn_url: str | None = None
        self._buf = b""
        self._buf_off = 0
        self._eof = False
        self._read_fh = None
        self._write_fh = None
        self._prepare_disk()

    # -- disk cache ---------------------------------------------------------
    def _prepare_disk(self) -> None:
        if self.part_path.is_file():
            self._disk_len = self.part_path.stat().st_size
        self._read_fh = self.part_path.open("rb") if self._disk_len else None
        self._write_fh = self.part_path.open("ab")
        if self._disk_len:
            self.log(f"[part] resuming from {_fmt_size(self._disk_len)} already downloaded")

    def close(self) -> None:  # noqa: D401 - io API
        for fh in (self._read_fh, self._write_fh):
            if fh is not None:
                try:
                    fh.close()
                except OSError:
                    pass
        self._read_fh = self._write_fh = None
        super().close()

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return False

    # -- HTTP range fetching ------------------------------------------------
    def _resolve_cdn(self) -> str:
        req = urllib.request.Request(self.resolve_url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            final = resp.geturl()
            length = resp.headers.get("Content-Length")
            if self._total is None and length and length.isdigit():
                self._total = int(length)
        # urllib follows the 302 to the signed CDN URL; geturl() is the final URL.
        return final

    def _fetch_next(self) -> bool:
        """Fetch the next chunk at ``_disk_len``; return False on EOF."""

        if self._eof:
            return False
        last_error: Exception | None = None
        for attempt in range(6):
            try:
                if self._cdn_url is None:
                    self._cdn_url = self._resolve_cdn()
                start = self._disk_len
                end = start + self.chunk - 1
                headers = {"User-Agent": USER_AGENT, "Range": f"bytes={start}-{end}"}
                req = urllib.request.Request(self._cdn_url, headers=headers)
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    status = getattr(resp, "status", 206)
                    content_range = resp.headers.get("Content-Range")
                    if content_range and "/" in content_range:
                        total = content_range.rsplit("/", 1)[1]
                        if total.isdigit():
                            self._total = int(total)
                    if status not in (200, 206):
                        raise urllib.error.HTTPError(
                            self._cdn_url,
                            500,
                            f"unexpected HTTP status {status}",
                            resp.headers,
                            None,
                        )
                    if status == 200 and start > 0:
                        # Server ignored Range: cannot continue sequentially safely.
                        raise urllib.error.HTTPError(
                            self._cdn_url, 500, "server ignored Range request", resp.headers, None
                        )
                    data = resp.read(self.chunk)
            except urllib.error.HTTPError as exc:
                last_error = exc
                if exc.code in (401, 403):
                    # Signed CDN URL expired or refused: re-resolve once.
                    self._cdn_url = None
                time.sleep(min(2.0 * (attempt + 1), 10.0))
                continue
            except (urllib.error.URLError, OSError) as exc:
                last_error = exc
                self._cdn_url = None
                time.sleep(min(2.0 * (attempt + 1), 10.0))
                continue
            if not data:
                self._eof = True
                return False
            assert self._write_fh is not None
            self._write_fh.write(data)
            self._write_fh.flush()
            self._buf = data
            self._buf_off = start
            self._disk_len = start + len(data)
            if self._total is not None and self._disk_len >= self._total:
                self._eof = True
            return True
        raise RuntimeError(f"download failed after retries: {last_error}") from last_error

    # -- io.RawIOBase-ish read API -----------------------------------------
    def read(self, size: int = -1) -> bytes:  # type: ignore[override]
        # Streaming semantics: never try to materialise the whole 24.7 GB tar for size=-1.
        want_total = COPY_CHUNK if (size is None or size < 0) else int(size)
        out = bytearray()
        while len(out) < want_total:
            want = min(want_total - len(out), COPY_CHUNK)
            pos = self._pos
            if self._buf_off <= pos < self._buf_off + len(self._buf):
                offset = pos - self._buf_off
                take = min(want, len(self._buf) - offset)
                out += self._buf[offset : offset + take]
                self._pos += take
                continue
            if pos < self._disk_len and self._read_fh is not None:
                self._read_fh.seek(pos)
                block = self._read_fh.read(min(want, self._disk_len - pos))
                if block:
                    out += block
                    self._pos += len(block)
                    continue
            if self._eof or not self._fetch_next():
                break
        return bytes(out)

    def readinto(self, buffer) -> int:  # type: ignore[override]
        data = self.read(len(memoryview(buffer)))
        n = len(data)
        memoryview(buffer)[:n] = data
        return n


def _copy_with_progress(src, sink, total: int, label: str, log=print) -> int:
    done = 0
    started = time.monotonic()
    last = started
    while True:
        block = src.read(COPY_CHUNK)
        if not block:
            break
        sink.write(block)
        done += len(block)
        now = time.monotonic()
        if now - last >= 3.0 or done == total:
            last = now
            elapsed = max(now - started, 1e-6)
            speed = done / elapsed
            pct = (done / total * 100) if total else 0.0
            eta = (total - done) / speed if speed > 0 and total else 0.0
            log(
                f"  {label}: {pct:5.1f}% {_fmt_size(done)} / {_fmt_size(total)} "
                f"({_fmt_size(speed)}/s, ETA {eta:4.0f}s)"
            )
    return done


def stream_inner_zip(
    *,
    resolve_url: str,
    zip_name: str,
    dest_zip: Path,
    part_path: Path,
    log=print,
) -> Path:
    """Stream the tar.gz prefix until ``zip_name`` is extracted to ``dest_zip``."""

    if dest_zip.is_file() and zipfile.is_zipfile(dest_zip):
        log(f"[zip] existing archive reused: {dest_zip} ({_fmt_size(dest_zip.stat().st_size)})")
        return dest_zip
    stream = RangeStream(resolve_url, part_path, log=log)
    try:
        log(f"[stream] opening tar.gz from OpenXLab mirror (member: {zip_name})")
        tmp = dest_zip.with_suffix(dest_zip.suffix + ".partial")
        tmp.parent.mkdir(parents=True, exist_ok=True)
        found = False
        with tarfile.open(fileobj=stream, mode="r|gz") as tf:
            for member in tf:
                if not member.isfile():
                    continue
                log(f"[tar] member {member.name} ({_fmt_size(member.size)})")
                if not member.name.endswith(zip_name):
                    continue
                source = tf.extractfile(member)
                if source is None:
                    raise RuntimeError(f"cannot read member {member.name}")
                tmp.unlink(missing_ok=True)
                with tmp.open("wb") as sink:
                    copied = _copy_with_progress(source, sink, member.size, zip_name, log=log)
                if copied != member.size:
                    raise RuntimeError(f"short read for {member.name}: {copied} != {member.size}")
                tmp.replace(dest_zip)
                found = True
                break
        if not found:
            raise RuntimeError(f"member {zip_name} was not found in the tar stream")
    finally:
        stream.close()
    if not zipfile.is_zipfile(dest_zip):
        raise RuntimeError(f"{dest_zip} is not a valid zip file")
    log(f"[zip] saved {dest_zip} ({_fmt_size(dest_zip.stat().st_size)})")
    return dest_zip


def _zip_identity_map(zf: zipfile.ZipFile) -> dict[str, list[str]]:
    """Group image members by identity folder (layout-tolerant)."""

    images = [
        name
        for name in zf.namelist()
        if not name.endswith("/") and Path(name).suffix.lower() in IMAGE_SUFFIXES
    ]
    if not images:
        raise RuntimeError("zip archive contains no images")
    groups: dict[str, list[str]] = {}
    for name in images:
        parent = str(Path(name).parent)
        if parent in (".", ""):
            stem = Path(name).stem
            key = re.split(r"[_\-.]", stem)[0]
        else:
            key = Path(parent).name
        groups.setdefault(key, []).append(name)
    return groups


def _identity_sort_key(key: str):
    return (0, int(key), "") if key.isdigit() else (1, 0, key)


def extract_subset(
    zip_path: Path,
    *,
    out_dir: Path,
    identities: int,
    images_per_id: int,
    verify: bool = False,
    log=print,
) -> dict[str, object]:
    out_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf:
        if verify:
            log("[verify] testing zip CRCs (reads the whole archive) ...")
            bad = zf.testzip()
            if bad is not None:
                raise RuntimeError(f"zip CRC failure in {bad}")
            log("[verify] CRC ok")
        groups = _zip_identity_map(zf)
        keys = sorted(groups, key=_identity_sort_key)
        chosen = keys[: int(identities)]
        if len(chosen) < int(identities):
            raise RuntimeError(f"zip has only {len(keys)} identities, requested {identities}")
        log(f"[extract] {len(groups)} identities in archive; taking first {len(chosen)}")
        total_files = 0
        for key in chosen:
            members = sorted(groups[key], key=lambda n: Path(n).name)
            count = min(int(images_per_id), len(members))
            if count == len(members):
                picks = members
            else:
                step = len(members) / count
                picks = [members[int(i * step)] for i in range(count)]
            target_dir = out_dir / key
            target_dir.mkdir(parents=True, exist_ok=True)
            for index, member in enumerate(picks):
                target = target_dir / f"{index:02d}{Path(member).suffix.lower()}"
                if target.is_file() and target.stat().st_size > 0:
                    total_files += 1
                    continue
                with zf.open(member) as source, target.open("wb") as sink:
                    shutil.copyfileobj(source, sink, COPY_CHUNK)
                total_files += 1
        log(f"[extract] wrote {total_files} images for {len(chosen)} identities -> {out_dir}")
    return {"identities": len(chosen), "images": total_files, "out_dir": str(out_dir)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--zip-name", default=DEFAULT_ZIP_NAME, help="tar member to extract")
    parser.add_argument(
        "--dest",
        default="data/raw/digiface",
        help="output root (default: data/raw/digiface; identity folders go here)",
    )
    parser.add_argument(
        "--archive-dir", default=None, help="where to keep the inner zip (default: --dest)"
    )
    parser.add_argument(
        "--identities", type=int, default=120, help="how many identities to extract"
    )
    parser.add_argument(
        "--images-per-id", type=int, default=12, help="images per identity to extract"
    )
    parser.add_argument("--verify", action="store_true", help="run zip CRC test before extracting")
    parser.add_argument("--keep-archive", action="store_true", help="keep the 2.9 GB inner zip")
    parser.add_argument("--keep-part", action="store_true", help="keep the outer .part cache")
    parser.add_argument("--resolve-url", default=RESOLVE_URL, help="dataset resolve URL override")
    args = parser.parse_args(argv)

    dest = Path(args.dest)
    archive_dir = Path(args.archive_dir) if args.archive_dir else dest
    archive_dir.mkdir(parents=True, exist_ok=True)
    part_path = archive_dir / ("_DigiFace1M.tar.gz.part")
    dest_zip = archive_dir / args.zip_name

    stream_inner_zip(
        resolve_url=args.resolve_url,
        zip_name=args.zip_name,
        dest_zip=dest_zip,
        part_path=part_path,
    )
    result = extract_subset(
        dest_zip,
        out_dir=dest,
        identities=args.identities,
        images_per_id=args.images_per_id,
        verify=args.verify,
    )
    if not args.keep_archive:
        dest_zip.unlink(missing_ok=True)
        print(f"[cleanup] removed {dest_zip} (use --keep-archive to keep it)")
    if not args.keep_part:
        part_path.unlink(missing_ok=True)
        print(f"[cleanup] removed {part_path} (use --keep-part to keep it)")
    print(
        f"\nDone: {result['identities']} identities, {result['images']} images in {result['out_dir']}"
    )
    print("\nNext steps (PowerShell, inside facesynth):")
    print(
        "  .\\.venv\\Scripts\\python.exe -m facesynth import --source digiface "
        f"--root {dest.as_posix()} --preset digiface-1200"
    )
    print(
        "  .\\.venv\\Scripts\\python.exe -m facesynth eval --manifest "
        f"{dest.as_posix()}/manifest.json --model arcface_r50 "
        "--model-path models/buffalo_l/w600k_r50.onnx --run-id digiface-1200"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
