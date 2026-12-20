"""Professional multi-page PDF export using ReportLab."""

from datetime import datetime, timezone
from io import BytesIO
import re
from typing import List
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.schemas.brief import PdfExportRequest, TBC
from app.schemas.requirement import DeliverableStatus, Priority

# Brand palette adapted cleanly for print readability
NAVY = colors.HexColor("#0B1020")
SLATE = colors.HexColor("#17243A")
CYAN = colors.HexColor("#0E9BB0")
CONFIRMED_COLOR = colors.HexColor("#158057")
CONFIRMED_BG = colors.HexColor("#ECFDF5")
UNCLEAR_COLOR = colors.HexColor("#B4690E")
UNCLEAR_BG = colors.HexColor("#FFFBEB")
MISSING_COLOR = colors.HexColor("#BE123C")
MISSING_BG = colors.HexColor("#FFF1F2")
BORDER = colors.HexColor("#CBD5E1")
MUTED = colors.HexColor("#475569")
BODY_TEXT = colors.HexColor("#1E293B")
LIGHT_BG = colors.HexColor("#F1F5F9")


def sanitize_filename(title: str) -> str:
    """Create a safe downloadable PDF filename from the project title."""
    cleaned = re.sub(r"[^a-zA-Z0-9\s_-]", "", title or "project-brief").strip()
    cleaned = re.sub(r"[\s_-]+", "-", cleaned).strip("-").lower()
    if not cleaned:
        cleaned = "project-brief"
    cleaned = cleaned[:60].rstrip("-")
    return f"briefready-{cleaned}.pdf"


def _esc(text: str) -> str:
    """Escape untrusted text safely for ReportLab XML paragraphs."""
    safe = escape(text or "")
    return safe.replace("\n", "<br/>")


def _priority_label(priority: Priority) -> str:
    return priority.value.upper()


