# UX Design Specification — Packet Tracer Lab Generator (Desktop)

## 1. Scope and intent

### 1.1 Purpose
Define the v0 UX for the offline Windows desktop application that generates Packet Tracer learning labs. This spec is **grounded in the current implemented PyQt UI** and describes:

- Information architecture (what screens/tabs exist)
- Primary student flows (Generate → Preview → Export → Validate)
- Screen-by-screen requirements including states and error handling

### 1.2 Baseline vs PRD
- **Current implementation** exports a **lab bundle folder** only (see `labcompiler/exporter.py`, `README.txt` content).
- The PRD targets **lab bundle + `.pkt` generation**. This UX spec documents the current baseline and includes a **“gap / future UX requirements”** section for `.pkt` export.

---

## 2. Users and UX goals

### 2.1 Primary persona
- **Student / self-learner** (beginner → early intermediate)

### 2.2 UX goals
- Reduce ambiguity (cabling, VLAN/trunk intent, addressing)
- Provide a clear “what to do next” after export
- Make validation actionable (copy commands, open expected outputs, open ping matrix)
- Fail fast with understandable errors (especially preflight)

---

## 3. Information architecture (current UI)

### 3.1 Main window layout
- **Left panel**: Inputs + export controls + status
- **Right panel**: Tabbed outputs

### 3.2 Left panel: Inputs (current fields)
- **Family**: `small_office` | `hq_branch_wan`
- **Seed**: integer (0..2,000,000,000)
- **# VLANs**: 1..9
- **PCs per VLAN**: 0..23
- **Branches**: 1..5 (enabled only for `hq_branch_wan`)
- **Cable (Access / Trunk / WAN)**: `straight-through` | `crossover` | `fiber` | `serial`
- **Cable presets**:
  - `Preset: Typical PT` (sets all to straight-through)
  - `Preset: WAN serial` (sets WAN cable to serial when family is WAN)
- **Output folder**: text input + Browse
- **Overwrite output folder**: checkbox
- Actions:
  - `Preview`
  - `Export Bundle`
  - Post-export quick actions (enabled after successful export):
    - `Open Bundle Folder`
    - `Open diagram.svg`
    - `Open START-HERE.txt`
    - `Open TROUBLESHOOTING.txt`
- Status line + indeterminate progress bar

### 3.3 Right panel: Tabs (current)
- **Prompt**: free text prompt + Apply prompt + Parsed JSON
- **Spec**: JSON spec used by generator
- **Summary**: JSON summary after preview
- **Manifest**: table of output files (Path, Bytes, SHA256)
- **Validation**: checklist tree + detail pane + actions
- **Errors**: error text or structured preflight report

---

## 4. Core user flows

### 4.1 Flow A — Preview a lab
1. Student sets Inputs (family, seed, VLAN count, PCs per VLAN, branches)
2. Student clicks **Preview**
3. App immediately:
   - Switches to `Spec` tab
   - Validates input constraint: `vlan_count * pcs_per_vlan <= 23` (else error)
   - Generates preview (background worker)
4. On success:
   - `Summary` tab is shown
   - Student reviews sites/subnets/role-vlan mapping
5. On failure:
   - `Errors` tab is shown with human-readable error text

### 4.2 Flow B — Export a lab bundle
1. Student sets Inputs and Output folder
2. Student clicks **Export Bundle**
3. App:
   - Builds spec and shows it in `Spec` tab
   - Runs export (background worker)
   - Status updates during export phases: generating lab, running preflight, synthesizing configs, writing bundle, loading manifest
4. On success:
   - Enables Open buttons
   - Shows `Manifest` tab
   - Loads validation checklist into `Validation` tab
5. On failure:
   - Disables Open buttons
   - Clears bundle path and validation tree
   - If failure is a PreflightError: show structured JSON report in `Errors` tab

### 4.3 Flow C — Validate a generated lab (in-app)
1. After successful export, student switches to **Validation** tab
2. Student selects an item in the checklist tree
3. Detail pane shows JSON with:
   - `why_it_matters`
   - `where_to_run`
   - `commands`
   - `expected_output_files`
   - `common_failures`
   - `next_steps`
4. Student actions:
   - **Copy commands** → puts commands into clipboard (one per line)
   - **Open expected output** → opens first expected output file if present; else opens expected-outputs folder
   - **Open ping-matrix.csv** → opens matrix file

---

## 5. Screen-by-screen requirements (baseline)

### 5.1 Inputs panel
- **Defaults**:
  - Family defaults to `small_office`
  - Seed defaults to `7`
  - VLAN count defaults to `2`
  - PCs per VLAN defaults to `4`
  - Branches defaults to `2` (only relevant for WAN)
  - Output folder defaults to `./out/bundle-ui`
  - Overwrite defaults ON
