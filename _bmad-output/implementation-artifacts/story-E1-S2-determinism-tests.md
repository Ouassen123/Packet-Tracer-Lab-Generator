# Story: E1.S2 — Add Determinism Tests for `generate_lab`

## 1. Summary
Add regression tests proving that `labcompiler.generator.generate_lab(spec)` is deterministic for the same input spec (including seed), while explicitly accounting for fields that are intentionally time-based (e.g., `generated_at`).

## 2. Background / Context
- Producer under test:
  - `labcompiler/generator.py` → `generate_lab(spec)`
- The generator currently includes time-based fields:
  - `Lab.meta.generated_at`
  - `Lab.checklist.meta.generated_at`
These must be excluded or normalized to validate determinism.

The repo currently does not show an existing test framework/config. This story should keep the test harness minimal.

## 3. Goals
- Add automated tests that:
  - Compare two generated `Lab` instances from the same spec and confirm stable equality for deterministic fields.
  - Cover both families: `small_office` and `hq_branch_wan`.

## 4. Non-goals
- Changing generator behavior (unless a true nondeterminism bug is found).
- Adding CI workflows (covered by later stories).

## 5. Requirements

### 5.1 Test harness (minimal)
- Use **stdlib `unittest`** unless a test framework already exists.
- Add a `tests/` folder (if not present) and a test module (name TBD in DS).
- Provide a documented command to run tests, e.g.:
  - `python -m unittest discover -s tests -p "test_*.py" -q`

Notes:
- Either add `tests/__init__.py` (so tests can be imported as a package) or rely on the explicit `discover` command above.

### 5.2 Determinism scope
The determinism assertion must:
- Ignore or normalize time-based fields:
  - `Lab.meta.generated_at`
  - `Lab.checklist.meta.generated_at`
- Compare stable structures that drive exports:
  - `requirements`
  - `devices` (names/types/models)
  - `links` (endpoints + cable_type)
  - `role_vlan_mapping`
  - `vlan_plan`, `trunk_plan`, `wan_port_map`, `ospf_plan`, `ip_plan`
  - `ping_matrix`
  - `checklist` (excluding generated_at)

### 5.3 Stable snapshot function
Implement (in tests) a helper that converts a `Lab` into a stable JSON-serializable snapshot:
- Convert dataclasses to dicts
- Sort lists where ordering could be accidental (e.g., by `device.name`, link endpoints, dict keys)
- Remove/overwrite time-based fields

## 6. Acceptance criteria
- At least **2 determinism tests** exist:
  - `small_office` spec → generate twice → stable snapshots equal
  - `hq_branch_wan` spec → generate twice → stable snapshots equal
- The tests are runnable locally via the documented command.
- The tests do not rely on filesystem export.

## 7. Suggested specs to test
- `small_office`:
  - seed 7
  - roles: 2–3 roles, default hosts <= 23 total
- `hq_branch_wan`:
  - seed 7 or 42
  - branches: 2
  - roles: 2 roles, with default hosts small enough to keep each site <= 23

## 8. QA / Verification
- Run tests twice and confirm consistent pass.
- (Optional) temporarily break determinism (e.g., add a random shuffle) to confirm tests catch it.

## 9. Dependencies
- E1.S1 (spec contract doc) should be completed (it is).

## 10. Next story
After this story is accepted:
- E1.S4 (bundle export completeness tests)
