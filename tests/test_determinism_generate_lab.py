from __future__ import annotations

import json
import unittest
from dataclasses import asdict
from typing import Any

from labcompiler.generator import generate_lab


def _canonical(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _canonical(v) for k, v in sorted(obj.items(), key=lambda kv: kv[0])}

    if isinstance(obj, list):
        canon_items = [_canonical(x) for x in obj]
        # Sort by a stable JSON key to avoid ordering noise.
        return sorted(canon_items, key=lambda x: json.dumps(x, sort_keys=True, ensure_ascii=False))

    return obj


def _lab_snapshot(lab) -> dict:
    meta = dict(lab.meta)
    meta.pop("generated_at", None)

    checklist = dict(lab.checklist)
    checklist_meta = dict(checklist.get("meta", {}) or {})
    checklist_meta.pop("generated_at", None)
    checklist["meta"] = checklist_meta

    snap = {
        "meta": meta,
        "requirements": dict(lab.requirements),
        "devices": [asdict(d) for d in lab.devices],
        "links": [asdict(l) for l in lab.links],
        "role_vlan_mapping": [asdict(m) for m in lab.role_vlan_mapping],
        "vlan_plan": list(lab.vlan_plan),
        "trunk_plan": list(lab.trunk_plan),
        "wan_port_map": list(lab.wan_port_map),
        "ospf_plan": list(lab.ospf_plan),
        "ip_plan": list(lab.ip_plan),
        "checklist": checklist,
        "ping_matrix": list(lab.ping_matrix),
    }

    return _canonical(snap)


class TestGenerateLabDeterminism(unittest.TestCase):
    def test_small_office_deterministic(self) -> None:
        spec = {
            "seed": 7,
            "family": "small_office",
            "lab_name": "determinism-small-office",
            "roles": [
                {"name": "Sales", "hosts": {"default": 2}},
                {"name": "HR", "hosts": {"default": 2}},
                {"name": "IT", "hosts": {"default": 2}},
            ],
            "cables": {"access": "straight-through", "trunk": "straight-through", "wan": "straight-through"},
        }

        a = _lab_snapshot(generate_lab(spec))
        b = _lab_snapshot(generate_lab(spec))
        self.assertEqual(a, b)

    def test_hq_branch_wan_deterministic(self) -> None:
        spec = {
            "seed": 42,
            "family": "hq_branch_wan",
            "branches": 2,
            "lab_name": "determinism-hq-branches",
            "roles": [
                {"name": "Sales", "hosts": {"default": 2}},
                {"name": "HR", "hosts": {"default": 2}},
            ],
            "cables": {"access": "straight-through", "trunk": "straight-through", "wan": "straight-through"},
        }

        a = _lab_snapshot(generate_lab(spec))
        b = _lab_snapshot(generate_lab(spec))
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
