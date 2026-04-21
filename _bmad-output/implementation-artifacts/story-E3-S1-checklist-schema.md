# Story: E3.S1 — Checklist Schema Stabilization and Documentation

## 1. Summary
Document and stabilize the schema for `validation/checklist.json` so:
- `labcompiler` can evolve without breaking the desktop UI validation view
- the checklist can be treated as a versioned contract and used by future UX improvements

This story is primarily **documentation + contract definition** (minimal/no behavior change expected).

## 2. Background / Context
The checklist is generated in:
- `labcompiler/generator.py` (builds `checklist` dict)

The checklist is exported to disk in:
- `labcompiler/exporter.py` → writes `validation/checklist.json`

The checklist is consumed by the UI in:
- `ptgui/main_window.py`:
  - `_load_validation()` reads `sections[]` and `items[]`
  - `_on_validation_item_changed()` expects item keys like:
    - `title`, `why_it_matters`, `where_to_run`, `commands`, `expected_output_files`, `common_failures`, `next_steps`

We need a formal contract so that future work (e.g., a non-JSON validation details view) has a stable data model.

## 3. Goals
- Define the checklist JSON schema (required vs optional fields).
- Document UI expectations and how missing fields should be handled.
- Establish a versioning policy (e.g., `meta.version`).

## 4. Non-goals
- Rewriting the checklist generator.
- Changing the UI rendering (handled by E2.S3).
- Adding new validation items (could be future story).

## 5. Requirements

### 5.1 Deliverable: Checklist schema doc
Create a checklist schema document at:
- `docs/checklist-schema.md`

It must include:
- Top-level structure (`meta`, `context`, `sections`)
- Section structure (`id`, `title`, `items`)
- Item structure (required/optional keys)
- Field semantics (what each field means)
- Versioning notes (`meta.version`)
- At least one example snippet (can be partial) and pointers to real generated examples

### 5.2 Required top-level keys (v0)
Document these as required:
- `meta`
- `context`
- `sections`

### 5.3 `meta` object (v0)
Document these fields (required unless stated optional):
- `lab_id` (string)
- `lab_name` (string)
- `seed` (int)
- `generated_at` (ISO-8601 string)
- `version` (string)

### 5.4 `context` object (v0)
Document these fields:
- `family` (string)
- `branches` (int)
- `wan_subnet` (string; empty for small office)
- `ospf` object with `process_id` and `area`

### 5.5 `sections[]` array (v0)
Each section must be documented as:
- `id` (string)
- `title` (string)
- `items` (array)

### 5.6 Checklist item schema (v0)
Each item must be documented with:
- **Required (minimum, UI uses these for display)**:
  - `id` (string)
  - `title` (string)

- **Optional but recommended (UI will treat missing as empty / null)**:
  - `why_it_matters` (string)
  - `where_to_run` (object; recommended keys: `device`, `type`)
  - `commands` (array of strings; default empty)
  - `expected_output_files` (array of strings; default empty)
  - `common_failures` (array of strings; default empty)
  - `next_steps` (array of strings; default empty)

### 5.7 UI compatibility requirements
The schema doc must explicitly state:
- UI renders the checklist tree using `section.title`/`section.id` and `item.title`/`item.id`.
- UI must tolerate missing optional fields by treating them as empty.
- `expected_output_files` are treated as paths relative to the bundle root.
  - Paths may contain forward slashes (e.g., `validation/expected-outputs/...`).
  - UI joins `bundle_path / <expected_file>`.

Also document the current `context.branches` convention:
- For `small_office`, generator emits `branches = 0`.

## 6. Acceptance criteria
- `docs/checklist-schema.md` exists and is complete per Requirements.
- The doc references the authoritative code locations:
  - `labcompiler/generator.py`
  - `labcompiler/exporter.py`
  - `ptgui/main_window.py`
- The doc includes at least one example snippet and/or references the sample generated checklists under `out/**/validation/checklist.json`.
- The doc clearly distinguishes required vs optional fields and specifies empty-array behavior.

## 7. Implementation notes (suggested approach)
- Use the checklist-building code in `labcompiler/generator.py` as the source of truth.
- Cross-check with UI consumption in `ptgui/main_window.py`.
- Validate against a real exported checklist from `out/bundle-ui/validation/checklist.json`.

## 8. QA / Verification
- Manual:
  - Open any existing generated checklist under `out/**/validation/checklist.json` and confirm it conforms to the documented schema.
  - Confirm paths in `expected_output_files` match the bundle layout.

## 9. Dependencies
- E1.S1 (spec contract doc) should already be done (it is).

## 10. Next story
After this story is accepted, proceed to:
- **E1.S2** (determinism tests)
- **E1.S4** (bundle completeness tests)
- **E2.S3** (validation details rendering)
