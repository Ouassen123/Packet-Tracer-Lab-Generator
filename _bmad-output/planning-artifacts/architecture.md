# Architecture — Packet Tracer Lab Generator (Desktop)

## 1. Scope
This document describes the current architecture of the offline desktop application and its lab compilation engine, and defines the target architecture changes required by the PRD, especially **`.pkt` export**.

---

## 2. System context

### 2.1 Runtime environments
- **Desktop UI**: PyQt6 (fallback PyQt5) running on Windows
- **Compiler engine**: Python package `labcompiler`
- **External tool**: Cisco Packet Tracer (not embedded; used by the student)

### 2.2 Primary outputs
- **Lab bundle folder** containing:
  - `lab.json`
  - CSV plans (topology, VLAN/trunk, IP)
  - `configs/` (final + checkpoints)
  - `validation/` (checklist + expected outputs + preflight report)
  - `topology/diagram.svg`
  - `manifest.json`
- **PRD target** (not implemented yet): `.pkt` Packet Tracer project file

---

## 3. Codebase structure (current)

### 3.1 UI layer (`ptgui`)
- **Entry point**: `ptgui/main.py` → creates `MainWindow`
- **Main window**: `ptgui/main_window.py`
  - Left panel: inputs and export controls
  - Right panel: tabs (Prompt / Spec / Summary / Manifest / Validation / Errors)
- **Background execution**: `ptgui/workers.py`
  - `PreviewWorker` and `ExportWorker` run in a `QThread`
  - Surface progress updates and success/failure payloads
- **Orchestration**: `ptgui/services.py` (`LabCompilerService`)
  - Translates UI inputs into a **spec dict**
  - Calls `labcompiler` pipeline functions

### 3.2 Compiler engine (`labcompiler`)
Core pipeline modules:
- `generator.py`: `generate_lab(spec)` → returns `Lab`
- `preflight.py`: `run_preflight(lab)` → returns report or raises `PreflightError`
- `synthesizer.py`: `synthesize_configs(lab)` → generates IOS configs and checkpoints
- `exporter.py`: `export_bundle(...)` → writes the lab bundle folder

Support modules called by exporter:
- `diagram.py`: generates SVG topology diagram
- `bundle_docs.py`: generates START-HERE / troubleshooting docs
- `expected_outputs.py`: produces expected-output text files
- `manifest.py`: writes sha256 + size manifest

Command-line interface:
- `labcompiler/cli.py` + `labcompiler/compiler.py` provide `labcompiler compile --spec ... --out ...`

---

## 4. Primary data flow

### 4.1 Preview flow (UI)
1. UI builds `spec` dict (family/seed/vlans/pcs/branches + cables)
2. UI calls `LabCompilerService.preview(spec)`
3. `labcompiler.generate_lab(spec)` produces a `Lab`
4. Service derives a lightweight summary and returns `PreviewModel(summary_text=...)`

### 4.2 Export flow (UI)
1. UI builds `spec` dict and resolves output dir + overwrite flag
2. UI calls `LabCompilerService.export(spec, out_dir, overwrite)`
3. Pipeline:
   - `generate_lab(spec)`
   - `run_preflight(lab)` (blocks export on failure)
   - `synthesize_configs(lab)`
   - `export_bundle(lab, preflight_report, configs, out_dir, overwrite)`
4. UI loads `manifest.json` and populates the Manifest tab
5. UI loads `validation/checklist.json` into the Validation tab

---

## 5. Core domain models

### 5.1 `Lab` (labcompiler.models)
`Lab` is the authoritative in-memory model passed through the pipeline:
- `meta`, `requirements`
- `devices: list[Device]`
- `links: list[Link]`
- Plans: `role_vlan_mapping`, `vlan_plan`, `trunk_plan`, `wan_port_map`, `ospf_plan`, `ip_plan`
- Validation: `checklist`, `ping_matrix`

### 5.2 `spec` (input contract)
The input spec is a plain `dict` normalized in `generator._normalize_spec`:
- `seed: int`
- `family: small_office|hq_branch_wan`
- `branches: int` (WAN only)
- `roles: list[{name, hosts}]`
- `lab_name: str`
- `cables: {access, trunk, wan}`

UI currently generates `roles` as `VLAN1..VLANn` with `hosts.default = pcs_per_vlan`.

---

## 6. Key architectural invariants

- **Determinism**: For the same normalized spec (including seed), the generated lab structure and plans should be stable.
- **Compiler-like behavior**: Export is blocked if preflight fails.
- **Bounded scale**: Per-site PC count is bounded by the Cisco 2960 port limit assumption (Fa0/1 reserved for trunk; max 23 access PCs per site).
- **Separation of concerns**:
  - UI never writes bundle files directly; it delegates to `labcompiler`.
  - `exporter` is responsible for file system layout.

---

## 7. Error handling strategy (current)

### 7.1 Preflight errors
- `run_preflight` raises `PreflightError(report=...)`
- UI displays `err.report` JSON in Errors tab

### 7.2 Export directory safety
- `exporter._ensure_empty_or_create` rejects non-empty directories unless overwrite is enabled

---

## 8. Proposed architecture changes for PRD (.pkt export)

### 8.1 Goals
- Add `.pkt` generation without destabilizing the bundle exporter.
- Provide a clear fallback: bundle export must still succeed even if `.pkt` export is unavailable.

### 8.2 New module: `labcompiler/pkt_exporter.py` (proposed)
Responsibility:
- Convert `Lab` (devices + links + naming) into a `.pkt` file.

Suggested public API:
- `export_pkt(lab: Lab, out_dir: Path, *, packet_tracer_version: str | None = None) -> Path`

Behavior:
- Produces `<out_dir>/<lab_id or lab_name>.pkt`
- Raises a dedicated exception type on failure (e.g., `PktExportError`) with a structured report that the UI can render.

### 8.3 Version compatibility guard
Because Packet Tracer `.pkt` format can vary:
- Add a configuration surface (UI + CLI optional) for specifying the target Packet Tracer version.
- If version is unknown/unsupported:
  - Warn in UI
  - Continue with bundle export

### 8.4 Orchestration update
Extend `LabCompilerService.export(...)` (or a new method) to:
- Always export bundle
- Then attempt `.pkt` export
- Return a result payload that includes:
  - `bundle_path`
  - `manifest`
  - `pkt_path` (optional)
  - `pkt_status` / error report (optional)

### 8.5 UI changes (architecture-level)
- Add UI controls:
  - Toggle: Export `.pkt`
  - Field: Packet Tracer version (optional)
- Add new quick action:
  - `Open .pkt`
- Add a status area to show `.pkt` export warning/failure without blocking bundle usage.

---

## 9. Testing strategy (architecture)

- **Unit tests** (labcompiler):
  - `generate_lab` determinism for a fixed spec
  - `run_preflight` error cases
  - `synthesize_configs` output contains expected key lines (`no shutdown`, trunk allowed VLANs, DHCP pools, OSPF networks)
- **Golden bundle tests**:
  - Export bundle and assert stable file set + manifest integrity
- **`.pkt` export tests (future)**:
  - Smoke test: file generated and non-empty
  - If format is reverse-engineered/validated: structural assertions on nodes/links

---

## 10. Open technical decisions
- What Packet Tracer versions must be supported for `.pkt` export in v0?
- Do we treat `.pkt` export as best-effort or as a required gate (PRD suggests required, but fallback is recommended for reliability)?
- What is the authoritative canonical spec format long-term: current `lab.json` vs a separate `spec.json` persisted by the UI?
