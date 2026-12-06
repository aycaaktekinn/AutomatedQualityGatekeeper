# Basis path testing of the scoring engine

McCabe complexity V(G) = number of linearly independent paths = minimum number of tests that
cover every path. Tests are in `backend/tests/test_basis_paths.py`; all pass in CI.

## maintainability_score — V(G) = 5

| Path | Condition | Test |
| --- | --- | --- |
| P1 | `functions == 0` and no lint metric → not measured | `test_m_p1_nothing_to_measure_returns_none` |
| P2 | `functions > 0` → average and ratio computed | `test_m_p2_functions_present_uses_average_and_ratio` |
| P3 | `functions == 0`, lint present → defaults (average 1, ratio 0) | `test_m_p3_no_functions_but_lint_uses_defaults` |
| P4 | `functions > 0`, short-circuit `and`, lint missing → counted as 0 | `test_m_p4_functions_without_lint_metric` |
| P5 | all penalties at their caps → score floors at 0 | `test_m_p5_low_maintainability_index_is_penalised_and_capped` |

## reliability_score — V(G) = 6

| Path | Condition | Test |
| --- | --- | --- |
| P1 | no error-handling metric → not measured | `test_r_p1_not_measured` |
| P2 | no production files → ratio 1.0, no test penalty | `test_r_p2_no_production_files_counts_as_fully_tested` |
| P3 | ratio = 0 → penalty 30 | `test_r_p3_to_p6_test_ratio_branches[P3 no tests]` |
| P4 | ratio < 0.1 → penalty 20 | `test_r_p3_to_p6_test_ratio_branches[P4 ratio < 0.1]` |
| P5 | ratio < 0.3 → penalty 10 | `test_r_p3_to_p6_test_ratio_branches[P5 ratio < 0.3]` |
| P6 | ratio ≥ 0.3 → no penalty | `test_r_p3_to_p6_test_ratio_branches[P6 ratio >= 0.3]` |

## security_score — V(G) = 3

| Path | Condition | Test |
| --- | --- | --- |
| P1 | not measured | `test_s_p1_not_measured` |
| P2 | no high-severity finding → no cap | `test_s_p2_no_high_findings_no_cap` |
| P3 | high-severity finding → capped at 74 | `test_s_p3_high_finding_caps_at_74` |

## score — V(G) = 6

| Path | Condition | Test |
| --- | --- | --- |
| P1 | nothing measured → no grade | `test_score_p1_nothing_measured` |
| P2 | all three measured | `test_score_p2_all_three_measured` |
| P3 | only maintainability measured → full weight | `test_score_p3_only_maintainability_measured_gets_full_weight` |
| P4 | security not measured → weights re-normalised | `test_score_p4_weights_renormalised_without_security` |
| P5 | weighted overall with capped security → grade | `test_score_p5_weighted_overall_and_grade` |
| P6 | input order does not change the result (determinism) | `test_score_p6_order_of_metrics_does_not_matter` |

## check_repository_metadata (cloner.py) — V(G) = 6

| Path | Condition | Test |
| --- | --- | --- |
| P1 | HTTP 404 → "not found or not public" | `test_metadata_404_means_not_found_or_private` |
| P2 | other HTTP error (rate limit) → check skipped | `test_metadata_rate_limit_skips_the_check` |
| P3 | network error → check skipped | `test_metadata_network_error_skips_the_check` |
| P4 | invalid JSON → check skipped | `test_metadata_invalid_json_skips_the_check` |
| P5 | private repository → rejected | `test_metadata_private_repository_rejected` |
| P6 | size above 200 MB → rejected; 199 and 200 MB accepted | `test_metadata_size_boundary` (3 cases) |
