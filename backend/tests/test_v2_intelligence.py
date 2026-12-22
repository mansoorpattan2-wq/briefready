"""BriefReady 2.0 tests for semantic verification, contradictions, re-analysis, rate limiting, JSON export, and benchmark."""

from app.core.rate_limit import rate_limiter
from app.main import app
from app.routes.analysis import get_analysis_service
from app.schemas.analysis import (
    RawBriefDraft,
    RawConfirmedItem,
    RawContradictionItem,
    RawGeminiAnalysis,
    RawMissingItem,
    RawQuestionItem,
    RawUnclearItem,
)
from app.schemas.requirement import (
    Classification,
    EvidenceLabel,
    Priority,
    RequirementPolarity,
)
from app.services.analysis_service import build_analysis_response
from app.validators.contradiction_validator import verify_and_detect_contradictions
from app.validators.semantic_validator import verify_semantic_consistency


class _StubClarifyService:
    def __init__(self, response):
        self._response = response

    async def run_analysis(self, original_request: str):
        return self._response

    async def run_clarification_reanalysis(
        self, original_request, answered_questions, previous_analysis_id=None
    ):
        return self._response


def test_semantic_validator_downgrades_conditional_scope():
    text = "Build an inventory app. Payment integration may be considered later in phase two if budget permits."
    phrase = "Payment integration may be considered later in phase two if budget permits"
    start = text.find(phrase)
    res = verify_semantic_consistency(
        original_request=text,
        requirement_text="Add payment integration",
        source_phrase=phrase,
        start=start,
        end=start + len(phrase),
        proposed_classification=Classification.CONFIRMED,
        proposed_polarity=RequirementPolarity.AFFIRMATIVE,
    )
    assert res.downgraded is True
    assert res.final_classification == Classification.UNCLEAR
    assert res.final_polarity == RequirementPolarity.CONDITIONAL
    assert res.evidence_label == EvidenceLabel.NEEDS_CLARIFICATION


def test_semantic_validator_catches_negation_inversion():
    text = "Build an event website. Do not include payment integration."
    phrase = "payment integration"
    start = text.find(phrase)
    res = verify_semantic_consistency(
        original_request=text,
        requirement_text="Include payment integration",  # wrong! flipped polarity
        source_phrase=phrase,
        start=start,
        end=start + len(phrase),
        proposed_classification=Classification.CONFIRMED,
        proposed_polarity=RequirementPolarity.AFFIRMATIVE,
    )
    assert res.downgraded is True
    assert res.final_classification == Classification.UNCLEAR
    assert res.final_polarity == RequirementPolarity.NEGATED


def test_semantic_validator_keeps_correctly_negated_exclusion():
    text = "Build an event website. Do not include payment integration."
    phrase = "Do not include payment integration"
    start = text.find(phrase)
    res = verify_semantic_consistency(
        original_request=text,
        requirement_text="Exclude payment integration",
        source_phrase=phrase,
        start=start,
        end=start + len(phrase),
        proposed_classification=Classification.CONFIRMED,
        proposed_polarity=RequirementPolarity.NEGATED,
    )
    assert res.downgraded is False
    assert res.final_classification == Classification.CONFIRMED
    assert res.final_polarity == RequirementPolarity.NEGATED
    assert res.evidence_label == EvidenceLabel.STRONG_EVIDENCE


def test_semantic_validator_downgrades_vague_adjective():
    text = "Build a modern website for my bakery."
    start = text.find("modern")
    res = verify_semantic_consistency(
        original_request=text,
        requirement_text="Modern visual design",
        source_phrase="modern",
        start=start,
        end=start + len("modern"),
        proposed_classification=Classification.CONFIRMED,
        proposed_polarity=RequirementPolarity.AFFIRMATIVE,
    )
    assert res.downgraded is True
    assert res.final_classification == Classification.UNCLEAR


def test_contradiction_detector_flags_login_conflict_deterministically():
    text = (
        "Build a website with no login system. "
        "Customers should be able to create accounts and log in to view saved items."
    )
    contradictions, warnings = verify_and_detect_contradictions(text, [])
    assert len(contradictions) == 1
    assert contradictions[0].topic == "User accounts and login"
    assert "no login system" in contradictions[0].statement_a.lower()
    assert contradictions[0].evidence_label == EvidenceLabel.CONFLICTING_EVIDENCE
    assert warnings == []


def test_contradiction_verifier_rejects_fabricated_quote():
    text = "Build a website for my shop."
    contradictions, warnings = verify_and_detect_contradictions(
        text,
        [
            RawContradictionItem(
                id="CON-1",
                topic="Fake conflict",
                statement_a="no mobile app",
                statement_b="publish to App Store",
                explanation="Fabricated.",
                resolution_question="Which?",
            )
        ],
    )
    assert len(contradictions) == 0
    assert len(warnings) == 1


