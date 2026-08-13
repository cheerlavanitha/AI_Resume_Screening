import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.ranking import rank_candidates, recommendation_for_score


def test_recommendation_bands():
    assert recommendation_for_score(95) == "Strongly Recommend"
    assert recommendation_for_score(85) == "Strongly Recommend"
    assert recommendation_for_score(84.9) == "Recommend"
    assert recommendation_for_score(70) == "Recommend"
    assert recommendation_for_score(69.9) == "Consider"
    assert recommendation_for_score(50) == "Consider"
    assert recommendation_for_score(49.9) == "Reject"
    assert recommendation_for_score(0) == "Reject"


def test_rank_candidates_orders_highest_first():
    candidates = [
        {"name": "A", "scores": {"overall": 60}},
        {"name": "B", "scores": {"overall": 91}},
        {"name": "C", "scores": {"overall": 75}},
    ]
    ranked = rank_candidates(candidates)
    assert [c["name"] for c in ranked] == ["B", "C", "A"]
    assert ranked[0]["rank"] == 1
    assert ranked[1]["rank"] == 2
    assert ranked[2]["rank"] == 3
