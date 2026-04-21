# Story: E4.S2 — Fast CI Test Suite (Under 1 Minute)

## 1. Summary
Add a minimal Continuous Integration (CI) runner that executes the existing **fast unit test suite** (stdlib `unittest`) on each push/PR.

The goal is fast, deterministic feedback for core generator/export correctness.

## 2. Background / Context
- Current tests live under `tests/` and run via:
  - `python -m unittest discover -s tests -p "test_*.py" -q`
- The test suite is pure Python and should not require PyQt installation.
- The repo currently has **no CI config** (no `.github/workflows/*`, no GitLab/Azure config).

Prerequisite:
- CI will only run once this project is committed to a Git repository and pushed to GitHub.

## 3. Goals
- CI runs automatically on push and pull requests.
- CI completes quickly (target: < 60 seconds typical).
- CI validates the same command developers run locally.

## 4. Non-goals
- Full packaging/release builds.
- UI automation tests.
- Long-running integration tests.

## 5. Requirements

### 5.1 CI provider and workflow
- Use **GitHub Actions** (create `.github/workflows/ci.yml`).
- Workflow triggers:
  - `push`
  - `pull_request`

### 5.2 Environment
- Run on at least one environment:
  - `ubuntu-latest`
- Use a pinned Python version (pick one):
  - `3.11` (recommended)

Optional (recommended given the app targets Windows):
- Add `windows-latest` as a second matrix entry if runtime remains acceptable.

### 5.3 Steps
Workflow steps must:
- Check out repository
- Set up Python
- Run the fast test command:
  - `python -m unittest discover -s tests -p "test_*.py" -q`

### 5.4 Documentation
- Add a short note to `README.md` (create it if absent) describing:
  - local test command
  - that CI runs the same command

## 6. Acceptance criteria
- `.github/workflows/ci.yml` exists.
- A GitHub Actions run successfully executes the unit tests.
- No additional heavy dependencies are installed.

## 7. QA / Verification
- Verify locally that the same test command passes.
- Verify in GitHub that CI triggers on push/PR and passes.

## 8. Dependencies
- None (leverages existing tests).
