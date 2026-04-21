# Sprint Plan — Sprint 1 (v0 hardening + student UX foundations)

## 1. Sprint goal
Ship a reliable, test-backed baseline where a student can generate and export a lab bundle with clear validation artifacts, while we lock down the spec/checklist contracts needed for future UX improvements and `.pkt` work.

## 2. Sprint scope (committed)

### Story S1 — E1.S1 Define and freeze v0 spec contract
- **Outcome**: A single documented spec schema that the UI + CLI adhere to.
- **Deliverables**:
  - Spec schema documentation (fields, defaults, constraints)
  - Clarify role/hosts format and cable options
- **Notes**: This reduces churn across generator/UI/CLI.

### Story S2 — E3.S1 Checklist schema stabilization and documentation
- **Outcome**: A stable `validation/checklist.json` contract that UI can render (now and after UX refinements).
- **Deliverables**:
  - Checklist schema doc: required/optional fields and examples

### Story S3 — E1.S2 Add determinism tests for `generate_lab`
- **Outcome**: Regression safety for the generator.
- **Deliverables**:
  - Tests for `small_office` and `hq_branch_wan` that snapshot key `Lab` fields

### Story S4 — E1.S4 Bundle export completeness + manifest integrity tests
- **Outcome**: Confidence that the exported bundle is complete and consistent.
- **Deliverables**:
  - Golden export test asserting required files exist
  - Verify `manifest.json` hashes match file contents

### Story S5 — E2.S1 Presets for beginner labs (PyQt)
- **Outcome**: Student can start from known-good lab presets quickly.
- **Deliverables**:
  - Two presets (Small Office beginner, HQ+1 branch)
  - Presets apply deterministically to the existing inputs

## 3. Sprint scope (stretch)

### Stretch S6 — E2.S4 Output folder UX improvements
- Improve the “folder not empty” experience without relying on raw exception text.

### Stretch S7 — E5.S1 `.pkt` feasibility spike (time-boxed)
- Only if Sprint 1 completes early. Produce a short feasibility note + go/no-go.

## 4. Execution order (recommended)
1. S1 (E1.S1) — spec contract
2. S2 (E3.S1) — checklist contract
3. S3 (E1.S2) — determinism tests
4. S4 (E1.S4) — export + manifest tests
5. S5 (E2.S1) — presets

## 5. Definition of done (Sprint 1)
- All committed stories merged and runnable locally.
- Tests pass.
- Bundle export still works for both families.
- No new regressions in UI Preview/Export/Validation tabs.

## 6. Risks / notes
- Keep `.pkt` out of committed scope; it’s a separate epic requiring format/version decisions.
- Avoid large UI refactors this sprint; focus on presets + contracts + tests.

## 7. Next BMAD actions
- Run **[CS] Create Story** (`bmad-create-story`) for the first story: **E1.S1**.
- Then **[VS] Validate Story** and **[DS] Dev Story** in sequence.
