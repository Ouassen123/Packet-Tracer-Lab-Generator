from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .exporter import export_bundle
from .generator import generate_lab
from .preflight import run_preflight
from .synthesizer import synthesize_configs


@dataclass(frozen=True)
class CompileResult:
    bundle_path: Path


def compile_from_spec_file(spec_path: Path, out_dir: Path, overwrite: bool = False) -> CompileResult:
    spec = json.loads(spec_path.read_text(encoding="utf-8"))

    lab = generate_lab(spec)
    preflight_report = run_preflight(lab)

    configs = synthesize_configs(lab)

    bundle_path = export_bundle(
        lab=lab,
        preflight_report=preflight_report,
        configs=configs,
        out_dir=out_dir,
        overwrite=overwrite,
    )
    return CompileResult(bundle_path=bundle_path)


def compile_from_spec_dict(spec: dict, out_dir: Path, overwrite: bool = False) -> CompileResult:
    lab = generate_lab(spec)
    preflight_report = run_preflight(lab)

    configs = synthesize_configs(lab)

    bundle_path = export_bundle(
        lab=lab,
        preflight_report=preflight_report,
        configs=configs,
        out_dir=out_dir,
        overwrite=overwrite,
    )
    return CompileResult(bundle_path=bundle_path)
