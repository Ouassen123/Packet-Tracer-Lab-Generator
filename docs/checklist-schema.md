# v0 Checklist Schema (validation/checklist.json)

This document defines the **v0 JSON schema** for the exported validation checklist:

- Bundle path: `validation/checklist.json`
- Producer: `labcompiler/generator.py` (builds checklist dict)
- Exporter: `labcompiler/exporter.py` (writes file)
- Consumer: `ptgui/main_window.py` (Validation tab)

The checklist is a student-facing guide that explains **what to verify in Packet Tracer**, where to run commands, what output to expect, and how to troubleshoot.

---

## 1. Authoritative code references
- `labcompiler/generator.py` (creates `checklist`)
- `labcompiler/exporter.py` (writes JSON to `validation/checklist.json`)
- `ptgui/main_window.py`
  - `_load_validation()` (reads `sections[*].title/id` and `items[*].title/id`)
  - `_on_validation_item_changed()` (reads optional detail fields)

---

## 2. Top-level structure

### 2.1 Required top-level keys
The checklist JSON is an object with:
- `meta` (object)
- `context` (object)
- `sections` (array)

Example (shape only):
```json
{
  "meta": {"version": "0.1", "lab_id": "..."},
  "context": {"family": "small_office", "branches": 0},
  "sections": []
}
```

---

## 3. `meta` object

### 3.1 Purpose
Describes the generated checklist and ties it to a specific lab instance.

### 3.2 Fields (v0)
- `lab_id` (string)
  - Stable ID of the lab.
- `lab_name` (string)
  - Human-readable lab name.
- `seed` (integer)
  - Seed used for generation.
- `generated_at` (string)
  - ISO-8601 timestamp (UTC). Example: `2026-04-17T09:42:43Z`.
- `version` (string)
  - Checklist schema/content version. v0 emits `"0.1"`.

---

## 4. `context` object

### 4.1 Purpose
Summarizes environment assumptions the checklist is written for.

### 4.2 Fields (v0)
- `family` (string)
  - `"small_office"` or `"hq_branch_wan"`
- `branches` (integer)
  - For `small_office`, generator emits `0`.
  - For `hq_branch_wan`, generator emits the configured branch count.
- `wan_subnet` (string)
  - WAN subnet CIDR for WAN family; empty string for small office.
- `ospf` (object)
  - `process_id` (integer)
  - `area` (integer)

---

## 5. `sections[]`

### 5.1 Purpose
Each section groups a set of related validation items (e.g., cabling, VLANs, DHCP, OSPF).

### 5.2 Section schema (v0)
Each section is an object:
- `id` (string)
- `title` (string)
- `items` (array)

Example:
```json
{
  "id": "vlan_trunk",
  "title": "VLAN & Trunk Checks",
  "items": []
}
```

---

## 6. Checklist items (`sections[*].items[*]`)

### 6.1 Minimum required fields (UI display)
The UI uses these fields to populate the tree:
- `id` (string)
- `title` (string)

If other fields are missing, the UI should behave gracefully (treat as empty).

### 6.2 Optional-but-recommended fields (v0 generator emits these)

- `why_it_matters` (string)
  - Short explanation of the failure mode this check prevents.

- `where_to_run` (object)
  - Recommended keys:
    - `device` (string) — device name (e.g., `S_SO`, `R_HQ`, `S_WAN`)
    - `type` (string) — `switch` | `router` | `pc`

- `commands` (array of strings)
  - CLI commands the student should run in Packet Tracer.
  - May be empty (e.g., ping matrix is documented as a CSV instead).

- `expected_output_files` (array of strings)
  - Paths to expected-output text files.
  - **Path semantics**:
    - Treated as **relative to the bundle root**.
    - May contain forward slashes (e.g., `validation/expected-outputs/R_SO_show-ip-route-ospf.txt`).
    - The UI effectively does: `bundle_path / <expected_output_file>`.
  - May be empty.

- `common_failures` (array of strings)
  - Common mistakes students make.
  - May be empty.

- `next_steps` (array of strings)
  - What to check next if the item fails.
  - May be empty.

### 6.3 Item example (realistic)
```json
{
  "id": "S_SO_trunk_allows_all_role_vlans",
  "title": "Trunk allows all role VLANs on S_SO",
  "why_it_matters": "Missing VLANs on the trunk breaks router-on-a-stick inter-VLAN routing.",
  "where_to_run": {"device": "S_SO", "type": "switch"},
  "commands": ["show interfaces trunk"],
  "expected_output_files": [
    "validation/expected-outputs/S_SO_show-interfaces-trunk.txt"
  ],
  "common_failures": ["Allowed VLAN list missing a required VLAN"],
  "next_steps": [
    "Compare against addressing/trunk-plan.csv and addressing/vlan-plan.csv"
  ]
}
```

---

## 7. Versioning policy (v0)
- `meta.version` is the schema/content version.
- v0 currently emits `"0.1"`.
- If the checklist structure changes incompatibly (e.g., rename keys), bump `meta.version` and update the UI consumer accordingly.

---

## 8. Pointers to real examples in this repo
Generated bundles (examples) include:
- `out/bundle-ui/validation/checklist.json`
- `out/bundle-small-office/validation/checklist.json`
- `out/bundle-hq-2branches/validation/checklist.json`
- `out/bundle-hq-wan/validation/checklist.json`
