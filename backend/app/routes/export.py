"""PDF export endpoint."""

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from app.core.logging import get_logger
from app.schemas.brief import PdfExportRequest
from app.services.pdf_service import generate_brief_pdf, sanitize_filename

router = APIRouter(prefix="/api/export", tags=["Export"])
logger = get_logger(__name__)


@router.post("/pdf")
async def export_brief_pdf(payload: PdfExportRequest) -> Response:
    """Generate and stream a downloadable PDF from the user's edited project brief."""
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
