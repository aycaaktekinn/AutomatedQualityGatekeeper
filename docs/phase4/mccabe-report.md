# McCabe complexity per module

Commit `ea2c2b7` · limit 10 per function (CI gate) · functions over the limit: **0**

## Backend (Python, Radon)

| Module | Functions | Average | Max | Most complex | Maintainability index |
| --- | --- | --- | --- | --- | --- |
| `app/analyzers/__init__.py` | 1 | 1.00 | 1 | `default_analyzers` (1) | 100.0 |
| `app/analyzers/base.py` | 6 | 1.00 | 1 | `Finding.to_dict` (1) | 66.7 |
| `app/analyzers/complexity.py` | 5 | 3.00 | 7 | `RadonAnalyzer.run` (7) | 59.8 |
| `app/analyzers/external.py` | 5 | 3.60 | 7 | `BanditAnalyzer.run` (7) | 67.7 |
| `app/analyzers/reliability.py` | 6 | 4.17 | 9 | `python_error_handling_issues` (9) | 59.9 |
| `app/analyzers/snippets.py` | 1 | 5.00 | 5 | `read_snippet` (5) | 59.8 |
| `app/api.py` | 11 | 1.64 | 3 | `_enforce_limits` (3) | 45.0 |
| `app/auth.py` | 17 | 1.88 | 5 | `login` (5) | 54.2 |
| `app/cloner.py` | 8 | 4.75 | 7 | `_is_test_file` (7) | 53.1 |
| `app/control.py` | 12 | 1.67 | 4 | `RunControl.checkpoint` (4) | 65.2 |
| `app/db.py` | 21 | 2.00 | 5 | `Database.update_analysis` (5) | 46.7 |
| `app/main.py` | 2 | 2.00 | 2 | `create_app` (2) | 65.1 |
| `app/masking.py` | 1 | 1.00 | 1 | `mask_secrets` (1) | 100.0 |
| `app/pipeline.py` | 7 | 4.29 | 8 | `_run` (8) | 52.4 |
| `app/repo_url.py` | 3 | 3.00 | 7 | `parse_repo_url` (7) | 71.9 |
| `app/scoring.py` | 6 | 4.00 | 6 | `reliability_score` (6) | 57.0 |

**Total:** 112 functions, average 2.57, max 9; simple (1-5): 101, moderate (6-10): 11, complex (11+): 0

## Frontend (TypeScript, Lizard)

| Module | Functions | Average | Max | Most complex | 
| --- | --- | --- | --- | --- |
| `src/App.tsx` | 15 | 1.53 | 5 | `Header` (5) |
| `src/api.ts` | 14 | 1.57 | 8 | `request` (8) |
| `src/components.tsx` | 5 | 2.60 | 4 | `GradeBadge` (4) |
| `src/format.ts` | 8 | 2.12 | 6 | `languageOf` (6) |
| `src/grades.ts` | 3 | 2.00 | 3 | `gradeFor` (3) |
| `src/pages/AnalysisPage.tsx` | 9 | 2.33 | 6 | `load` (6) |
| `src/pages/AuthPage.tsx` | 10 | 2.80 | 7 | `validate` (7) |
| `src/pages/FindingsTable.tsx` | 31 | 1.65 | 8 | `matches` (8) |
| `src/pages/HomePage.tsx` | 17 | 1.88 | 6 | `AnalyseForm` (6) |
| `src/pages/ProgressView.tsx` | 14 | 2.43 | 7 | `(anonymous)` (7) |
| `src/pages/ResultHeader.tsx` | 9 | 2.44 | 4 | `Meta` (4) |
| `src/pages/ScoreCards.tsx` | 9 | 1.89 | 5 | `ScoreCard` (5) |
| `src/pages/SidePanels.tsx` | 14 | 2.36 | 8 | `HistoryCard` (8) |
| `src/theme.ts` | 5 | 2.20 | 5 | `initialTheme` (5) |

**Total:** 163 functions, average 2.02, max 8; simple (1-5): 152, moderate (6-10): 11, complex (11+): 0

