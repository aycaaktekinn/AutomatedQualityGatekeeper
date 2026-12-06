# Code review log

Findings from automated gates and reviews, and what we changed. Raw tool output for round 1 is in
`review-round1-ruff.txt`.

## Round 1 — first backend version (quality gate G2)

| # | Found by | Finding | Change | Requirement |
| --- | --- | --- | --- | --- |
| 1 | Ruff S607 | `git` was started by a partial path, so a manipulated `PATH` could run another program | Resolve `git` once with `shutil.which` and call it by absolute path | SR-03, R5 |
| 2 | Ruff S608 / Bandit B608 | `update_analysis` built its SQL from strings (keys were allow-listed, but the pattern is risky) | One static `UPDATE … COALESCE(?, column)` statement, no string building | NFR-03 |
| 3 | Ruff C901 | `create_app` had McCabe complexity 14 (limit 10) because every endpoint was nested in it | Endpoints moved to `app/api.py` as an `APIRouter`; factory is now 4 lines of logic | NFR-05 |
| 4 | xenon / Radon | `build_snapshot` had McCabe complexity 11 | Limits extracted into a `_Budget` class and per-file logic into `_visit_file` | NFR-05 |
| 5 | Ruff S310 | `urlopen` on a URL built from input | Reviewed: scheme and host are fixed and owner/name are validated first; suppression documented in code | R4 |
| 6 | Bandit warnings | `# nosec` comments with free text after them were parsed as test IDs | Explanations moved to the line above, `# nosec` keeps only the rule ID | — |

## Round 2 — frontend (E2E and dogfooding)

| # | Found by | Finding | Change | Requirement |
| --- | --- | --- | --- | --- |
| 7 | axe-core in Playwright | Status pill text `#1f8a4c` on white had contrast 4.37:1, below WCAG AA 4.5:1 | Darker green `#1a7a43` | NFR-13 |
| 8 | Playwright | Filter test read the table once, before the debounced filter applied (flaky test) | Test now waits until no non-matching row is left | Test quality |
| 9 | Dogfooding (our own tool) | `AnalysisPage` component had McCabe complexity 16 | Split into `Summary`, `ScoreCards`, `ToolsCard`, `HistoryCard` | NFR-05 |
| 10 | ESLint react-refresh | Helper functions exported from a component file break fast refresh | Helpers moved to `format.ts` | Maintainability |

## Round 3 — calibration on real repositories

| # | Found by | Finding | Change | Requirement |
| --- | --- | --- | --- | --- |
| 11 | Manual review of results (psf/requests) | Security score was 0: 127 of 129 Bandit findings were in test files (e.g. HTTP calls without timeout in tests) | Security findings in test files are ignored and counted separately; new test with a planted insecure test file | NFR-10, NFR-11 |

After the fix: psf/requests B (89.2), pallets/flask B (85.9), pallets/itsdangerous B (86.3).

## Round 4 — first CI run on GitHub

| # | Found by | Finding | Change | Requirement |
| --- | --- | --- | --- | --- |
| 12 | GitHub Actions (G2) | Tests passed locally with `python -m pytest` but failed in CI with plain `pytest`: `ModuleNotFoundError: app` | `pythonpath = ["."]` in the pytest configuration, so both commands behave the same | Portability (NFR-07) |
| 13 | GitHub Actions warning | Actions pinned to versions that run on deprecated Node.js 20 | Updated to `checkout@v5`, `setup-python@v6`, `setup-node@v5` | Maintainability |

## Round 5 — first user test (an analysis never finished)

| # | Found by | Finding | Change | Requirement |
| --- | --- | --- | --- | --- |
| 14 | User test | Clones were written to `backend/data/work`; with `uvicorn --reload` every cloned `.py` file could restart the server in the middle of a run | Clones go to the system temp folder; README uses `--reload-dir app`; regression test | NFR-15 |
| 15 | User test | No way to stop a long analysis, and Radon/Lizard had no time limit | FR-14 implemented: Stop button, `POST /api/analyses/{id}/cancel`, processes polled and killed within a second, 10-minute limit for the whole run | FR-14, SR-01, R3 |
| 16 | User test | The UI only showed "Analysing…", so a long run looked frozen | Current stage (cloning, running radon, …) and elapsed time shown | NFR-06, NFR-14 |

## Round 6 — new UI from the Stitch design (v0.2)

| # | Found by | Finding | Change | Requirement |
| --- | --- | --- | --- | --- |
| 17 | Design review | The Stitch export loads Tailwind and fonts from third-party CDNs, which our Content-Security-Policy forbids | Design rebuilt in our own CSS; Inter and JetBrains Mono bundled with the app | R8 |
| 18 | Design review | The design showed data the system does not have (live log, job IDs, worker PIDs, portability score, quality-gate pass, fix suggestions) | Left out; only real data is shown (stages, tool versions, per-characteristic grades, history) | Honesty of the report, FR-15 |
| 19 | axe-core (light) | Tinted chips and pills had 4.25–4.39:1 contrast | Darker text colours for every grade | NFR-13 |
| 20 | axe-core | White "GRADE" caption on the B badge had 2.93:1 | Darker grade fills (white text >= 4.5:1) | NFR-13 |
| 21 | axe-core | Links inside text were distinguished only by colour | Links in running text are underlined | NFR-13 |
| 22 | axe-core | `aria-expanded` on a table row is not allowed | Each issue has a real button that expands the code snippet | NFR-13 |
| 23 | Playwright | Stop now asks for confirmation; tests used the old select-based filter | Tests updated; accessibility now checked in light and dark mode and on the results page | Test quality |
| 24 | CI (Phase 4) | Results-page accessibility test opened "the first report" in the recent list; with the new black-box tests running in parallel that report could be one with no findings table, so the test failed in CI | Test analyses a known repository itself and no longer depends on test order | Test quality |

## Gate status after all rounds

- Ruff: 0 issues · xenon: every function McCabe ≤ 10, average 2.6 · Bandit: 0 medium/high
- 129 backend tests, branch coverage 94.5% · 13 Playwright E2E tests incl. accessibility (Chromium, Firefox, WebKit in CI)
- Dogfooding: our own repository scores **A (97.5)**
