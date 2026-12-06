# Local Consolidation Inventory (`D:\annapurna`)

> **Important Working-Report Notice (`R2`):** `LOCAL_CONSOLIDATION_INVENTORY.md` is an uncommitted local working report and is **explicitly excluded from the PR commit plan**. Do not stage or commit this file.

---

## Executive Summary & Baseline Comparison (`origin/main`)

- **Local repository:** `D:\annapurna`
- **Remote baseline:** `origin/main` at `https://github.com/Satwik0212/affo.git` — commit `cd684d054410743e10a78ce6372ffcb32cad79ab` (`Merge pull request #3 from Satwik0212/fix/storefront-ui-accessibility`)
- **Current local branch / HEAD:** `main` at `cd684d054410743e10a78ce6372ffcb32cad79ab`
- **Comparison against `origin/main`:**
  - **Tracked file diffs (`git diff origin/main`, `git diff --stat`, `git diff --cached --stat`):** **0 changes** across all 315 tracked files.
  - **Local commits ahead of `origin/main` (`git log --oneline origin/main..HEAD` and across all `refs/heads/*`):** **0 commits**.
  - **Origin commits missing locally (`git log --oneline HEAD..origin/main`):** **0 commits**.
  - **Non-ignored untracked files (`git status --porcelain=v1 --untracked-files=all` prior to writing this report):** **0 files**.
  - **Stashed changes (`git stash list`):** **0 stashes**.
  - **Local-only artifacts on disk (all gitignored):** `backend/.env` (local secret/environment configuration, contents not read), `frontend/node_modules/`, `frontend/dist/`, `backend/.pytest_cache/`, and `backend/**/__pycache__/`.
- **Conclusion:** Local `main` in `D:\annapurna` is already fast-forwarded to `origin/main` (`cd684d054410743e10a78ce6372ffcb32cad79ab`), with 9 historical local feature/CI branches that are ancestors of `origin/main` (1 to 22 commits behind) and 0 unmerged local code changes. No unclassifiable files or sensitive conflicts exist.

---

## Phase 1 — Read-Only Inventory (All 11 Required Items from `R1`)

### 1. Current Branch and Commit
- **Current branch (`git branch --show-current`):** `main`
- **HEAD SHA (`git rev-parse HEAD`):** `cd684d054410743e10a78ce6372ffcb32cad79ab`
- **HEAD commit subject:** `cd684d0 Merge pull request #3 from Satwik0212/fix/storefront-ui-accessibility`
- **Worktrees / Git structure:** Single worktree at `D:\annapurna` with single `.git` directory (no submodules or nested repositories).

### 2. Remote URLs (`git remote -v`)
- `origin  https://github.com/Satwik0212/affo.git (fetch)`
- `origin  https://github.com/Satwik0212/affo.git (push)`

### 3. Relationship Between Local Branches and Origin Branches
All 10 pre-existing local branches have `0` commits ahead of `origin/main`. The 9 non-`main` branches are historical merged branches behind `origin/main` and **must be preserved without deletion per `R6`**:

