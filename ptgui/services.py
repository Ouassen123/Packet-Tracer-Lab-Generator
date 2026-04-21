from __future__ import annotations

import json
from pathlib import Path

from labcompiler.exporter import export_bundle
from labcompiler.generator import generate_lab
from labcompiler.preflight import run_preflight
from labcompiler.synthesizer import synthesize_configs

from .models import ExportResult, PreviewModel


class LabCompilerService:
    def build_spec(
        self,
        *,
        family: str,
        seed: int,
        vlan_count: int,
        pcs_per_vlan: int,
        branches: int,
    ) -> dict:
        roles = [
            {"name": f"VLAN{i}", "hosts": {"default": pcs_per_vlan}} for i in range(1, vlan_count + 1)
        ]

        spec: dict = {
            "seed": seed,
            "family": family,
            "lab_name": f"{family} - {vlan_count} VLANs - {pcs_per_vlan} PCs/VLAN",
            "roles": roles,
        }

        if family == "hq_branch_wan":
            spec["branches"] = branches

        return spec

    def preview(self, spec: dict) -> PreviewModel:
        lab = generate_lab(spec)
        device_counts: dict[str, int] = {}
        for d in lab.devices:
            device_counts[d.type] = device_counts.get(d.type, 0) + 1

        summary = {
            "meta": lab.meta,
            "requirements": lab.requirements,
            "device_counts": device_counts,
            "role_vlan_mapping": [m.__dict__ for m in lab.role_vlan_mapping],
            "sites": sorted({row.get("site") for row in lab.ip_plan if row.get("site")}),
            "subnets": lab.ip_plan,
        }

        return PreviewModel(summary_text=json.dumps(summary, indent=2, sort_keys=True))

    def export(self, spec: dict, out_dir: Path, overwrite: bool, progress_cb=None) -> ExportResult:
        if progress_cb:
            progress_cb("Generating lab...")
        lab = generate_lab(spec)

        if progress_cb:
            progress_cb("Running preflight...")
        preflight_report = run_preflight(lab)

        if progress_cb:
            progress_cb("Synthesizing configs...")
        configs = synthesize_configs(lab)

        if progress_cb:
            progress_cb("Writing bundle...")
        bundle_path = export_bundle(
            lab=lab,
            preflight_report=preflight_report,
            configs=configs,
            out_dir=out_dir,
            overwrite=overwrite,
        )

        if progress_cb:
            progress_cb("Loading manifest...")
        manifest_path = out_dir / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        return ExportResult(bundle_path=str(bundle_path), manifest=manifest)
