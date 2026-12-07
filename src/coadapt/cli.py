"""Repository command line entry point."""

import argparse
import sys
from collections import Counter
from pathlib import Path

from pydantic import ValidationError
from tqdm import tqdm

from coadapt.dataset_sources import fetch
from coadapt.datasets import approve_draft, check_draft, data_home, import_source, read_source


def _run_source(args: argparse.Namespace, path: Path, home: Path) -> None:
    source = read_source(path)
    if args.command == "download":
        for asset in fetch(source, home, args.files).values():
            print(asset)
    else:
        print(f"{source.dataset_id}: {import_source(path, home, args.files)}")


def _report_failure(error: Exception) -> None:
    if isinstance(error, ValidationError):
        for issue in error.errors(include_input=False, include_context=False, include_url=False):
            location = ".".join(str(part) for part in issue["loc"])
            print(f"{location or 'record'}: {issue['type']}", file=sys.stderr)
    else:
        print(str(error), file=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(prog="coadapt")
    data = parser.add_subparsers(dest="area", required=True).add_parser("data", help="Prepare datasets")
    data.add_argument("--home", type=Path, help="Override COADAPT_HOME")
    sub = data.add_subparsers(dest="command", required=True)
    for name in ("download", "import"):
        command = sub.add_parser(name)
        command.add_argument("--source", type=Path, required=True)
        command.add_argument("--files", type=Path, help="Directory of authorized local source files")
    batch = sub.add_parser("batch", help="Download and process all public sources")
    batch.add_argument("--catalog", type=Path, default=Path("datasets"))
    check = sub.add_parser("check", help="Refresh a draft's missing-field report")
    check.add_argument("--draft", type=Path, required=True)
    approve = sub.add_parser("approve", help="Publish a complete and reviewed draft")
    approve.add_argument("--draft", type=Path, required=True)
    approve.add_argument("--version", required=True)
    approve.add_argument("--reviewer", required=True)
    approve.add_argument("--rights", help="Data-use approval reference for an external source")
    args = parser.parse_args()
    home = data_home(args.home)
    try:
        if args.command in {"download", "import"}:
            _run_source(args, args.source, home)
        elif args.command == "batch":
            return _batch(args.catalog, home)
        elif args.command == "check":
            print(dict(Counter(issue["reason"] for issue in check_draft(args.draft))))
        else:
            print(approve_draft(args.draft, home, args.version, args.reviewer, args.rights))
    except (ValueError, OSError) as error:
        _report_failure(error)
        return 1
    return 0


def _batch(catalog: Path, home: Path) -> int:
    paths = sorted(catalog.glob("*/source.json"))
    if not paths:
        raise ValueError(f"no dataset manifests found in {catalog}")
    failures = 0
    for path in tqdm(paths, desc="Datasets", unit="dataset", disable=None):
        try:
            source = read_source(path)
            if source.source_kind == "external" and any(asset.url is None for asset in source.files.values()):
                tqdm.write(f"{source.dataset_id}: requires authorized local files")
                continue
            tqdm.write(f"{source.dataset_id}: {import_source(path, home)}")
        except (ValueError, OSError) as error:
            failures += 1
            _report_failure(error)
    return int(failures > 0)


if __name__ == "__main__":
    raise SystemExit(main())
