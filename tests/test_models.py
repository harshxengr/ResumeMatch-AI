import pytest
from pydantic import ValidationError

from resumematch_ai.models import MatchResult, Resume


def test_resume_uses_independent_list_defaults():
    first = Resume()
    second = Resume()
    first.skills.append("Python")

    assert second.skills == []


def test_match_score_is_bounded():
    with pytest.raises(ValidationError):
        MatchResult(score=101)
