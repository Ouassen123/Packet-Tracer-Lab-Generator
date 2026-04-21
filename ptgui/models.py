from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PreviewModel:
    summary_text: str


@dataclass(frozen=True)
class ExportResult:
    bundle_path: str
    manifest: dict
