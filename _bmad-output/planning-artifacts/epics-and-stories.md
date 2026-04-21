# Epics and Stories — Packet Tracer Lab Generator (v0)

## 1. Context
This backlog is derived from:
- PRD: `_bmad-output/planning-artifacts/prd.md`
- UX spec: `_bmad-output/planning-artifacts/ux-design.md`
- Architecture: `_bmad-output/planning-artifacts/architecture.md`

Guiding principle for sequencing:
- Keep **bundle export** as the guaranteed path to student success.
- Treat **`.pkt` export** as a dedicated epic with an early spike and a fallback strategy.

---

## 2. Epics (prioritized)

### Epic E1 — Core lab compilation correctness & determinism
Ensure generated labs are valid, reproducible, and exportable with compiler-like guarantees.

### Epic E2 — Student-first desktop UX (PyQt) baseline + usability upgrades
Make Preview/Export/Validation usable without relying on raw JSON.

### Epic E3 — Validation & troubleshooting experience
Strengthen the checklist + expected outputs so students can debug common issues quickly.

### Epic E4 — Packaging, CLI, and regression testing
Automate confidence: CLI workflows + golden tests + CI-friendly checks.

### Epic E5 — Packet Tracer `.pkt` export (PRD requirement)
Investigate feasibility, define supported versions, implement export, and keep bundle fallback.

---

## 3. Stories

### Epic E1 — Core lab compilation correctness & determinism

#### E1.S1 — Define and freeze v0 spec contract
- **Description**: Document the authoritative JSON spec schema used by `generate_lab` (fields, defaults, allowed ranges) and ensure UI and CLI generate compatible specs.
- **Acceptance criteria**:
  - A single documented schema exists (in repo docs or a schema file) covering `seed`, `family`, `branches`, `roles`, `lab_name`, `cables`.
  - Invalid `family` and invalid branch ranges produce clear errors.
- **Dependencies**: None

#### E1.S2 — Add determinism test(s) for `generate_lab`
- **Description**: Add regression tests ensuring same spec+seed produces identical `Lab` content relevant to export (devices, links, plans).
- **Acceptance criteria**:
  - Running tests twice yields identical serialized snapshots for a fixed spec.
  - At least one test each for `small_office` and `hq_branch_wan`.
- **Dependencies**: E1.S1

#### E1.S3 — Preflight error UX contract: stable codes + context
- **Description**: Ensure preflight error codes and context are stable and documented so UI can present actionable summaries.
- **Acceptance criteria**:
  - Preflight errors include `code`, `message`, and `context` for all failures.
  - A short catalog of preflight codes exists.
- **Dependencies**: E1.S1

#### E1.S4 — Bundle export completeness checks (golden file set)
- **Description**: Add a test that exports a bundle and asserts required files exist (diagram, plans, configs, checklist, manifest).
- **Acceptance criteria**:
  - Exported bundle contains required paths:
    - `topology/diagram.svg`
    - `addressing/*.csv`
    - `configs/final/*.txt`
    - `validation/checklist.json`, `validation/preflight-report.json`
    - `manifest.json`
  - Manifest hashes match generated file contents.
- **Dependencies**: E1.S2

---

### Epic E2 — Student-first desktop UX (PyQt) baseline + usability upgrades

#### E2.S1 — Presets for beginner labs
- **Description**: Add one-click presets (Small Office beginner, HQ+1 branch) that set family/VLAN/PC/branches/seed and cable presets.
- **Acceptance criteria**:
  - At least two presets available.
  - Applying a preset updates input controls deterministically.
- **Dependencies**: E1.S1

#### E2.S2 — Replace JSON-only Summary with student-readable summary (keep JSON available)
- **Description**: Present a concise human summary (sites, VLANs, subnets, device counts, what to validate next) while keeping raw JSON behind an “Advanced” toggle.
- **Acceptance criteria**:
  - Summary tab defaults to human-readable view.
  - Raw JSON remains accessible without losing data.
- **Dependencies**: E2.S1

#### E2.S3 — Validation details rendering (non-JSON view)
- **Description**: Render checklist item fields as formatted sections (Why/Where/Commands/Expected/Common failures/Next steps) instead of raw JSON.
- **Acceptance criteria**:
  - Selecting an item shows formatted detail.
  - Copy commands still copies exactly the command list.
- **Dependencies**: E3.S1

#### E2.S4 — Output folder UX improvements
- **Description**: Improve “output folder not empty” experience (suggest a new folder name or provide “Open folder” / “Choose different folder” affordances).
- **Acceptance criteria**:
  - When overwrite is off and folder is not empty, user gets a clear actionable path (not only an exception message).
