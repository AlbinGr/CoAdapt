import hashlib
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


class DatasetDownloadTests(unittest.TestCase):
    def test_archive_requires_explicit_selection_and_stays_outside_raw(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            datasets = root / "datasets"
            source = datasets / "example"
            source.mkdir(parents=True)
            script = datasets / "download.py"
            shutil.copyfile(Path(__file__).resolve().parents[1] / "datasets" / "download.py", script)
            payload = b"local fixture"
            (source / "source.json").write_text(json.dumps({
                "schema_version": 1, "source_kind": "archive", "dataset_id": "example",
                "source_revision": "v1", "files": {
                    "fixture.zip": {"url": None, "sha256": hashlib.sha256(payload).hexdigest()},
                },
            }), encoding="utf-8")
            files = root / "supplied"
            files.mkdir()
            (files / "fixture.zip").write_bytes(payload)

            command = [sys.executable, str(script), "--data-home", str(datasets)]
            default = subprocess.run(command, check=True, capture_output=True, text=True)
            self.assertIn("archive requires an explicit dataset ID", default.stdout)
            self.assertFalse((datasets / "archives").exists())

            subprocess.run([*command, "example", "--files", str(files)], check=True, capture_output=True)
            self.assertEqual((datasets / "archives/example/v1/fixture.zip").read_bytes(), payload)
            self.assertFalse((datasets / "raw").exists())
