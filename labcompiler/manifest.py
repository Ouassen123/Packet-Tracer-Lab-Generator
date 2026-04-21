from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .models import Lab


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write_manifest(out_dir: Path, lab: Lab) -> None:
    manifest_path = out_dir / "manifest.json"

    files: list[dict] = []
    for p in out_dir.rglob("*"):
        if not p.is_file():
            continue
        if p == manifest_path:
            continue

        rel = p.relative_to(out_dir).as_posix()
        files.append(
            {
                "path": rel,
                "bytes": p.stat().st_size,
                "sha256": _sha256_file(p),
            }
        )

    files.sort(key=lambda x: x["path"])

    payload = {
        "meta": {
            "lab_id": lab.meta.get("lab_id", ""),
            "version": lab.meta.get("version", ""),
            "generated_at": lab.meta.get("generated_at", ""),
            "family": lab.requirements.get("family", ""),
        },
        "hash": {"algorithm": "sha256"},
        "files": files,
    }

    manifest_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