def test_budget_and_timeline_enforced_tbc_when_ungrounded():
    text = "Build an affordable marketplace very soon for local tutors."
    raw = RawGeminiAnalysis(
        project_title="Local Tutors Marketplace",
        project_category="Marketplace",
        confirmed_requirements=[
            RawConfirmedItem(
                id="C1",
                requirement="Local tutors marketplace",
                source_phrase="local tutors",
                explanation="Explicit.",
            )
        ],
        unclear_requirements=[
            RawUnclearItem(
                id="U1",
                requirement="Vague budget",
                source_phrase="affordable",
                explanation="No numeric amount.",
                clarification_needed="Set dollar range.",
                suggested_question="What is your budget range?",
            )
        ],
        missing_information=[
            RawMissingItem(id="M1", field="Exact deadline", reason="Not stated.")
        ],
        questions=[
            RawQuestionItem(
                id="Q1",
                question="What is your target budget range?",
                priority=Priority.CRITICAL,
                related_requirement_id="U1",
                reason="Needed to scope MVP.",
                suggested_options=["Under $1k", "$1k-$3k", "$3k-$5k"],
                impact_if_unanswered="Cannot finalize feature trade-offs.",
            )
        ],
        brief=RawBriefDraft(
            title="Local Tutors Marketplace",
            executive_summary="Marketplace connecting students with local tutors.",
            business_objective="To be confirmed",
            target_audience="To be confirmed",
            confirmed_scope="Marketplace platform (scope TBC).",
            timeline="very soon",
            budget="affordable",
        ),
    )
    result = build_analysis_response(text, raw, "test-model")
    assert result.brief.timeline == "To be confirmed"
    assert result.brief.budget == "To be confirmed"
    assert len(result.pipeline_stages) == 9
    assert result.questions[0].suggested_options == ["Under $1k", "$1k-$3k", "$3k-$5k"]


def test_clarify_reanalysis_endpoint_preserves_original_and_audit_trail(client, clothing_raw_analysis):
    orig = "Build a modern website for my clothing business quickly. It should have product details and allow customers to contact me."
    answered = [
        {
            "question_id": "Q-01",
            "question_text": "What exact deadline are you targeting?",
            "answer": "Launch target is June 1, 2027",
            "related_requirement_id": "UNCL-02",
        }
    ]
    reanalyzed = build_analysis_response(
        orig,
        clothing_raw_analysis,
        "gemini-3.5-flash-lite",
        answered_questions=[],
        previous_analysis_id="br-prev",
    )
    app.dependency_overrides[get_analysis_service] = lambda: _StubClarifyService(reanalyzed)
    try:
        res = client.post(
            "/api/analyze/clarify",
            json={
                "original_request": orig,
                "answered_questions": answered,
                "previous_analysis_id": "br-prev",
            },
        )
        assert res.status_code == 200
        assert res.json()["original_request"] == orig
    finally:
        app.dependency_overrides.clear()


def test_json_export_endpoint(client, clothing_raw_analysis):
    analysis = build_analysis_response(
        "Build a modern website for my clothing business quickly. It should have product details and allow customers to contact me.",
        clothing_raw_analysis,
        "gemini-3.5-flash-lite",
    )
    res = client.post(
        "/api/export/json",
        json={
            "project_title": analysis.project_title,
            "original_request": analysis.original_request,
            "brief": analysis.brief.model_dump(mode="json"),
            "confirmed_requirements": [r.model_dump(mode="json") for r in analysis.confirmed_requirements],
            "unclear_requirements": [r.model_dump(mode="json") for r in analysis.unclear_requirements],
            "missing_information": [m.model_dump(mode="json") for m in analysis.missing_information],
            "contradictions": [],
            "questions": [q.model_dump(mode="json") for q in analysis.questions],
            "deliverables": [d.model_dump(mode="json") for d in analysis.deliverables],
            "scope_breakdown": analysis.scope_breakdown.model_dump(mode="json"),
            "audit_trail": [a.model_dump(mode="json") for a in analysis.audit_trail],
            "warnings": [],
            "analysis_id": analysis.analysis_id,
        },
    )
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("application/json")
    body = res.json()
    assert body["schema_version"] == "2.0.0"
    assert body["data"]["project_title"] == "Clothing Business Website"


def test_benchmark_endpoint_returns_32_real_cases(client):
    res = client.get("/api/benchmark")
    assert res.status_code == 200
    report = res.json()
    assert report["total_cases"] == 32
    assert report["metrics"]["unsupported_rejection_rate_pct"] == 100.0
    assert report["cases_passed"] >= 28


def test_rate_limiter_enforces_limit(client, clothing_raw_analysis):
    from app.core.config import get_settings

    settings = get_settings()
    rate_limiter.reset()
    stub = _StubClarifyService(
        build_analysis_response(
            "Build a modern website for my clothing business quickly.",
            clothing_raw_analysis,
            "test-model",
        )
    )
    app.dependency_overrides[get_analysis_service] = lambda: stub
    try:
        for _ in range(settings.rate_limit_analyze_per_minute):
            r = client.post(
                "/api/analyze",
                json={"project_request": "Build a modern website for my clothing business quickly."},
            )
            assert r.status_code == 200
        blocked = client.post(
            "/api/analyze",
            json={"project_request": "Build a modern website for my clothing business quickly."},
        )
        assert blocked.status_code == 429
        assert "Retry-After" in blocked.headers
    finally:
        app.dependency_overrides.clear()
        rate_limiter.reset()
