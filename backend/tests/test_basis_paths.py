"""Basis path tests for the scoring engine (Phase 4, white-box).

McCabe complexity V(G) of a function equals the number of linearly independent
paths through it, and therefore the minimum number of tests that exercise every
one of them. Each test below is named after the path it drives. The table in
docs/phase4/basis-paths.md maps paths to tests.

    maintainability_score  V(G) = 5
    reliability_score      V(G) = 6
    security_score         V(G) = 3
    score                  V(G) = 6
"""

import pytest

from app.analyzers.base import Characteristic as C
from app.scoring import maintainability_score, reliability_score, score, security_score

# --- maintainability_score (V(G) = 5) --------------------------------------------


def test_m_p1_nothing_to_measure_returns_none():
    """P1: functions == 0 and no lint metric -> not measured."""
    assert maintainability_score({}, 1.0).value is None


def test_m_p2_functions_present_uses_average_and_ratio():
    """P2: functions > 0 -> both ternaries take the 'measured' branch."""
    result = maintainability_score({"functions": 4, "complexity_sum": 24, "high_complexity_functions": 1,
                                    "lint_issues": 0, "maintainability_index": 80}, 1.0)
    assert result.details["average_complexity"] == 6.0
    assert result.details["high_complexity_ratio"] == 0.25
    assert result.value == 100 - 10 - 30  # avg penalty (6-4)*5, high ratio penalty capped at 30


def test_m_p3_no_functions_but_lint_uses_defaults():
    """P3: functions == 0 but lint exists -> ternaries take the default branch (avg 1, ratio 0)."""
    result = maintainability_score({"lint_issues": 10}, 1.0)
    assert result.details["average_complexity"] == 1.0
    assert result.details["high_complexity_ratio"] == 0.0
    assert result.value == 85.0  # only the lint penalty: 10 per kloc * 1.5


def test_m_p4_functions_without_lint_metric():
    """P4: functions > 0 and the short-circuit 'and' stops early; missing lint counts as 0."""
    result = maintainability_score({"functions": 2, "complexity_sum": 2}, 1.0)
    assert result.details["lint_issues_per_kloc"] == 0.0
    assert result.value == 100.0


def test_m_p5_low_maintainability_index_is_penalised_and_capped():
    """P5: every penalty at its cap -> score floors at 0, never negative."""
    result = maintainability_score({"functions": 1, "complexity_sum": 50, "high_complexity_functions": 1,
                                    "lint_issues": 1000, "maintainability_index": 0}, 1.0)
    assert result.details["maintainability_index_penalty"] == 15.0
    assert result.value == 0.0


# --- reliability_score (V(G) = 6) ------------------------------------------------

BASE = {"error_handling_issues": 0}


def test_r_p1_not_measured():
    assert reliability_score({}, 1.0).value is None


def test_r_p2_no_production_files_counts_as_fully_tested():
    """P2: production == 0 -> ratio defaults to 1.0, no test penalty."""
    result = reliability_score(BASE | {"test_files": 0, "production_files": 0}, 1.0)
    assert result.details["test_to_source_ratio"] == 1.0
    assert result.details["test_penalty"] == 0.0


@pytest.mark.parametrize("path, tests, production, penalty", [
    ("P3 no tests", 0, 10, 30.0),
    ("P4 ratio < 0.1", 1, 20, 20.0),
    ("P5 ratio < 0.3", 2, 10, 10.0),
    ("P6 ratio >= 0.3", 3, 10, 0.0),
])
def test_r_p3_to_p6_test_ratio_branches(path, tests, production, penalty):
    result = reliability_score(BASE | {"test_files": tests, "production_files": production}, 1.0)
    assert result.details["test_penalty"] == penalty, path


def test_r_error_penalty_is_capped_at_60():
    result = reliability_score({"error_handling_issues": 100, "test_files": 5, "production_files": 5}, 1.0)
    assert result.details["error_handling_penalty"] == 60.0
    assert result.value == 40.0


# --- security_score (V(G) = 3) ---------------------------------------------------


def test_s_p1_not_measured():
    assert security_score({}, 1.0).value is None


def test_s_p2_no_high_findings_no_cap():
    assert security_score({"security_high": 0, "security_medium": 1}, 1.0).value == 88.0


def test_s_p3_high_finding_caps_at_74():
    assert security_score({"security_high": 1}, 100.0).value == 74.0


# --- score (V(G) = 6) ------------------------------------------------------------

FULL = {"functions": 1, "complexity_sum": 1, "lint_issues": 0, "maintainability_index": 100,
        "security_high": 0, "error_handling_issues": 0, "test_files": 1, "production_files": 1}


def test_score_p1_nothing_measured():
    card = score({}, 1.0)
    assert (card.overall, card.grade) == (None, None)


def test_score_p2_all_three_measured():
    card = score(FULL, 1.0)
    assert card.overall == 100.0 and card.grade == "A"


def test_score_p3_only_maintainability_measured_gets_full_weight():
    card = score({"functions": 1, "complexity_sum": 1, "lint_issues": 20}, 1.0)
    assert card.characteristics[C.SECURITY].value is None
    assert card.characteristics[C.RELIABILITY].value is None
    assert card.overall == card.characteristics[C.MAINTAINABILITY].value == 70.0


def test_score_p4_weights_renormalised_without_security():
    metrics = {k: v for k, v in FULL.items() if k != "security_high"} | {"error_handling_issues": 6}
    card = score(metrics, 1.0)
    # maintainability 100 (weight .40) and reliability 40 (weight .25) -> (40 + 10) / 0.65
    assert card.overall == round((0.40 * 100 + 0.25 * 40) / 0.65, 1)


def test_score_p5_weighted_overall_and_grade():
    """P5: one high finding in 100 kloc -> security capped at 74; overall 0.40*100 + 0.35*74 + 0.25*100."""
    card = score(FULL | {"security_high": 1}, 100.0)
    assert card.characteristics[C.SECURITY].value == 74.0
    assert card.overall == 90.9
    assert card.grade == "A"


def test_score_p6_order_of_metrics_does_not_matter():
    reversed_metrics = dict(reversed(list(FULL.items())))
    assert score(FULL, 2.0) == score(reversed_metrics, 2.0)
