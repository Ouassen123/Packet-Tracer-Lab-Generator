from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from labcompiler.exporter import export_bundle
from labcompiler.generator import generate_lab
from labcompiler.preflight import run_preflight
from labcompiler.synthesizer import synthesize_configs


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _p(bundle_root: Path, posix_rel: str) -> Path:
    return Path(bundle_root, *posix_rel.split("/"))


class TestExportBundleManifest(unittest.TestCase):
    def test_export_bundle_required_paths_and_manifest_integrity(self) -> None:
        spec = {
            "seed": 7,
            "family": "small_office",
            "lab_name": "export-test-small-office",
            "roles": [
                {"name": "Sales", "hosts": {"default": 2}},
                {"name": "HR", "hosts": {"default": 2}},
            ],
            "cables": {"access": "straight-through", "trunk": "straight-through", "wan": "straight-through"},
        }

        lab = generate_lab(spec)
        preflight_report = run_preflight(lab)
        configs = synthesize_configs(lab)

        with tempfile.TemporaryDirectory() as td:
            bundle_root = Path(td) / "bundle"
            export_bundle(
                lab=lab,
                preflight_report=preflight_report,
                configs=configs,
                out_dir=bundle_root,
                overwrite=False,
            )

            required_paths = [
                "manifest.json",
                "lab.json",
                "README.txt",
                "docs/START-HERE.txt",
                "docs/TROUBLESHOOTING.txt",
                "topology/diagram.svg",
                "topology/nodes.csv",
                "topology/links.csv",
                "addressing/ip-plan.csv",
                "addressing/vlan-plan.csv",
                "addressing/trunk-plan.csv",
                "addressing/role-vlan-mapping.csv",
                "validation/checklist.json",
                "validation/ping-matrix.csv",
                "validation/preflight-report.json",
                "wan/wan-port-map.csv",
            ]

            for rel in required_paths:
                with self.subTest(path=rel):
                    self.assertTrue(_p(bundle_root, rel).exists())

            final_dir = bundle_root / "configs" / "final"
            self.assertTrue(final_dir.exists())
            final_files = [p.name for p in final_dir.glob("*.txt")]
            self.assertTrue(any(n.startswith("R_") for n in final_files))
            self.assertTrue(any(n.startswith("S_") for n in final_files))

            manifest_path = bundle_root / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

            self.assertIn("meta", manifest)
            self.assertIn("hash", manifest)
            self.assertEqual((manifest.get("hash") or {}).get("algorithm"), "sha256")
            files = manifest.get("files")
            self.assertIsInstance(files, list)

            paths_listed = [str(item.get("path", "")) for item in files]
            self.assertNotIn("manifest.json", paths_listed)

            for item in files:
                rel = str(item.get("path", ""))
                with self.subTest(manifest_entry=rel):
                    target = _p(bundle_root, rel)
                    self.assertTrue(target.exists())
                    self.assertEqual(int(item.get("bytes")), target.stat().st_size)
                    self.assertEqual(str(item.get("sha256")), _sha256_file(target))


if __name__ == "__main__":
    unittest.main()
