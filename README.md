# Automated Quality Gatekeeper

A lightweight, SonarQube-like web tool. Paste a public GitHub repository URL and get an
**A–E quality grade** based on ISO/IEC 25010: maintainability, security and reliability.

Software Quality Standards — Group Project · Ayça, Tuğçe, Sidar, Celal, Mert, Kemal

## Run it

**With Docker (recommended):**

```bash
docker compose up --build
# open http://localhost:8000
```

**Without Docker (development):**

```bash
# backend
cd backend
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --reload-dir app --port 8000

# Note: keep --reload-dir app. Clones go to the system temp folder, but watching the whole
# backend folder would still restart the server on unrelated file changes.

# frontend (second terminal, hot reload on http://localhost:5173)
cd frontend
npm install
npm run dev
```

API documentation (OpenAPI): http://localhost:8000/docs

## User accounts (v0.3)

Sign up with a username and password; each user sees only the analyses they started.
Settings (environment variables): `QG_ALLOW_SIGNUP` (default `true`), `QG_SESSION_DAYS` (default `30`),
`QG_MAX_ANALYSES_PER_HOUR` (per user, default `5`), `QG_MAX_REGISTRATIONS_PER_HOUR` (per address, default `5`).
Design: [docs/decisions.md](docs/decisions.md) D11.

## Test it

```bash
cd backend
pytest --cov                     # unit, integration, white-box and contract tests, coverage gate 85%
ruff check .                     # lint
xenon --max-absolute B app       # McCabe complexity <= 10 per function
bandit -r app -ll                # security scan
python scripts/dogfood.py        # the tool grades its own code; fails below B

cd ../frontend
npx playwright install chromium
npx playwright test              # E2E, black-box scenarios, accessibility; app must run on :8000
CROSS_BROWSER=1 npx playwright test   # also Firefox and WebKit (needs: npx playwright install)
```

## What it measures (v0.1)

| Characteristic | Weight | Python | JavaScript / TypeScript |
| --- | --- | --- | --- |
| Maintainability | 40% | Radon (McCabe, maintainability index), Ruff | Lizard (McCabe) |
| Security | 35% | Bandit | not measured yet |
| Reliability (approximate) | 25% | error-handling rules, test ratio | empty `catch`, test ratio |

Grades: A ≥ 90 · B 75–89 · C 60–74 · D 40–59 · E < 40.

## Project structure

```
backend/app/
  api.py            REST endpoints
  repo_url.py       strict GitHub URL validation (SSRF / injection protection)
  cloner.py         secure shallow clone and file limits
  analyzers/        one adapter per tool, common Finding schema
  auth.py           user accounts: sign-up, sign-in, cookie sessions
  scoring.py        pure, deterministic scoring engine
  pipeline.py       clone -> analyse -> score -> store -> delete clone
  db.py             SQLite storage
backend/tests/      163 tests: unit, white-box (basis paths, cloner), API, planted-issues reference repo
frontend/src/       React + TypeScript UI
frontend/e2e/       Playwright end-to-end, black-box (BB-xx) and accessibility tests
docs/               design decisions and code review log
```

## Quality gates

| Gate | Where | Checks |
| --- | --- | --- |
| G1 | `pre-commit` on each laptop | Ruff, gitleaks, large files |
| G2 | GitHub Actions on every PR | Ruff, McCabe ≤ 10, Bandit, pip-audit, npm audit, tests + 85% coverage, own grade ≥ B, E2E + accessibility, gitleaks |
| G4 | every run, publish on `main` | hardened container start, non-root check, Trivy image scan, OWASP ZAP baseline, image pushed to GHCR |

Deployment and rollback: [docs/DEPLOY.md](docs/DEPLOY.md).

## Phase 4: testing and quality assurance

- White-box: [basis path table](docs/phase4/basis-paths.md), `tests/test_basis_paths.py`, `tests/test_cloner.py`
- Black-box: `frontend/e2e/blackbox.spec.ts` (BB-03, BB-07, BB-10, BB-11, BB-12, BB-13), Chromium + Firefox + WebKit in CI
- User test: [kit](docs/phase4/user-test-kit.md) and [results](docs/phase4/user-test-results.md)
- Defects: GitHub Issues with the *Bug report* template
- McCabe per module: `python backend/scripts/complexity_report.py` → [report](docs/phase4/mccabe-report.md)

See [docs/decisions.md](docs/decisions.md) and [docs/code-review-log.md](docs/code-review-log.md).

## AI usage

Parts of this project were drafted with AI assistance (Claude by Anthropic) and reviewed by the team.
Every use is recorded in the DIR declaration in the project report.
