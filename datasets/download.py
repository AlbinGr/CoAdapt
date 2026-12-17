"""Fetch and verify the raw dataset releases pinned by source.json."""

import argparse
import hashlib
import json
import os
import re
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

DATASETS = Path(__file__).resolve().parent
SEGMENT = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]*")


def source_segment(value: str) -> str:
    if not SEGMENT.fullmatch(value):
        raise ValueError(f"invalid source path component: {value!r}")
    return value


def verify(path: Path, expected: str) -> None:
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"SHA-256 mismatch for {path.name}: expected {expected}, got {actual}")


def fetch(path: Path, digest: str, url: str | None, supplied: Path | None) -> None:
    if path.exists():
        verify(path, digest)
        print(f"Verified {path}", flush=True)
        return
    if supplied is None and url is None:
        raise ValueError(f"{path.name} requires authorized local files supplied with --files")

    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    print(f"{'Copying' if supplied is not None else 'Downloading'} {path.name}", flush=True)
    with TemporaryDirectory(dir=path.parent) as temporary:
        pending = Path(temporary) / path.name
        if supplied is not None:
            shutil.copyfile(supplied / path.name, pending)
        elif url is not None:
            request = Request(url, headers={"User-Agent": "CoAdapt-dataset-downloader"})
            with urlopen(request, timeout=60) as stream, pending.open("wb") as output:
                shutil.copyfileobj(stream, output)
        verify(pending, digest)
        pending.chmod(0o600)
        pending.replace(path)
    print(f"Saved {path}", flush=True)


def main() -> None:
    sources = {path.parent.name: path for path in sorted(DATASETS.glob("*/source.json"))}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "datasets", nargs="*", metavar="DATASET",
        help=f"Default: public short-answer releases and bundled data; archives are opt-in. "
             f"Choices: {', '.join(sources)}.",
    )
    parser.add_argument(
        "--data-home", type=Path, default=os.environ.get("COADAPT_HOME") or DATASETS,
        help="Data root containing raw/ and archives/ (default: COADAPT_HOME or datasets/).",
    )
    parser.add_argument("--files", type=Path, help="Authorized local files for one external dataset.")
    args = parser.parse_args()
    if args.files is not None and len(args.datasets) != 1:
        parser.error("--files requires exactly one dataset")
    for dataset in args.datasets:
        if dataset not in sources:
            parser.error(f"unknown dataset {dataset!r}; choose from {', '.join(sources)}")

    data_home = args.data_home.expanduser()
    for dataset in args.datasets or sources:
        manifest = sources[dataset]
        try:
            source = json.loads(manifest.read_text(encoding="utf-8"))
            if source["schema_version"] != 1 or source["dataset_id"] != dataset or not source["files"]:
                raise ValueError(f"invalid source manifest: {manifest}")
            files = source["files"]
            kind = source["source_kind"]
            if kind == "synthetic":
                if args.files is not None:
                    raise ValueError("bundled datasets do not accept --files")
                for name in files.values():
                    path = manifest.parent / source_segment(name)
                    if not path.is_file():
                        raise FileNotFoundError(f"bundled file missing: {path}")
                    print(f"Bundled {path}", flush=True)
                continue
            if kind not in ("external", "archive"):
                raise ValueError(f"unsupported source kind: {kind}")
            if kind == "archive" and not args.datasets:
                print(f"Skipping {dataset}: archive requires an explicit dataset ID", flush=True)
                continue
            if not args.datasets and any(asset["url"] is None for asset in files.values()):
                print(f"Skipping {dataset}: requires authorized local files (--files)", flush=True)
                continue
            revision = source_segment(source["source_revision"])
            storage = "archives" if kind == "archive" else "raw"
            destination = (data_home / storage / dataset / revision).resolve()
            if destination.is_relative_to(DATASETS.parent) and not destination.is_relative_to(DATASETS / storage):
                raise ValueError(f"inside the repository, dataset files must go under datasets/{storage}/")
            for name, asset in files.items():
                path = destination / source_segment(name)
                digest, url = asset["sha256"], asset["url"]
                if not re.fullmatch(r"[a-f0-9]{64}", digest):
                    raise ValueError(f"invalid SHA-256 in manifest for {name}")
                if url is not None and urlsplit(url).scheme != "https":
                    raise ValueError(f"expected an HTTPS source URL for {name}")
                fetch(path, digest, url, args.files)
        except (OSError, ValueError, KeyError, TypeError) as error:
            parser.exit(1, f"{dataset}: {error}\n")


if __name__ == "__main__":
    main()

