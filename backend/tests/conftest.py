"""Shared pytest fixtures for BriefReady backend tests."""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.main import app  # noqa: E402
from app.schemas.analysis import (  # noqa: E402
    RawBriefDraft,
    RawConfirmedItem,
    RawDeliverableItem,
    RawGeminiAnalysis,
    RawMissingItem,
    RawQuestionItem,
    RawUnclearItem,
)
from app.schemas.requirement import DeliverableStatus, Priority  # noqa: E402


CLOTHING_REQUEST = (
    "Build a modern website for my clothing business quickly. "
    "It should have product details and allow customers to contact me."
)


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def clothing_raw_analysis() -> RawGeminiAnalysis:
    return RawGeminiAnalysis(
        project_title="Clothing Business Website",
        project_category="Website",
        confirmed_requirements=[
            RawConfirmedItem(
                id="CONF-01",
                requirement="Website for a clothing business",
                source_phrase="website for my clothing business",
                explanation="Explicitly states the business domain and deliverable type.",
                priority=Priority.CRITICAL,
                related_field="scope",
                confidence=0.98,
            ),
            RawConfirmedItem(
                id="CONF-02",
                requirement="Display product details",
                source_phrase="product details",
                explanation="Directly requested by the client.",
                priority=Priority.IMPORTANT,
                related_field="feature",
                confidence=0.95,
            ),
            RawConfirmedItem(
                id="CONF-03",
                requirement="Allow customers to contact the business",
                source_phrase="allow customers to contact me",
                explanation="Explicit customer contact requirement.",
                priority=Priority.IMPORTANT,
                related_field="feature",
                confidence=0.95,
            ),
        ],
        unclear_requirements=[
            RawUnclearItem(
                id="UNCL-01",
                requirement="Modern visual style",
                source_phrase="modern",
                explanation="Subjective adjective without design references.",
                clarification_needed="Brand style guide or example sites.",
                suggested_question="Can you share 2-3 example websites whose style you consider modern?",
                priority=Priority.IMPORTANT,
                related_field="design",
                confidence=0.9,
            ),
            RawUnclearItem(
                id="UNCL-02",
                requirement="Undefined delivery speed",
                source_phrase="quickly",
                explanation="Relative timeframe with no concrete date.",
                clarification_needed="Exact target launch date.",
                suggested_question="What exact launch date are you targeting?",
                priority=Priority.CRITICAL,
                related_field="timeline",
                confidence=0.95,
            ),
        ],
        missing_information=[
            RawMissingItem(
                id="MISS-01",
                field="Number of pages",
                reason="Needed to estimate layout and development scope.",
                priority=Priority.IMPORTANT,
                related_area="scope",
            ),
            RawMissingItem(
                id="MISS-02",
                field="Exact deadline",
                reason="Needed to plan schedule and milestones.",
                priority=Priority.CRITICAL,
                related_area="timeline",
            ),
            RawMissingItem(
                id="MISS-03",
                field="Product image source",
                reason="Clarifies whether client supplies photos or photography is needed.",
                priority=Priority.IMPORTANT,
                related_area="content",
            ),
            RawMissingItem(
                id="MISS-04",
                field="Specific contact method",
                reason="Form, email link, phone, or WhatsApp have different build effort.",
                priority=Priority.IMPORTANT,
                related_area="feature",
            ),
        ],
        questions=[
            RawQuestionItem(
                id="Q-01",
                question="What exact launch date or deadline are you targeting?",
                priority=Priority.CRITICAL,
                related_requirement_id="UNCL-02",
                reason="Defines schedule feasibility.",
            ),
            RawQuestionItem(
                id="Q-02",
                question="How should customers contact you (form, email, phone, or messaging)?",
                priority=Priority.IMPORTANT,
                related_requirement_id="MISS-04",
                reason="Determines integration effort.",
            ),
        ],
        deliverables=[
            RawDeliverableItem(
                id="DEL-01",
                name="Clothing Business Website",
                description="Website tailored for the clothing business.",
                status=DeliverableStatus.CONFIRMED,
                source_phrase="website for my clothing business",
            ),
            RawDeliverableItem(
                id="DEL-02",
                name="Contact Form Integration",
                description="Suggested form setup pending confirmation of contact method.",
                status=DeliverableStatus.SUGGESTED_TBC,
                source_phrase=None,
            ),
        ],
        brief=RawBriefDraft(
            title="Clothing Business Website",
            executive_summary="Website for a clothing business featuring product details and customer contact.",
            business_objective="To be confirmed",
            target_audience="To be confirmed",
            objectives=[],
            confirmed_scope="Clothing business website with product details and customer contact. Full page count to be confirmed.",
            features=["Product details", "Customer contact functionality"],
            constraints=[],
            timeline="quickly",  # intentionally vague so brief_service must normalize to TBC
            budget="To be confirmed",
            responsibilities=[],
            dependencies=[],
        ),
    )
