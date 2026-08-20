import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))
from ml.evaluation.metrics import average_precision_at_k, ndcg_at_k, precision_at_k, recall_at_k


def test_precision_and_recall_perfect_match():
    recommended = ["a", "b", "c"]
    relevant = {"a", "b", "c"}
    assert precision_at_k(recommended, relevant, 3) == 1.0
    assert recall_at_k(recommended, relevant, 3) == 1.0


def test_precision_and_recall_no_match():
    recommended = ["x", "y", "z"]
    relevant = {"a"}
    assert precision_at_k(recommended, relevant, 3) == 0.0
    assert recall_at_k(recommended, relevant, 3) == 0.0


def test_ndcg_rewards_earlier_hits():
    relevant = {"a"}
    ndcg_first = ndcg_at_k(["a", "b", "c"], relevant, 3)
    ndcg_last = ndcg_at_k(["b", "c", "a"], relevant, 3)
    assert ndcg_first == 1.0
    assert ndcg_last < ndcg_first


def test_average_precision_at_k():
    recommended = ["a", "x", "b"]
    relevant = {"a", "b"}
    # hit at rank1 (prec=1/1), hit at rank3 (prec=2/3) -> avg = (1 + 2/3)/2
    assert round(average_precision_at_k(recommended, relevant, 3), 4) == round((1 + 2/3) / 2, 4)
