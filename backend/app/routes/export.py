"""PDF and structured JSON export endpoints."""

from datetime import datetime, timezone
import json

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response

from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.core.rate_limit import rate_limiter
from app.schemas.brief import PdfExportRequest
from app.services.pdf_service import generate_brief_pdf, sanitize_filename

router = APIRouter(prefix="/api/export", tags=["Export"])
logger = get_logger(__name__)


@router.post("/pdf")
async def export_brief_pdf(
    request: Request,
    payload: PdfExportRequest,
    settings: Settings = Depends(get_settings),
) -> Response:
    """Generate and stream a downloadable PDF from the user's edited project brief."""
    rate_limiter.check(request, "export", settings.rate_limit_export_per_minute)

    try:
        pdf_bytes = generate_brief_pdf(payload)
    except Exception as exc:
        logger.warning("PDF generation failed: %s", type(exc).__name__)
        raise HTTPException(
            status_code=500,
            detail="Failed to generate PDF document. Please check the brief content and retry.",
        ) from exc

    filename = sanitize_filename(payload.project_title)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post("/json")
async def export_brief_json(
    request: Request,
    payload: PdfExportRequest,
    settings: Settings = Depends(get_settings),
) -> Response:
    """Export the edited brief, traceability data, and approval status as structured JSON."""
    rate_limiter.check(request, "export", settings.rate_limit_export_per_minute)

    envelope = {
        "schema_version": "2.0.0",
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "generator": "BriefReady",
        "data": payload.model_dump(mode="json"),
    }
    json_bytes = json.dumps(envelope, indent=2, ensure_ascii=False).encode("utf-8")
    base_name = sanitize_filename(payload.project_title).removesuffix(".pdf") + ".json"

    return Response(
        content=json_bytes,
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="{base_name}"',
            "X-Content-Type-Options": "nosniff",
        },
    )
