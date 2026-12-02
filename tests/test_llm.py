from resumematch_ai import llm
from resumematch_ai.models import (
    JobDescription,
    MatchDetails,
    MatchResult,
    Resume,
)


def test_match_resume_chain_passes_parsed_resume_to_match(monkeypatch):
    job = JobDescription(role="Engineer")
    resume = Resume(name="Candidate")
    expected_match = MatchResult(
        score=90,
        details=MatchDetails(final_verdict="Good fit"),
    )
    calls = []

    def fake_get_resume(client, resume_text):
        calls.append(("resume", client, resume_text))
        return resume

    def fake_get_match(client, received_job, received_resume):
        calls.append(("match", client, received_job, received_resume))
        return expected_match

    monkeypatch.setattr(llm, "get_resume", fake_get_resume)
    monkeypatch.setattr(llm, "get_match", fake_get_match)

    parsed_resume, match = llm.match_resume_chain(
        "fake-client", job, "resume text"
    )

    assert parsed_resume is resume
    assert match is expected_match
    assert calls == [
        ("resume", "fake-client", "resume text"),
        ("match", "fake-client", job, resume),
    ]