def _build_styles() -> dict:
    base = getSampleStyleSheet()
    return {
        "brand": ParagraphStyle(
            "Brand",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10,
            textColor=CYAN,
            leading=13,
            spaceAfter=2,
        ),
        "title": ParagraphStyle(
            "DocTitle",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=20,
            textColor=NAVY,
            leading=24,
            alignment=0,
            spaceAfter=4,
        ),
        "subtitle": ParagraphStyle(
            "Subtitle",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.5,
            textColor=MUTED,
            leading=13,
            spaceAfter=10,
        ),
        "h2": ParagraphStyle(
            "H2",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12.5,
            textColor=NAVY,
            leading=16,
            spaceBefore=14,
            spaceAfter=6,
            keepWithNext=True,
        ),
        "h3": ParagraphStyle(
            "H3",
            parent=base["Heading3"],
            fontName="Helvetica-Bold",
            fontSize=10,
            textColor=SLATE,
            leading=13,
            spaceBefore=8,
            spaceAfter=3,
            keepWithNext=True,
        ),
        "body": ParagraphStyle(
            "Body",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.2,
            textColor=BODY_TEXT,
            leading=13.5,
            spaceAfter=4,
        ),
        "small": ParagraphStyle(
            "Small",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.2,
            textColor=MUTED,
            leading=11.5,
            spaceAfter=2,
        ),
        "quote": ParagraphStyle(
            "Quote",
            parent=base["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=8.7,
            textColor=SLATE,
            leading=12.5,
        ),
        "bullet": ParagraphStyle(
            "BulletItem",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.1,
            textColor=BODY_TEXT,
            leading=13,
            leftIndent=12,
            firstLineIndent=-8,
            spaceAfter=3,
        ),
        "stat_num": ParagraphStyle(
            "StatNum",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=14,
            textColor=NAVY,
            alignment=1,
            leading=17,
        ),
        "stat_lbl": ParagraphStyle(
            "StatLbl",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.2,
            textColor=MUTED,
            alignment=1,
            leading=9,
        ),
        "table_hdr": ParagraphStyle(
            "TableHdr",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.2,
            textColor=colors.white,
            leading=11,
        ),
        "table_cell": ParagraphStyle(
            "TableCell",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.4,
            textColor=BODY_TEXT,
            leading=11.5,
        ),
    }


def _bullet_list(items: List[str], style: ParagraphStyle, empty_text: str = TBC) -> List[Paragraph]:
    if not items:
        return [Paragraph(f"&bull; {_esc(empty_text)}", style)]
    return [Paragraph(f"&bull; {_esc(item)}", style) for item in items if item.strip()]


def _draw_header_footer(canvas, doc) -> None:
    canvas.saveState()
    width, height = A4

    # Header line on pages > 1
    if doc.page > 1:
        canvas.setStrokeColor(BORDER)
        canvas.setLineWidth(0.5)
        canvas.line(18 * mm, height - 13 * mm, width - 18 * mm, height - 13 * mm)
        canvas.setFont("Helvetica-Bold", 7.5)
        canvas.setFillColor(CYAN)
        canvas.drawString(18 * mm, height - 11 * mm, "BRIEFREADY")
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(MUTED)
        title = getattr(doc, "brief_title", "Project Brief")
        canvas.drawRightString(width - 18 * mm, height - 11 * mm, title[:65])

    # Footer on every page
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(18 * mm, 14 * mm, width - 18 * mm, 14 * mm)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(
        18 * mm,
        9.5 * mm,
        "BriefReady — AI-assisted requirements analysis. Requires human review before build.",
    )
    canvas.drawRightString(width - 18 * mm, 9.5 * mm, f"Page {doc.page}")
    canvas.restoreState()


def generate_brief_pdf(payload: PdfExportRequest) -> bytes:
    """Render the edited project brief and analysis report into a multi-page PDF."""
    buffer = BytesIO()
    styles = _build_styles()
    doc_width = A4[0] - 36 * mm

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=19 * mm,
        bottomMargin=20 * mm,
        title=f"BriefReady — {payload.project_title}",
        author="BriefReady",
    )
    doc.brief_title = payload.project_title  # type: ignore[attr-defined]

    story: List[object] = []
    generated_ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    # Header Banner
    story.append(Paragraph("BRIEFREADY  &bull;  REQUIREMENTS BRIEF", styles["brand"]))
    story.append(Paragraph(_esc(payload.project_title), styles["title"]))
    meta_parts = [f"Generated: {generated_ts}"]
    if payload.analysis_id:
        meta_parts.append(f"Ref: {payload.analysis_id}")
    meta_parts.append("From vague requests to development-ready briefs")
    story.append(Paragraph("  |  ".join(_esc(p) for p in meta_parts), styles["subtitle"]))
    story.append(HRFlowable(width="100%", thickness=1.5, color=CYAN, spaceAfter=10))

    # Summary KPI strip
    confirmed_count = len(payload.confirmed_requirements)
    unclear_count = len(payload.unclear_requirements)
    missing_count = len(payload.missing_information)
    del_count = len(payload.deliverables)
    crit_q_count = sum(1 for q in payload.questions if q.priority == Priority.CRITICAL)

    kpi_table = Table(
        [
            [
                Paragraph(str(confirmed_count), ParagraphStyle("k1", parent=styles["stat_num"], textColor=CONFIRMED_COLOR)),
                Paragraph(str(unclear_count), ParagraphStyle("k2", parent=styles["stat_num"], textColor=UNCLEAR_COLOR)),
                Paragraph(str(missing_count), ParagraphStyle("k3", parent=styles["stat_num"], textColor=MISSING_COLOR)),
                Paragraph(str(del_count), styles["stat_num"]),
                Paragraph(str(crit_q_count), ParagraphStyle("k5", parent=styles["stat_num"], textColor=MISSING_COLOR)),
            ],
            [
                Paragraph("CONFIRMED", styles["stat_lbl"]),
                Paragraph("UNCLEAR", styles["stat_lbl"]),
                Paragraph("MISSING", styles["stat_lbl"]),
                Paragraph("DELIVERABLES", styles["stat_lbl"]),
                Paragraph("CRITICAL Qs", styles["stat_lbl"]),
            ],
        ],
        colWidths=[doc_width / 5.0] * 5,
    )
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
                ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER),
                ("TOPPADDING", (0, 0), (-1, 0), 7),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 6),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    story.append(kpi_table)
    story.append(Spacer(1, 8))

    # 1. Original Request (preserved verbatim)
    story.append(Paragraph("1. Original Client Request (Verbatim)", styles["h2"]))
    req_box = Table(
        [[Paragraph(_esc(payload.original_request), styles["quote"])]],
        colWidths=[doc_width],
    )
    req_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
                ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
                ("LINEBEFORE", (0, 0), (0, -1), 3, CYAN),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(req_box)

    # 2. Editable Project Brief
    brief = payload.brief
    story.append(Paragraph("2. Project Brief (Confirmed Scope &amp; Open Items)", styles["h2"]))
    story.append(Paragraph("Project Overview", styles["h3"]))
    story.append(Paragraph(_esc(brief.overview or TBC), styles["body"]))

    story.append(Paragraph("Business Objectives", styles["h3"]))
    story.extend(_bullet_list(brief.objectives, styles["bullet"]))

    story.append(Paragraph("Project Scope", styles["h3"]))
    story.append(Paragraph(_esc(brief.scope or TBC), styles["body"]))

    story.append(Paragraph("Confirmed Requirements", styles["h3"]))
    story.extend(_bullet_list(brief.confirmed_requirements, styles["bullet"]))

    story.append(Paragraph("Features", styles["h3"]))
    story.extend(_bullet_list(brief.features, styles["bullet"]))

    story.append(Paragraph("Confirmed Deliverables", styles["h3"]))
    story.extend(_bullet_list(brief.deliverables, styles["bullet"]))

    story.append(Paragraph("Constraints", styles["h3"]))
    story.extend(_bullet_list(brief.constraints, styles["bullet"]))

    story.append(Paragraph("Timeline", styles["h3"]))
    story.append(Paragraph(_esc(brief.timeline or TBC), styles["body"]))

    story.append(Paragraph("Responsibilities", styles["h3"]))
    story.extend(_bullet_list(brief.responsibilities, styles["bullet"]))

    story.append(Paragraph("Dependencies", styles["h3"]))
    story.extend(_bullet_list(brief.dependencies, styles["bullet"]))

    if brief.items_requiring_confirmation:
        story.append(Paragraph("Items Requiring Confirmation", styles["h3"]))
        story.extend(_bullet_list(brief.items_requiring_confirmation, styles["bullet"]))

    # 3. Confirmed Requirements with Evidence
    story.append(Paragraph("3. Confirmed Requirements &amp; Source Evidence", styles["h2"]))
    if payload.confirmed_requirements:
        rows = [[
            Paragraph("ID", styles["table_hdr"]),
            Paragraph("Requirement", styles["table_hdr"]),
            Paragraph("Exact Source Phrase", styles["table_hdr"]),
            Paragraph("Explanation", styles["table_hdr"]),
        ]]
        for r in payload.confirmed_requirements:
            rows.append([
                Paragraph(_esc(r.id), styles["table_cell"]),
                Paragraph(f"<b>{_esc(r.requirement)}</b>", styles["table_cell"]),
                Paragraph(f'<i>"{_esc(r.source_phrase)}"</i>', styles["table_cell"]),
                Paragraph(_esc(r.explanation), styles["table_cell"]),
            ])
        tbl = Table(
            rows,
            colWidths=[doc_width * 0.11, doc_width * 0.28, doc_width * 0.26, doc_width * 0.35],
            repeatRows=1,
        )
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), CONFIRMED_COLOR),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, CONFIRMED_BG]),
                    ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(tbl)
    else:
        story.append(Paragraph("No confirmed requirements recorded.", styles["small"]))

    # 4. Unclear Requirements
    story.append(Paragraph("4. Unclear / Ambiguous Requirements", styles["h2"]))
    if payload.unclear_requirements:
        rows = [[
            Paragraph("ID", styles["table_hdr"]),
            Paragraph("Ambiguity &amp; Quote", styles["table_hdr"]),
            Paragraph("Why Unclear", styles["table_hdr"]),
            Paragraph("Clarification Needed", styles["table_hdr"]),
        ]]
        for r in payload.unclear_requirements:
            quote_block = f'<b>{_esc(r.requirement)}</b><br/><i>"{_esc(r.source_phrase)}"</i>'
            clar_text = r.clarification_needed or r.suggested_question or TBC
            rows.append([
                Paragraph(_esc(r.id), styles["table_cell"]),
                Paragraph(quote_block, styles["table_cell"]),
                Paragraph(_esc(r.explanation), styles["table_cell"]),
                Paragraph(_esc(clar_text), styles["table_cell"]),
            ])
        tbl = Table(
            rows,
            colWidths=[doc_width * 0.11, doc_width * 0.29, doc_width * 0.30, doc_width * 0.30],
            repeatRows=1,
        )
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), UNCLEAR_COLOR),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, UNCLEAR_BG]),
                    ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(tbl)
    else:
        story.append(Paragraph("No ambiguous phrases flagged.", styles["small"]))

    # 5. Missing Information
    story.append(Paragraph("5. Missing Information &amp; Open Gaps", styles["h2"]))
    if payload.missing_information:
        rows = [[
            Paragraph("ID", styles["table_hdr"]),
            Paragraph("Missing Field", styles["table_hdr"]),
            Paragraph("Priority", styles["table_hdr"]),
            Paragraph("Why It Matters", styles["table_hdr"]),
        ]]
        for m in payload.missing_information:
            rows.append([
                Paragraph(_esc(m.id), styles["table_cell"]),
                Paragraph(f"<b>{_esc(m.field)}</b><br/><font color='#64748B'>{_esc(m.related_area)}</font>", styles["table_cell"]),
                Paragraph(_esc(_priority_label(m.priority)), styles["table_cell"]),
                Paragraph(_esc(m.reason), styles["table_cell"]),
            ])
        tbl = Table(
            rows,
            colWidths=[doc_width * 0.11, doc_width * 0.28, doc_width * 0.14, doc_width * 0.47],
            repeatRows=1,
        )
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), MISSING_COLOR),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, MISSING_BG]),
                    ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(tbl)
    else:
        story.append(Paragraph("No missing information flagged.", styles["small"]))

    # 6. Prioritized Client Questions
    story.append(Paragraph("6. Prioritized Client Clarification Questions", styles["h2"]))
    if payload.questions:
        rows = [[
            Paragraph("Priority", styles["table_hdr"]),
            Paragraph("Question", styles["table_hdr"]),
            Paragraph("Reason", styles["table_hdr"]),
        ]]
        for q in payload.questions:
            ref = f" ({q.related_requirement_id})" if q.related_requirement_id else ""
            rows.append([
                Paragraph(f"<b>{_esc(_priority_label(q.priority))}</b>{_esc(ref)}", styles["table_cell"]),
                Paragraph(_esc(q.question), styles["table_cell"]),
                Paragraph(_esc(q.reason), styles["table_cell"]),
            ])
        tbl = Table(
            rows,
            colWidths=[doc_width * 0.19, doc_width * 0.45, doc_width * 0.36],
            repeatRows=1,
        )
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), SLATE),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
                    ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(tbl)
    else:
        story.append(Paragraph("No open questions recorded.", styles["small"]))

    # 7. Deliverables Checklist
    story.append(Paragraph("7. Deliverables Checklist", styles["h2"]))
    if payload.deliverables:
        rows = [[
            Paragraph("Done", styles["table_hdr"]),
            Paragraph("Deliverable", styles["table_hdr"]),
            Paragraph("Status", styles["table_hdr"]),
            Paragraph("Description", styles["table_hdr"]),
        ]]
        for d in payload.deliverables:
            status_lbl = (
                "Confirmed"
                if d.status == DeliverableStatus.CONFIRMED
                else "Suggested (TBC)"
            )
            rows.append([
                Paragraph("[X]" if d.completed else "[  ]", styles["table_cell"]),
                Paragraph(f"<b>{_esc(d.name)}</b>", styles["table_cell"]),
                Paragraph(_esc(status_lbl), styles["table_cell"]),
                Paragraph(_esc(d.description), styles["table_cell"]),
            ])
        tbl = Table(
            rows,
            colWidths=[doc_width * 0.08, doc_width * 0.27, doc_width * 0.19, doc_width * 0.46],
            repeatRows=1,
        )
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
                    ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(tbl)
    else:
        story.append(Paragraph("No deliverables listed.", styles["small"]))

    # 8. Open Questions edited in brief (if extra added by user)
    if brief.open_questions:
        story.append(Paragraph("8. Brief Open Questions (User-Edited List)", styles["h2"]))
        story.extend(_bullet_list(brief.open_questions, styles["bullet"]))

    # Validation notes
    if payload.warnings:
        story.append(Paragraph("Validation Notes", styles["h2"]))
        story.extend(_bullet_list(payload.warnings, styles["bullet"]))

    doc.build(story, onFirstPage=_draw_header_footer, onLaterPages=_draw_header_footer)
    return buffer.getvalue()
