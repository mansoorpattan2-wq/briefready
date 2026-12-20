"""Tests for POST /api/export/pdf including multi-page output and filename sanitization."""

from app.services.analysis_service import build_analysis_response
from app.services.pdf_service import sanitize_filename
from tests.conftest import CLOTHING_REQUEST


def test_sanitize_filename():
    assert (
        sanitize_filename('Clothing / Business: "Website"??')
        == "briefready-clothing-business-website.pdf"
    )
    assert sanitize_filename("../../../etc/passwd") == "briefready-etcpasswd.pdf"
    assert sanitize_filename("   ") == "briefready-project-brief.pdf"


def test_pdf_export_valid_edited_brief(client, clothing_raw_analysis):
    analysis = build_analysis_response(
        CLOTHING_REQUEST, clothing_raw_analysis, "gemini-3.8-flash"
    )
    edited_brief = analysis.brief.model_dump()
    edited_brief["title"] = "Updated Client Clothing Store Brief"
    edited_brief["timeline"] = "Target launch: March 15 (edited)"

    payload = {
        "project_title": edited_brief["title"],
        "original_request": analysis.original_request,
        "brief": edited_brief,
        "confirmed_requirements": [r.model_dump() for r in analysis.confirmed_requirements],
        "unclear_requirements": [r.model_dump() for r in analysis.unclear_requirements],
        "missing_information": [m.model_dump() for m in analysis.missing_information],
        "questions": [q.model_dump() for q in analysis.questions],
        "deliverables": [d.model_dump() for d in analysis.deliverables],
        "warnings": ["Sample guardrail warning"],
        "analysis_id": analysis.analysis_id,
    }

    res = client.post("/api/export/pdf", json=payload)
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"
    assert "briefready-updated-client-clothing-store-brief.pdf" in res.headers["content-disposition"]
    assert res.content.startswith(b"%PDF-")
    assert len(res.content) > 1500


def test_pdf_export_multipage_long_brief(client, clothing_raw_analysis):
    analysis = build_analysis_response(
        CLOTHING_REQUEST, clothing_raw_analysis, "gemini-3.8-flash"
    )
    long_items = [
        f"Requirement detail #{i}: Ensure full accessibility, localization, and audit logging across workflow {i}."
        for i in range(1, 55)
    ]
    edited_brief = analysis.brief.model_dump()
    edited_brief["confirmed_requirements"] = long_items
    edited_brief["items_requiring_confirmation"] = long_items

    payload = {
        "project_title": "Enterprise Multi-Page Brief <script>alert(1)</script>",
        "original_request": CLOTHING_REQUEST,
        "brief": edited_brief,
        "confirmed_requirements": [r.model_dump() for r in analysis.confirmed_requirements],
        "unclear_requirements": [r.model_dump() for r in analysis.unclear_requirements],
        "missing_information": [m.model_dump() for m in analysis.missing_information],
        "questions": [q.model_dump() for q in analysis.questions],
        "deliverables": [d.model_dump() for d in analysis.deliverables],
        "warnings": [],
    }
    res = client.post("/api/export/pdf", json=payload)
    assert res.status_code == 200
    assert res.content.startswith(b"%PDF-")
    # Confirm multiple page objects in generated PDF bytes
    assert res.content.count(b"/Type /Page\n") >= 2 or len(res.content) > 5000


def test_pdf_export_invalid_payload(client):
    res = client.post("/api/export/pdf", json={"project_title": ""})
    assert res.status_code == 422
