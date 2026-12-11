import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rag_core import lexical_support, should_abstain


class FakeChunk:
    def __init__(self, text):
        self.text = text


def test_lexical_support_detects_relevant_terms():
    assert lexical_support("What is the annual leave balance?", "Annual leave balance is 45 days.") > 0.3


def test_lexical_support_is_low_for_unrelated_passage():
    assert lexical_support("What is the annual leave balance?", "The security team reviews access logs.") == 0


def test_abstains_when_no_retrieval_hits():
    assert should_abstain([], "How many leave days?", 0.32)


def test_abstains_when_similarity_is_below_threshold():
    hits = [(FakeChunk("Annual leave is 18 days."), 0.2)]
    assert should_abstain(hits, "How many annual leave days?", 0.32)


def test_abstains_when_passage_has_no_question_support():
    hits = [(FakeChunk("The security team reviews access logs."), 0.8)]
    assert should_abstain(hits, "What is the annual leave balance?", 0.32)


def test_accepts_relevant_passage_above_threshold():
    hits = [(FakeChunk("Annual leave balance is 45 days."), 0.8)]
    assert not should_abstain(hits, "What is the annual leave balance?", 0.32)
