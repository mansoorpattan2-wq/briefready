"""Tests for deterministic evidence validation and rule-based response normalization."""

from app.schemas.analysis import (
    RawBriefDraft,
    RawConfirmedItem,
    RawDeliverableItem,
    RawGeminiAnalysis,
    RawMissingItem,
    RawQuestionItem,
    RawUnclearItem,
)
from app.schemas.requirement import DeliverableStatus, Priority
from app.services.analysis_service import build_analysis_response
from app.validators.evidence_validator import validate_source_phrase
from tests.conftest import CLOTHING_REQUEST


def test_evidence_validator_exact_match():
    match = validate_source_phrase(CLOTHING_REQUEST, "product details")
    assert match.is_valid is True
    assert match.matched_phrase == "product details"
    assert CLOTHING_REQUEST[match.start : match.end] == "product details"


def test_evidence_validator_case_and_whitespace_normalization():
    text = "Build a modern\n   website   for my clothing business."
    match = validate_source_phrase(text, "Modern website for my clothing business")
    assert match.is_valid is True
    assert match.matched_phrase == "modern\n   website   for my clothing business"


def test_evidence_validator_rejects_empty_and_fabricated_and_ellipses():
    assert validate_source_phrase(CLOTHING_REQUEST, "").is_valid is False
    assert validate_source_phrase(CLOTHING_REQUEST, "   ").is_valid is False
    assert validate_source_phrase(CLOTHING_REQUEST, "shopping cart checkout").is_valid is False
    assert (
        validate_source_phrase(CLOTHING_REQUEST, "modern ... contact me").is_valid
        is False
    )


def test_response_validator_rejects_fabricated_confirmed_and_deduplicates():
    raw = RawGeminiAnalysis(
        project_title="Test",
        project_category="Website",
        confirmed_requirements=[
            RawConfirmedItem(
                id="C1",
                requirement="Product details",
                source_phrase="product details",
                explanation="Explicit.",
                priority=Priority.IMPORTANT,
            ),
            RawConfirmedItem(
                id="C2",
                requirement="Product details!",  # duplicate
                source_phrase="product details",
                explanation="Dup.",
                priority=Priority.IMPORTANT,
            ),
            RawConfirmedItem(
                id="C3",
                requirement="Stripe checkout integration",  # fabricated!
                source_phrase="integrate Stripe checkout",
                explanation="Assumed.",
                priority=Priority.CRITICAL,
            ),
        ],
        unclear_requirements=[
            RawUnclearItem(
                id="U1",
                requirement="Modern design",
                source_phrase="modern",
                explanation="Subjective.",
                clarification_needed="Style guide.",
                suggested_question="What style?",
                priority=Priority.IMPORTANT,
            ),
            RawUnclearItem(
                id="U2",
                requirement="Scalable hosting",
                source_phrase="auto-scaling Kubernetes cluster",  # fabricated quote!
                explanation="Bad quote.",
                clarification_needed="Traffic.",
                suggested_question="How much traffic?",
                priority=Priority.OPTIONAL,
            ),
        ],
        missing_information=[
            RawMissingItem(id="M1", field="Exact deadline", reason="Needed.", priority=Priority.CRITICAL),
            RawMissingItem(id="M2", field="Exact deadline", reason="Dup.", priority=Priority.CRITICAL),
        ],
        questions=[
            RawQuestionItem(id="Q1", question="When is the deadline", priority=Priority.CRITICAL, related_requirement_id="M1", reason="Schedule."),
            RawQuestionItem(id="Q2", question="When is the deadline?", priority=Priority.IMPORTANT, related_requirement_id="BAD-ID", reason="Dup."),
            RawQuestionItem(id="Q3", question="Any brand colors?", priority=Priority.OPTIONAL, related_requirement_id=None, reason="Design."),
        ],
        deliverables=[
            RawDeliverableItem(
                id="D1",
                name="Clothing Website",
                description="Main site.",
                status=DeliverableStatus.CONFIRMED,
                source_phrase="website for my clothing business",
            ),
            RawDeliverableItem(
                id="D2",
                name="Payment Gateway",
                description="Assumed payment setup.",
                status=DeliverableStatus.CONFIRMED,
                source_phrase="credit card checkout",  # invalid quote -> downgrade to TBC!
            ),
        ],
        brief=RawBriefDraft(
            title="Clothing Website",
            executive_summary="Overview.",
            business_objective="To be confirmed",
            target_audience="To be confirmed",
            objectives=[],
            confirmed_scope="Scope.",
            features=["Product details"],
            constraints=[],
            timeline="quickly",
            budget="To be confirmed",
            responsibilities=[],
            dependencies=[],
        ),
    )

    result = build_analysis_response(CLOTHING_REQUEST, raw, "test-model")

    # Original request strictly preserved
    assert result.original_request == CLOTHING_REQUEST
    # Fabricated confirmed rejected, duplicate removed
    assert len(result.confirmed_requirements) == 1
    assert result.confirmed_requirements[0].requirement == "Product details"
    # Invalid unclear rejected
    assert len(result.unclear_requirements) == 1
    # Duplicate missing removed
    assert len(result.missing_information) == 1
    # Duplicate question removed & sorted critical -> optional
    assert len(result.questions) == 2
    assert result.questions[0].priority == Priority.CRITICAL
    assert result.questions[0].question.endswith("?")
    assert result.questions[1].priority == Priority.OPTIONAL
    # Unverified confirmed deliverable downgraded to to_be_confirmed
    assert result.deliverables[0].status == DeliverableStatus.CONFIRMED
    assert result.deliverables[1].status == DeliverableStatus.TO_BE_CONFIRMED
    assert result.deliverables[1].source_phrase is None
    # Vague timeline forced to "To be confirmed"
    assert result.brief.timeline == "To be confirmed"
    # Summary matches exact counts (2 rejected + 1 downgraded deliverable)
    assert result.summary.confirmed_count == 1
    assert result.summary.unclear_count == 1
    assert result.summary.missing_count == 1
    assert result.summary.deliverables_count == 2
    assert result.summary.confirmed_deliverables_count == 1
    assert result.summary.suggested_deliverables_count == 1
    assert result.summary.rejected_evidence_count == 2
    assert result.summary.downgraded_evidence_count == 1
    assert result.summary.warnings_count == len(result.warnings)
