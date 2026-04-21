# v0 Spec Contract (Input Schema) — Packet Tracer Lab Generator

This document defines the **authoritative v0 JSON spec contract** consumed by `labcompiler.generator._normalize_spec()` and `labcompiler.generator.generate_lab()`.

It is intended for:
- The desktop UI (`ptgui`)
- The CLI (`python -m labcompiler compile ...`)
- Future exporters (e.g., `.pkt`)

---

## 1. Authoritative code references
- `labcompiler/generator.py`
  - `_normalize_spec(spec)` (schema normalization + defaults)
  - `generate_lab(spec)` (constraints + Lab generation)
- `ptgui/services.py` (`LabCompilerService.build_spec`) (UI -> spec builder)
- `ptgui/main_window.py` (`MainWindow._build_spec`) (UI-only input constraint)
- `labcompiler/cli.py` (CLI entry)

---

## 2. High-level rules
- The spec is a **JSON object**.
- Unknown extra keys are currently ignored by the generator (contract consumers should avoid relying on that).
- The generator normalizes inputs and applies defaults; see **Defaults & normalization**.

---

## 3. Schema (field-by-field)

### 3.1 Top-level fields

| Field | Type | Required | Allowed / Notes |
|---|---:|---:|---|
| `seed` | integer | optional | Default `0`. Used for stable lab identity and deterministic generation. |
| `family` | string | optional | One of: `"small_office"`, `"hq_branch_wan"`. Default `"hq_branch_wan"` if missing. |
| `branches` | integer | optional | Only meaningful for `hq_branch_wan`. Must be `1..5` for WAN family. For `small_office`, generator forces `branches=0`. Default `1` if missing while in WAN family. |
| `roles` | array | optional | List of role definitions (see below). If missing, defaults to `[{"name":"Sales"},{"name":"HR"}]`. |
| `lab_name` | string | optional | Default `"Generated Packet Tracer Lab"`. |
| `cables` | object | optional | Cable-type preferences (see below). |

### 3.2 `roles` field
`roles` can be either:
- A list of strings, e.g. `"Sales"`
- A list of objects with at least a `name` field

Role object format:

| Field | Type | Required | Notes |
|---|---:|---:|---|
| `name` | string | required | Role/department label. Trimmed. Case is preserved in output artifacts, but role ordering is case-insensitive. |
| `hosts` | object | optional | Map controlling host counts per site. Defaults to `{}`.

`hosts` behavior (used by generator when creating PCs):
- If `hosts` is not an object, host count defaults to `2`.
- Host count is selected by:
  1. `hosts[site]` if present (e.g., `"HQ"`, `"BR1"`, `"SO"`)
  2. Else `hosts["default"]` if present
  3. Else default `2`
- Host count is converted to int; invalid values fall back to `2`.

### 3.3 `cables` field

| Field | Type | Required | Notes |
|---|---:|---:|---|
| `access` | string | optional | Default `"straight-through"`. Used for PC↔Switch links. |
| `trunk` | string | optional | Default `"straight-through"`. Used for Router↔Switch trunk link. |
| `wan` | string | optional | Default `"straight-through"`. Used for Router↔WAN-switch links (WAN family only). |

The generator currently treats these as labels written into `links.csv` and diagram annotations.

---

## 4. Defaults & normalization (generator behavior)
Applied in `labcompiler.generator._normalize_spec()`:
- `seed`:
  - Missing → `0`
- `family`:
  - Missing → `"hq_branch_wan"`
  - Invalid value → error `Unsupported family: <family>`
- `branches`:
  - Missing → `1` (WAN family)
  - If family is `hq_branch_wan` and branches outside `1..5` → error `branches must be between 1 and 5`
  - If family is `small_office` → forced to `0`
- `roles`:
  - Missing → default roles `Sales` and `HR`
  - Each role is normalized into an object `{name, hosts}`
  - Invalid role element (neither string nor object with `name`) → error `roles must be strings or objects with a 'name' field`
- `cables`:
  - Missing or not an object → `{}`
  - Missing keys → default to `"straight-through"`
- `lab_name`:
  - Missing → `"Generated Packet Tracer Lab"`

---

## 5. Constraints and invariants
These are enforced in `generate_lab()` (in addition to normalization rules):

### 5.1 Supported families
- `small_office` generates a single site `SO`.
- `hq_branch_wan` generates sites: `HQ` + `BR1..BRn`.

### 5.2 VLAN/role capacity (v0)
- Roles are deduplicated and sorted case-insensitively.
- v0 supports at most **9 roles** (bounded by the VLAN ID sequence).
- If too many roles are provided → error `Too many roles for v0 VLAN sequence`.

### 5.3 Per-site host capacity (v0)
- v0 targets a Cisco 2960 access switch with ports `Fa0/1..Fa0/24`.
- `Fa0/1` is reserved for the trunk, leaving **23 access ports**.
- The generator computes total PCs per site from `roles[*].hosts` and fails if a site exceeds 23:
  - Error format: `Too many PCs for site <SITE> (<total>); v0 supports max 23 PCs per site`

### 5.4 Deterministic identity
- A stable `lab_id` is derived from `family` and `seed` (sha256 prefix) and written into metadata.

---

## 6. UI inputs → generated spec mapping (current PyQt UI)

The current UI does not let you directly edit `roles` as arbitrary names; instead it creates synthetic roles and host counts:

- **Family** → `spec.family`
- **Seed** → `spec.seed`
- **Branches** (WAN only) → `spec.branches`
- **# VLANs** → becomes `roles = ["VLAN1", "VLAN2", ...]` (role names)
- **PCs per VLAN** → becomes `roles[i].hosts.default = <pcs_per_vlan>`
- **Cable dropdowns** → `spec.cables = {access, trunk, wan}`
- **Lab name** → UI sets `spec.lab_name` to a generated string like:
  - `"<family> - <vlan_count> VLANs - <pcs_per_vlan> PCs/VLAN"`

UI-only constraint (not part of the spec contract):
- UI enforces `vlan_count * pcs_per_vlan <= 23` before calling the generator.

---

## 7. Example specs

### 7.1 Example A — `small_office` (3 roles, 4 hosts each)
```json
{
  "seed": 7,
  "family": "small_office",
  "lab_name": "Small Office - 3 VLANs - 4 PCs/VLAN",
  "roles": [
    {"name": "Staff", "hosts": {"default": 4}},
    {"name": "IT", "hosts": {"default": 4}},
    {"name": "Guest", "hosts": {"default": 4}}
  ],
  "cables": {
    "access": "straight-through",
    "trunk": "straight-through",
    "wan": "straight-through"
  }
}
```

### 7.2 Example B — `hq_branch_wan` (HQ + 2 branches, site-specific host overrides)
```json
{
  "seed": 42,
  "family": "hq_branch_wan",
  "branches": 2,
  "lab_name": "HQ+2 Branches - Sales/HR",
  "roles": [
    {"name": "Sales", "hosts": {"HQ": 6, "BR1": 3, "BR2": 3, "default": 2}},
    {"name": "HR", "hosts": {"HQ": 4, "BR1": 2, "BR2": 2, "default": 2}}
  ],
  "cables": {
    "access": "straight-through",
    "trunk": "straight-through",
    "wan": "straight-through"
  }
}
```

---

## 8. CLI usage (compile from spec)
The CLI reads a JSON spec file and exports a bundle:

- `python -m labcompiler compile --spec <path-to-spec.json> --out <output-folder> [--overwrite]`

Notes:
- If preflight fails, the CLI prints a structured report and exits with code `2`.
- If `--overwrite` is not used, the output directory must be empty.