| Local Branch | Local SHA | Upstream Tracking | Ahead of `origin/main` | Behind `origin/main` | Preservation & Merge Context |
|---|---|---|---|---|---|
| `main` (HEAD) | `cd684d054410743e10a78ce6372ffcb32cad79ab` | `origin/main` | `0` | `0` | Current `HEAD`; exact match with `origin/main` |
| `ci/backend-ci` | `6e6f8782c6f3df7d1f7d87a183ee66993def5a77` | `origin/ci/backend-ci` | `0` | `16` | Merged into `main` via PR #7 (`b785e90`); preserve untouched (`R6`) |
| `feat/cart-inventory-schema` | `ef2de18ff8f0e0f0d2a5a83cb35277549113db24` | `origin/feat/cart-inventory-schema` | `0` | `12` | Merged into `main` via PR #9 (`fd6e2e0`); preserve untouched (`R6`) |
| `feat/catalogue-schema` | `2d0a72ae8264cffbb8174a8c29cae9b162ffd699` | `origin/feat/catalogue-schema` | `0` | `19` | Merged into `main` via PR #6 (`12e2c87`); preserve untouched (`R6`) |
| `feat/catalogue-ui` | `fa55cf7794f0a66b27ffbeee4075ade5de711d6d` | `origin/feat/catalogue-ui` | `0` | `22` | Merged into `main` via PR #2 (`169cde9`); preserve untouched (`R6`) |
| `feat/db-foundation` | `6f34108b60376d0ad7b9ef3f08208ce04ded2a49` | `origin/main` (`[behind 22]`) | `0` | `22` | Points to PR #1 merge commit (`Merge pull request #1 from Satwik0212/fix/api-client-contract`); preserve untouched (`R6`) |
| `feat/db-foundation-s1` | `3e1031e26c68ac187ef951bd85a66fd276c213c5` | `origin/feat/db-foundation-s1` | `0` | `21` | Merged into `main` via PR #5 (`78bb907`); preserve untouched (`R6`) |
| `feat/identity-schema` | `541f880cf7608b94c9337d5eb88b6e3fb01eb153` | `origin/feat/identity-schema` | `0` | `14` | Merged into `main` via PR #8 (`7209d6c`); preserve untouched (`R6`) |
| `feat/orders-payments-schema` | `d0940bf49bfdc5fdbd4452e49771f271773e695e` | `origin/feat/orders-payments-schema` | `0` | `10` | Merged into `main` via PR #10 (`3a0f6d2`); preserve untouched (`R6`) |
| `fix/storefront-ui-accessibility` | `6b0e9daac4513e72a0729f259e8d24043cfa1a91` | `origin/fix/storefront-ui-accessibility` | `0` | `1` | Merged into `main` via PR #3 (`cd684d0`); preserve untouched (`R6`) |