- **Dynamic enable/disable**:
  - When family ≠ `hq_branch_wan`, disable Branches and WAN cable dropdown
- **Inline constraint**:
  - If `vlan_count * pcs_per_vlan > 23`, show failure with message:
    - `Too many PCs for one site (vlan_count * pcs_per_vlan must be <= 23)`

### 5.2 Prompt tab
- **Goal**: allow natural language to set inputs quickly.
- **Behavior**:
  - `Apply prompt` parses the text and sets any of:
    - `family`, `seed`, `branches`, `vlan_count`, `pcs_per_vlan`
  - Parsed JSON is displayed (read-only)
- **Supported keywords** (examples):
  - WAN detection: `wan`, `branch`, `branches`, `hq`, `siege/siège`
  - Small office detection: `small office`, `bureau`, `petit bureau`

### 5.3 Spec tab
- Read-only JSON showing last spec (preview/export).
- Exists primarily for debugging/visibility.

### 5.4 Summary tab
- Read-only JSON summary after preview.
- Must include at least: meta, requirements, device counts, role→VLAN mapping, sites, subnets.

### 5.5 Manifest tab
- Table view with 3 columns:
  - `Path`, `Bytes`, `SHA256`
- Selecting rows is allowed; editing is disabled.
- After export success, this tab becomes the primary landing view.

### 5.6 Validation tab
- Checklist tree uses sections as top-level nodes and items as children.
- When a child item is selected:
  - Show JSON detail in the detail pane
  - Enable buttons depending on available fields:
    - Enable Copy if `commands` exists
    - Enable Open expected if `expected_output_files` exists
    - Enable Open ping matrix if `validation/ping-matrix.csv` exists

### 5.7 Errors tab
- Shows:
  - Plain text for general exceptions
  - JSON for `PreflightError.report` (contains `status` + `errors[]`)

---

## 6. Error handling and messaging

### 6.1 Output folder errors
Exporter enforces empty output directory unless overwrite is enabled.
- If `Overwrite output folder` is OFF and output folder is not empty:
  - Show error: `Output directory is not empty: <path>`

### 6.2 Preflight failures
- Export must fail with a structured report containing error codes and context.
- UX requirement:
  - Errors tab should remain the default landing tab on failure.
  - (Improvement suggestion) present a summarized list view grouped by code/site, while keeping raw JSON available.

---

## 7. Content requirements (student-facing)

### 7.1 Primary “next step” guidance
- The app already exposes `START-HERE.txt` and `TROUBLESHOOTING.txt` open buttons.
- UX requirement:
  - After export success, ensure student can immediately open:
    - `docs/START-HERE.txt`
    - `docs/TROUBLESHOOTING.txt`
    - `topology/diagram.svg`

### 7.2 Validation checklist content
Checklist items should, at minimum, cover:
- Cabling correctness (especially trunk links and WAN mapping)
- VLAN/trunk allowed VLAN completeness
- DHCP sanity (expected gateway and leases)
- OSPF neighbors and expected routes
- Ping scoreboard (matrix)

---

## 8. Gaps vs PRD (future UX requirements)

### 8.1 `.pkt` export
PRD requires generating a Packet Tracer `.pkt` file.
- UX requirements (future):
  - Add export option(s):
    - `Export Bundle`
    - `Export .pkt`
    - or one combined `Export` with checkboxes
  - Display supported Packet Tracer versions and show a compatibility warning if unknown.
  - Provide fallback: if `.pkt` generation fails, still allow bundle export.

---

## 9. Recommended UX improvements (prioritized)

### 9.1 P0 (student success)
- Add a “**Preset**” selector (Small Office beginner, HQ+1 branch) that sets family/VLAN/PC/branches/seed.
- Replace raw JSON-only areas with student-friendly summaries (keep JSON in an “Advanced” toggle).
- In Validation tab, display `why_it_matters` + commands in a readable format (not just JSON).

### 9.2 P1 (reduce confusion)
- Surface the `vlan_count * pcs_per_vlan <= 23` constraint inline before running.
- Improve output folder behavior:
  - When overwrite is off and folder is non-empty, suggest a new folder name automatically.

### 9.3 P2 (power user / maintainability)
- Add “Save spec” / “Load spec” buttons for reproducibility.
- Add a “Copy bundle path” quick action.

---

## 10. Acceptance criteria (UX)
- A student can complete Preview and Export without reading raw JSON.
- After successful export, student can open START-HERE and diagram in one click.
- On preflight failure, the error shown is actionable (code + message + context visible).
- Validation checklist allows copying commands and opening expected outputs/ping matrix.