- **Dependencies**: None

---

### Epic E3 — Validation & troubleshooting experience

#### E3.S1 — Checklist schema stabilization and documentation
- **Description**: Freeze and document `validation/checklist.json` schema used by UI (sections/items, required keys).
- **Acceptance criteria**:
  - Schema doc lists required and optional fields, including `expected_output_files`.
  - UI handles missing optional fields gracefully.
- **Dependencies**: E1.S1

#### E3.S2 — Expected outputs coverage expansion
- **Description**: Ensure expected outputs exist for all checklist items across both families (small office and WAN).
- **Acceptance criteria**:
  - For a generated lab, every checklist item referencing `expected_output_files` points to files that exist in the bundle.
- **Dependencies**: E3.S1, E1.S4

#### E3.S3 — Ping matrix UX: quick-open + explanation
- **Description**: Improve student guidance for `ping-matrix.csv` by adding a short explanation (what it proves, suggested order).
- **Acceptance criteria**:
  - Bundle docs or validation view explains how to use ping matrix.
  - UI provides one-click open for ping matrix (already present) and a short description.
- **Dependencies**: E2.S2

---

### Epic E4 — Packaging, CLI, and regression testing

#### E4.S1 — CLI parity with UI spec features
- **Description**: Ensure CLI can compile from spec dict/file and supports overwrite behavior safely.
- **Acceptance criteria**:
  - `labcompiler compile --spec ... --out ... [--overwrite]` works and reports preflight failures clearly.
  - CLI output includes bundle path.
- **Dependencies**: E1.S1

#### E4.S2 — Build a minimal CI test suite (fast)
- **Description**: Add a fast test set that runs in under a minute and covers at least one lab per family.
- **Acceptance criteria**:
  - CI-friendly command exists (e.g., `python -m pytest -q`).
  - Tests include at least one golden export assertion.
- **Dependencies**: E1.S4

#### E4.S3 — Release packaging checklist (PyInstaller)
- **Description**: Document and/or script reproducible packaging steps for Windows builds.
- **Acceptance criteria**:
  - A single documented workflow exists to produce the `.exe`.
  - Includes expected output directory and how to run.
- **Dependencies**: E2.S1

---

### Epic E5 — Packet Tracer `.pkt` export (PRD requirement)

#### E5.S1 — `.pkt` feasibility spike + supported-version decision
- **Description**: Research how to generate `.pkt` files for the targeted Packet Tracer versions and decide the v0 support policy.
- **Acceptance criteria**:
  - Document:
    - Supported Packet Tracer version(s)
    - Approach (format, library, or automation)
    - Risks and test strategy
  - Clear Go/No-Go decision for `.pkt` in v0.
- **Dependencies**: E1.S1, Architecture baseline

#### E5.S2 — Add `.pkt` exporter module stub + UI plumbing (behind feature flag)
- **Description**: Create `labcompiler/pkt_exporter.py` with a best-effort interface and wire UI/service to optionally call it.
- **Acceptance criteria**:
  - Bundle export still succeeds even if `.pkt` export fails.
  - UI shows `.pkt` status (success path includes open button; failure path includes warning).
- **Dependencies**: E5.S1

#### E5.S3 — Implement `.pkt` export for `small_office`
- **Description**: Generate a `.pkt` containing devices and links for the small office family.
- **Acceptance criteria**:
  - Produced `.pkt` opens in Packet Tracer and contains expected topology.
  - Device names match the bundle naming.
- **Dependencies**: E5.S2

#### E5.S4 — Implement `.pkt` export for `hq_branch_wan`
- **Description**: Extend `.pkt` export to WAN family including `S_WAN`, routers, switches, PCs, and links.
- **Acceptance criteria**:
  - Produced `.pkt` opens and matches WAN topology.
  - WAN port map remains consistent with bundle artifacts.
- **Dependencies**: E5.S3

---

## 4. Suggested MVP delivery order
1. E1.S1 → E1.S2 → E1.S4
2. E2.S1 → E2.S2
3. E3.S1 → E2.S3 → E3.S2
4. E5.S1 (spike) → E5.S2 (flagged plumbing)
5. E4.S2 (CI fast tests)
6. E5.S3 / E5.S4 (if Go)

---

## 5. Next BMAD step
Run **[SP] Sprint Planning** (`bmad-sprint-planning`) to select the first implementation slice (I recommend starting with E1/E2/E3 items and treating `.pkt` as a spike epic).
