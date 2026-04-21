# Story: E1.S1 — Define and Freeze v0 Spec Contract

## 1. Summary
Create a single, authoritative specification contract for v0 lab generation so all producers/consumers (PyQt UI, CLI, future `.pkt` exporter) agree on:
- Required and optional fields
- Defaults
- Constraints and validation rules
- Example specs for both families

This story is primarily **documentation + contract definition** (minimal/no behavior change expected).

## 2. Background / Context
Current spec inputs are consumed by `labcompiler.generator._normalize_spec()` and produced by:
- PyQt UI: `ptgui.services.LabCompilerService.build_spec()` and `ptgui.main_window.MainWindow._build_spec()`
- CLI: `labcompiler compiler.py` / `labcompiler cli.py` accepts a JSON file spec
- Prompt parsing: `ptgui.prompt_parser.parse_prompt()` (sets a subset of fields)

We need a clear contract before adding additional producers (presets, saved specs, `.pkt` export) and before writing tests that snapshot determinism.

## 3. Goals
- Define the v0 spec schema (fields, types, allowed values).
- Document defaults applied during normalization.
- Document constraints that can cause failures (and where they fail).

## 4. Non-goals
- Refactor generator logic.
- Add `.pkt` export.
- Implement new UI screens (handled by other stories).

## 5. Requirements

### 5.1 Deliverable: Spec contract doc
Create a spec contract document at:
- `docs/spec-contract.md`

It must include:
- Field-by-field schema description (table)
- Defaults and normalization behavior
- Constraints and failure messages
- A mapping section: "UI inputs -> generated spec" (so students/devs can reproduce example specs via the current UI)
- At least two complete examples:
  - `small_office`
  - `hq_branch_wan` with `branches`

### 5.2 Spec fields (must be documented)
- `seed` (int)
- `family` (`"small_office"` | `"hq_branch_wan"`)
- `branches` (int; meaningful only for WAN family)
- `roles` (list of strings OR list of objects with `name` and optional `hosts` map)
- `lab_name` (string)
- `cables` object:
  - `access`, `trunk`, `wan` (strings)

### 5.3 Constraints and invariants (must be documented)
- `family` must be one of the two supported values.
- For `hq_branch_wan`: `branches` must be in `[1..5]`.
- Max roles supported equals length of VLAN ID sequence (v0: 9).
- Max PCs per site is 23 (Cisco 2960 port assumption; trunk reserves Fa0/1).

Also document **normalization defaults** applied by the generator:
- When `roles` is missing, generator uses default roles.
- For `small_office`, `branches` is forced to 0.
- When `cables` is missing or partial, defaults are applied.
- When `lab_name` is missing, a default is applied.

### 5.4 Traceability
The doc must reference authoritative code locations:
- `labcompiler/generator.py` (`_normalize_spec`, role normalization, constraints)
- `ptgui/services.py` (`build_spec`)
- `ptgui/main_window.py` (`_build_spec` constraint)
- `labcompiler/cli.py` (spec file compilation)

## 6. Acceptance criteria
- `docs/spec-contract.md` exists and is complete per Requirements.
- Both example specs can be used with:
  - UI export flow (by following the "UI inputs -> generated spec" mapping)
  - CLI compile flow (practically)
- The contract clearly states what is required vs optional and what defaults are applied.

## 7. Implementation notes (suggested approach)
- Write the contract doc first.
- Verify examples by running the CLI (`labcompiler compile ...`) against a temp output folder.
- If any ambiguity is discovered (e.g., role `hosts` behavior), clarify it in the doc (do not change generator behavior in this story unless unavoidable).

## 8. QA / Verification
- Manual:
  - Confirm both example specs successfully generate bundles.
  - Confirm invalid `family` and invalid `branches` produce readable errors.

## 9. Dependencies
- None.

## 10. Next story
After this story is accepted, proceed to:
- **E3.S1** (checklist schema doc)
- **E1.S2** (determinism tests)