**Remote-only tracking refs on `origin` (no matching local branch name):**
- `origin/HEAD -> origin/main` (`cd684d0`)
- `origin/ci/fix-workflow-triggers` (`1d11b23` — merged via PR #4 `2d81598`)
- `origin/fix/api-client-contract` (`718fbf6` — merged via PR #1 `6f34108`)

### 4. `git status --short --untracked-files=all`
- **Pre-report / pre-snapshot output:** *(empty — 0 lines; 0 staged, 0 unstaged, 0 non-ignored untracked files)*.
- **Post-report status:** Will show only `?? LOCAL_CONSOLIDATION_INVENTORY.md` (this uncommitted working report).

### 5. Modified Tracked Files
- **None** (`git diff --stat` and `git diff --cached --stat` both returned empty output).

### 6. Untracked Files (Non-Ignored vs. Ignored)
- **Non-ignored untracked files (pre-report):** **None**.
- **Ignored local files / directories (`git status --short --ignored --untracked-files=all`):**
  - `backend/.env` — 1 file, `559` bytes
  - `backend/.pytest_cache/` — 5 files, `11,695` bytes (`.gitignore`, `CACHEDIR.TAG`, `README.md`, `v/cache/lastfailed`, `v/cache/nodeids`)
  - `backend/**/__pycache__/` — 22 `__pycache__` directories containing Python 3.12 bytecode (`*.cpython-312.pyc`) across `app/`, `migrations/`, and `tests/`
  - `frontend/dist/` — 101 files, `125,193,862` bytes (Vite build artifacts)
  - `frontend/node_modules/` — 15,806 files, `162,842,693` bytes (installed npm dependencies)

### 7. Stashed Changes (`git stash list`)
- **Empty** (0 stashes).

### 8. Local Commits Not Present on `origin/main`
- `git log --oneline origin/main..HEAD`: **Empty** (0 commits).
- Across all 10 pre-existing local branches (`refs/heads/*`): `ahead=0` for every branch.

### 9. Origin Commits Not Present Locally
- `git log --oneline HEAD..origin/main`: **Empty** (0 commits).
- `git diff --stat origin/main`: **Empty** (0 diffs).

### 10. Local Files That May Contain Secrets or Machine-Specific Data
- **`D:\annapurna\backend\.env`**
  - **Size / Last Modified:** `559` bytes, `12/5/2026 12:32:13 PM`
  - **Gitignore verification:** `git check-ignore -v backend/.env` -> `.gitignore:2:.env  backend/.env`
  - **Contents:** **NOT read or printed** per strict secret-protection rules (`R1`/`R6`).
- **Tracked template files verified to contain only non-secret placeholders:**
  - `D:\annapurna\backend\.env.example` (`573` bytes — uses `CHANGE_ME` placeholder DB credentials)
  - `D:\annapurna\frontend\.env.example` (`250` bytes — `VITE_DATA_MODE=demo`, `VITE_API_BASE_URL=http://localhost:8000/api/v1`)
- **Other sensitive patterns scan (`.venv`, `*.pem`, `*.key`, `*.db`, `*.sqlite*`, `*.log`):** **None found** outside `node_modules/` / `.git/`.

### 11. Domain Breakdown of Local Work
- **Tracked repository baseline (315 tracked files on `cd684d0`, identical to `origin/main`):**
  - `backend/` (`152` tracked files): FastAPI + SQLAlchemy + Alembic S1–S5 schemas, models, repositories/services/tests, plus Alembic versions `20261205_0001_baseline.py` through `20261205_0005_checkout_orders_payments_schema.py`.
  - `frontend/` (`145` tracked files): Vite + React + TypeScript storefront and admin UI (`PR #1`, `#2`, `#3` merged).
  - `docs/` (`9` tracked files): Architecture, PRD, database design, coordination guide, and rules.
  - `.github/` (`3` tracked files): `backend-ci.yml`, `frontend-ci.yml`, `pull_request_template.md`.
  - `infra/` (`3` tracked files): placeholder infrastructure scripts and README.
  - Root (`3` tracked files): `.editorconfig`, `.gitignore`, `README.md`.
- **Local-only differences vs. `origin/main`:**
  - Local configuration/secrets (ignored): `backend/.env`.
  - Generated build/cache/dependency artifacts (ignored): `frontend/node_modules/`, `frontend/dist/`, `backend/.pytest_cache/`, `backend/**/__pycache__/`.
  - Working consolidation inventory (untracked, excluded from commits): `LOCAL_CONSOLIDATION_INVENTORY.md`.
  - Local uncommitted source/migration/doc edits: **None**.

---

## Phase 2 — File-by-File Inspection & Classification Table

Every difference and local artifact in `D:\annapurna` was inspected by verifying git diffs (`git diff origin/main`, `git diff --cached`), `.gitignore` rules, file metadata/content (excluding `backend/.env` secret values), and directory structure:

| Exact Path | Git Status | Inspection / Diff Basis | Classification | Preserve? | Commit? | Reason | Conflict Risk vs `origin/main` |
|---|---|---|---|---|---|---|---|
| `(all 315 tracked files on main @ cd684d0)` | Clean / Tracked (`HEAD == origin/main`) | `git diff origin/main`, `git diff --stat`, and `git diff --cached --stat` are all empty; `git rev-list --count origin/main..main` = `0` | Already present on GitHub (`origin/main`) | **Yes** | **No** (already committed on `origin/main`) | Tracked repository state matches `origin/main` byte-for-byte with 0 local modifications | None |
| `backend/.env` | Ignored (`!!`, `.gitignore:2:.env`) | Verified via `git check-ignore -v` and `Get-Item` (`559` bytes, `12/5/2026 12:32:13 PM`); contents NOT read per secret-protection rule; template verified in `backend/.env.example` | Local environment file (secrets / machine-specific config) | **Yes** | **No** | Contains local DB/runtime secrets; must remain untracked, gitignored, and preserved on disk | None |
| `backend/.env.example` | Clean / Tracked | Read full file (`15` lines, `573` bytes); contains only `CHANGE_ME` placeholders and non-secret defaults | Already present on GitHub (`origin/main`) | **Yes** | **No** (already committed on `origin/main`) | Tracked template with zero local diff against `origin/main` | None |
| `frontend/.env.example` | Clean / Tracked | Read full file (`5` lines, `250` bytes); contains only `VITE_DATA_MODE=demo` and localhost API URL | Already present on GitHub (`origin/main`) | **Yes** | **No** (already committed on `origin/main`) | Tracked template with zero local diff against `origin/main` | None |
| `frontend/node_modules/` | Ignored (`!!`, `.gitignore:21:node_modules/`) | Enumerated `15,806` files (`162,842,693` bytes) via `Get-ChildItem` and `git status --short --ignored` | Generated output / installed dependencies | **Yes** (reuse locally for `npm run build`) | **No** | Standard npm dependency directory ignored by `.gitignore`; must never be committed (`R6`) | None |
| `frontend/dist/` | Ignored (`!!`, `.gitignore:22:dist/`) | Enumerated `101` files (`125,193,862` bytes) via `Get-ChildItem` and `git status --short --ignored` | Generated output | **Optional** (local build output, refreshed by `npm run build`) | **No** | Vite production build output ignored by `.gitignore`; must never be committed (`R6`) | None |
| `backend/.pytest_cache/` | Ignored (`!!`, `.gitignore:14:.pytest_cache/`) | Enumerated `5` files (`11,695` bytes): `.gitignore`, `CACHEDIR.TAG`, `README.md`, `v/cache/lastfailed`, `v/cache/nodeids` | Generated output / test cache | **Optional** (local test metadata) | **No** | Pytest cache ignored by `.gitignore`; must never be committed (`R6`) | None |
| `backend/**/__pycache__/` | Ignored (`!!`, `.gitignore:7:__pycache__/`) | Enumerated `22` `__pycache__` directories containing `*.cpython-312.pyc` across `app/`, `migrations/`, and `tests/` | Generated output / bytecode cache | **Optional** (recreated by Python 3.12) | **No** | Python bytecode cache ignored by `.gitignore`; must never be committed (`R6`) | None |
| `LOCAL_CONSOLIDATION_INVENTORY.md` | Untracked (`??`, working report created in Phase 3) | This file; consolidation audit report generated per `R2` | Temporary/working report (excluded from PR commit plan) | **Yes** (locally during consolidation review) | **No** (**excluded from PR commit plan per `R2`**) | Explicitly specified in `R2` as an uncommitted working report excluded from the PR commit plan | None |

### Unclassifiable Files & Sensitive Conflict Assessment
- **Unclassifiable files:** **None.**
- **Conflicts involving product behavior, API contracts, database schema, authentication, payments, or deployment assumptions:** **None** (0 local tracked diffs or unmerged commits vs. `origin/main`).

---

## Phase 3 — Safety Snapshot Verification

The Phase 3 safety snapshot was created **before** creating `LOCAL_CONSOLIDATION_INVENTORY.md`, capturing the exact pre-consolidation repository state:

- **Pre-snapshot `git status --porcelain=v1 --untracked-files=all`:** Empty (`0` lines)
- **Snapshot branch created:** `backup/pre-consolidation-20261206` (created via `git branch backup/pre-consolidation-20261206 HEAD`)
- **Snapshot verification checks:**
  - `git rev-parse --verify backup/pre-consolidation-20261206` -> `cd684d054410743e10a78ce6372ffcb32cad79ab` (exit code `0`)
  - `git branch --show-current` -> `main` (unchanged)
  - `git rev-parse HEAD` -> `cd684d054410743e10a78ce6372ffcb32cad79ab` (unchanged)
  - `git ls-tree -r --name-only backup/pre-consolidation-20261206` -> `315` tracked files; **0** `.env` (only tracked `backend/.env.example` and `frontend/.env.example`), `node_modules`, `dist`, `__pycache__`, or `.pytest_cache` paths included.
- **Preserved pre-existing branches:** All 10 existing local branches (`main` plus the 9 behind-`origin/main` branches listed in Phase 1 Item 3) remain untouched.
- **Next Gate:** Execution pauses here (**Pause Gate 1**) for Satwik's confirmation before creating/switching to `chore/consolidate-satwik-local-work` or running any Phase 4 synchronization commands.
