# Story: E1.S4 — Bundle Export Completeness + Manifest Integrity Tests

## 1. Summary
Add automated tests that export a lab bundle and assert:
- The bundle contains a required minimum set of files/directories.
- `manifest.json` accurately reports file sizes and SHA256 hashes for every exported file.

These tests provide regression safety for the exporter pipeline.

## 2. Background / Context
- Export pipeline:
  - `labcompiler.generator.generate_lab(spec)`
  - `labcompiler.preflight.run_preflight(lab)`
  - `labcompiler.synthesizer.synthesize_configs(lab)`
  - `labcompiler.exporter.export_bundle(...)`
  - `labcompiler.manifest.write_manifest(...)` writes `manifest.json`

Manifest behavior (source of truth):
- `labcompiler/manifest.py`:
  - hashes all files under `out_dir` except `manifest.json` itself
  - stores `path` as POSIX-style relative paths
  - stores `bytes` and `sha256` for each file

## 3. Goals
- Detect accidental export regressions (missing files, changed locations).
- Detect manifest mismatches (wrong size/hash, missing entries).

## 4. Non-goals
- End-to-end Packet Tracer simulation.
- UI testing.

## 5. Requirements

### 5.1 Test harness
- Use stdlib `unittest` (consistent with E1.S2).
- Tests must run via:
  - `python -m unittest discover -s tests -p "test_*.py" -q`

### 5.2 Bundle export test(s)
Create at least one test that:
- Builds a spec for `small_office` (safe host counts)
- Runs `generate_lab` → `run_preflight` → `synthesize_configs` → `export_bundle` into a temp directory
- Asserts required paths exist (minimum set)

Notes:
- Use a temp directory (e.g., `tempfile.TemporaryDirectory()`) to avoid polluting `out/`.
- Call `export_bundle(..., overwrite=True)` (or ensure the temp dir is empty) to avoid "Output directory is not empty" failures.

**Minimum required paths** (relative to bundle root):
- `manifest.json`
- `lab.json`
- `README.txt`
- `docs/START-HERE.txt`
- `docs/TROUBLESHOOTING.txt`
- `topology/diagram.svg`
- `topology/nodes.csv`
- `topology/links.csv`
- `addressing/ip-plan.csv`
- `addressing/vlan-plan.csv`
- `addressing/trunk-plan.csv`
- `addressing/role-vlan-mapping.csv`
- `configs/final/` contains at least one router and one switch config
- `validation/checklist.json`
- `validation/ping-matrix.csv`
- `validation/preflight-report.json`
- `wan/wan-port-map.csv`

Notes:
- Some paths may be empty files depending on family (e.g., `wan/wan-port-map.csv` may exist but be empty for `small_office`).

### 5.3 Manifest integrity test
Add assertions that:
- `manifest.json` is valid JSON and contains:
  - `meta`, `hash.algorithm == "sha256"`, and `files[]`
- For each entry in `manifest.files[]`:
  - file exists at `<bundle_root>/<path>`
  - file size matches `bytes`
  - computed SHA256 matches `sha256`
- `manifest.json` itself is **not** listed in `files[]`.

### 5.4 Path normalization
Because manifest paths are POSIX-style:
- Tests must treat `path` entries as POSIX and convert safely to local paths.
  - Example: `Path(bundle_root, *path.split("/"))`

## 6. Acceptance criteria
- New test module exists under `tests/` (name TBD in DS).
- Export completeness test passes.
- Manifest integrity assertions pass.
- Tests run cleanly on Windows.

## 7. QA / Verification
- Run tests locally.
- (Optional) Introduce a deliberate manifest mismatch to confirm the test fails.

## 8. Dependencies
- E1.S2 determinism tests completed (it is).

## 9. Next story
After this story:
- E2.S1 (presets)
- E4.S2 (fast CI suite)
