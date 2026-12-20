"""Example project requests endpoint for instant judge/user exploration."""

from typing import List

from fastapi import APIRouter

from app.schemas.analysis import ExampleRequestItem

router = APIRouter(prefix="/api", tags=["Examples"])

EXAMPLE_REQUESTS: List[ExampleRequestItem] = [
    ExampleRequestItem(
        id="clothing-website",
        title="Clothing Business Website",
        category="Website",
        short_description="The classic ambiguous client request with vague timeline and scope.",
        request_text=(
            "Build a modern website for my clothing business quickly. "
            "It should have product details and allow customers to contact me."
        ),
    ),
    ExampleRequestItem(
        id="mobile-fitness-app",
        title="Fitness Coaching Mobile App",
        category="Mobile App",
        short_description="Cross-platform coaching request missing platforms, pricing, and workout content.",
        request_text=(
            "I want a sleek mobile app where my fitness clients can follow workout plans, "
            "track their progress, and message me. Needs to feel motivating and be easy to use. "
            "Also send reminders so people don't miss sessions."
        ),
    ),
    ExampleRequestItem(
        id="ecommerce-bakery",
        title="Artisan Bakery Online Store",
        category="E-commerce",
        short_description="Local bakery ordering request missing delivery rules, payments, and inventory.",
        request_text=(
            "We need an online store for our bakery so customers can browse cakes and pastries "
            "and place orders for pickup or local delivery. Add a simple way for our staff to update "
            "what's available each morning and handle seasonal promotions."
        ),
    ),
    ExampleRequestItem(
        id="ops-dashboard",
        title="Sales Operations Dashboard",
        category="Dashboard",
        short_description="Internal analytics tool missing data sources, roles, and KPI definitions.",
        request_text=(
            "Build an internal dashboard for our leadership team to monitor monthly sales, "
            "regional performance, and rep targets in real time. Managers should be able to "
            "export clean reports for board meetings."
        ),
    ),
    ExampleRequestItem(
        id="invoice-automation",
        title="Invoice Processing Automation",
        category="Automation",
        short_description="Workflow automation missing input formats, approval logic, and accounting tool.",
        request_text=(
            "Automate our incoming vendor invoice workflow. Right now invoices arrive by email "
            "and someone manually types them into our accounting software. We want faster processing "
            "with fewer mistakes and an approval step before anything gets paid."
        ),
    ),
    ExampleRequestItem(
        id="support-ai-assistant",
        title="Customer Support AI Assistant",
        category="AI / ML",
        short_description="AI helper request missing knowledge base, escalation rules, and accuracy limits.",
        request_text=(
            "Create an AI chatbot for our SaaS help center that answers common billing and "
            "onboarding questions accurately using our docs, and hands complex issues over to "
            "a human support agent. It needs to be secure and reliable."
        ),
    ),
    ExampleRequestItem(
        id="logistics-api",
        title="Fleet Tracking REST API",
        category="API / Backend",
        short_description="Backend API request missing auth, SLAs, data retention, and GPS vendor.",
        request_text=(
            "We need a scalable backend API that receives live GPS updates from 200 delivery "
            "vehicles, stores route history, and notifies our dispatch portal when a truck "
            "enters or leaves a warehouse zone."
        ),
    ),
]


@router.get("/examples", response_model=List[ExampleRequestItem])
async def list_examples() -> List[ExampleRequestItem]:
    """Return realistic sample requests across multiple project categories."""
    return EXAMPLE_REQUESTS
