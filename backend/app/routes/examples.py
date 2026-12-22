"""Enhanced example project requests endpoint including Round 2 judge demo scenarios."""

from typing import List

from fastapi import APIRouter

from app.schemas.analysis import ExampleRequestItem

router = APIRouter(prefix="/api", tags=["Examples"])

EXAMPLE_REQUESTS: List[ExampleRequestItem] = [
    ExampleRequestItem(
        id="clothing-website",
        title="Clothing Business Website",
        category="Website",
        scenario_tag="Anchor Demo",
        short_description="Classic ambiguous request: vague design, vague speed, and missing scope decisions.",
        request_text=(
            "Build a modern website for my clothing business quickly. "
            "It should have product details and allow customers to contact me."
        ),
        is_demo=True,
    ),
    ExampleRequestItem(
        id="contradictory-login",
        title="Conflicting Login Instructions",
        category="Website",
        scenario_tag="Contradiction",
        short_description="Directly conflicting statements on user accounts and authentication.",
        request_text=(
            "Build a website for our community club with no login system. "
            "Customers should be able to create accounts and log in to view saved events and tickets."
        ),
        is_demo=True,
    ),
    ExampleRequestItem(
        id="negated-payments",
        title="Explicitly Excluded Payments",
        category="Website",
        scenario_tag="Negation",
        short_description="Tests preserving 'do not include' exclusions instead of flipping polarity.",
        request_text=(
            "Build an event registration website showing schedules and speaker bios. "
            "Do not include payment integration or ticketing fees. Skip user accounts."
        ),
        is_demo=True,
    ),
    ExampleRequestItem(
        id="conditional-phase-two",
        title="Conditional Phase-Two Scope",
        category="E-commerce",
        scenario_tag="Conditional",
        short_description="Separates committed initial scope from 'maybe later' / 'if budget permits' ideas.",
        request_text=(
            "Build an inventory tracker web app for our warehouse staff to track SKU counts. "
            "Payment integration may be considered later in phase two if budget permits. "
            "PDF export is optional and nice to have."
        ),
        is_demo=True,
    ),
    ExampleRequestItem(
        id="missing-budget-deadline",
        title="Affordable Marketplace (No Budget/Deadline)",
        category="Marketplace",
        scenario_tag="Missing Budget & Date",
        short_description="Uses 'affordable' and 'soon' without concrete dollar amounts or target dates.",
        request_text=(
            "Build a local tutors marketplace where students search by subject and book trial lessons. "
            "Keep the budget affordable and launch very soon."
        ),
        is_demo=True,
    ),
    ExampleRequestItem(
        id="ambiguous-hr-portal",
        title="Subjective Enterprise Portal",
        category="Dashboard",
        scenario_tag="Ambiguous Scope",
        short_description="Packed with subjective words like sleek, intuitive, secure, and fast.",
        request_text=(
            "Build a sleek, intuitive, user-friendly portal for our HR team that is secure, "
            "scalable, and loads super fast with simple document sharing."
        ),
        is_demo=True,
    ),
    ExampleRequestItem(
        id="scope-creep-landing",
        title="Expanding Webinar Landing Page",
        category="Marketing",
        scenario_tag="Scope Creep",
        short_description="Starts as a simple landing page then adds open-ended 'anything else needed'.",
        request_text=(
            "Build a landing page for our webinar with a registration form. "
            "Oh and include CRM sync, automated follow-up sequences, analytics, referral rewards, "
            "and anything else needed for high conversion."
        ),
        is_demo=True,
    ),
    ExampleRequestItem(
        id="mobile-fitness-app",
        title="Fitness Coaching Mobile App",
        category="Mobile App",
        scenario_tag="Multi-Platform",
        short_description="Coaching app request missing platforms, pricing, and workout content.",
        request_text=(
            "I want a sleek mobile app where my fitness clients can follow workout plans, "
            "track their progress, and message me. Needs to feel motivating and be easy to use. "
            "Also send reminders so people don't miss sessions."
        ),
        is_demo=True,
    ),
    ExampleRequestItem(
        id="invoice-automation",
        title="Invoice Processing Automation",
        category="Automation",
        scenario_tag="Workflow",
        short_description="Workflow automation missing input formats, approval logic, and accounting tool.",
        request_text=(
            "Automate our incoming vendor invoice workflow. Right now invoices arrive by email "
            "and someone manually types them into our accounting software. We want faster processing "
            "with fewer mistakes and an approval step before anything gets paid."
        ),
        is_demo=True,
    ),
    ExampleRequestItem(
        id="support-ai-assistant",
        title="Customer Support AI Assistant",
        category="AI / ML",
        scenario_tag="AI System",
        short_description="AI helper request missing knowledge base, escalation rules, and accuracy limits.",
        request_text=(
            "Create an AI chatbot for our SaaS help center that answers common billing and "
            "onboarding questions accurately using our docs, and hands complex issues over to "
            "a human support agent. It needs to be secure and reliable."
        ),
        is_demo=True,
    ),
]


@router.get("/examples", response_model=List[ExampleRequestItem])
async def list_examples() -> List[ExampleRequestItem]:
    """Return labelled demo scenarios across project types and edge cases."""
    return EXAMPLE_REQUESTS
