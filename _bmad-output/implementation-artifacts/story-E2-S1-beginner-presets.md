# Story: E2.S1 — Presets for Beginner Labs (PyQt UI)

## 1. Summary
Add one-click **lab presets** to the existing PyQt desktop UI so a student can quickly set up a known-good lab configuration without manually tuning fields.

This builds on the existing cable presets already present in `ptgui/main_window.py`.

## 2. Background / Context
Current UI (`ptgui/main_window.py`) has:
- Inputs: `family`, `seed`, `# VLANs`, `PCs per VLAN`, `branches`, cable types
- Existing cable-only presets:
  - `Preset: Typical PT`
  - `Preset: WAN serial`

We want additional presets that set **lab parameters** (family/seed/vlans/pcs/branches) and optionally apply a cable preset.

Spec generation happens in:
- `ptgui/services.py` → `LabCompilerService.build_spec(...)`
- `ptgui/main_window.py` → `_build_spec()` adds `cables` and enforces UI-only constraint: `vlan_count * pcs_per_vlan <= 23`

## 3. Goals
- Add at least **two** beginner-friendly lab presets.
- Presets are deterministic and never set an invalid combination.
- Presets reduce time-to-first-export for students.

## 4. Non-goals
- Redesigning the UI layout.
- Adding advanced role naming (still VLAN1..VLANn in v0 UI).
- `.pkt` export.

## 5. Requirements

### 5.1 UI controls
Add a new UI control to select/apply lab presets:
- Option A (preferred): a `QComboBox` labeled `Lab preset` + an `Apply` button
- Option B: add two new buttons in the left pane

Implementation should match the existing style of the UI.

### 5.2 Presets (minimum)
Implement at least these two presets:

#### Preset P1 — Small Office (Beginner)
- `family = small_office`
- `seed = 7`
- `vlan_count = 2`
- `pcs_per_vlan = 4` (total 8)
- `branches` disabled (UI already disables when family is small office)
  - Note: in current UI the Branches spinbox minimum is `1` (it cannot be set to `0`). This is OK because `branches` is ignored for `small_office`.
- Apply `Preset: Typical PT` cabling (straight-through)

#### Preset P2 — HQ + 1 Branch (Beginner WAN)
- `family = hq_branch_wan`
- `seed = 7` (or 42, but must be fixed)
- `branches = 1`
- `vlan_count = 2`
- `pcs_per_vlan = 4` (total 8 per site; <= 23)
- Apply `Preset: Typical PT` cabling by default

### 5.3 Determinism and safety
- Applying a preset must set **all** relevant fields explicitly (no partial state).
- Presets must not violate UI constraint `vlan_count * pcs_per_vlan <= 23`.
- If a user changes fields after applying a preset, no special behavior is required.

Implementation note for DS (to avoid UI inconsistencies):
- Apply order should be:
  - Set `family`
  - Call `_sync_family_controls()` (or rely on the `currentTextChanged` signal)
  - Then set `branches` (for WAN preset)

### 5.4 UX feedback
- After applying a preset, update `_status` to something like: `Preset applied: <name>`.

## 6. Acceptance criteria
- Two presets exist and are usable via the UI.
- Applying each preset updates fields deterministically.
- `branches` control enable/disable remains correct via existing `_sync_family_controls()` logic.
- User can click `Preview` and `Export Bundle` after applying presets (no new errors introduced).

## 7. QA / Verification
- Manual:
  - Apply P1 and P2, confirm all fields match spec.
  - Run Preview and Export for each preset.

## 8. Dependencies
- None (but aligns with E1.S1 spec contract).

## 9. Next story
- E2.S2 (student-readable summary)
