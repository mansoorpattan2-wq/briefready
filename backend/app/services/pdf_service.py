"""Upgraded client-facing multi-page PDF export using ReportLab."""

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

NAVY = colors.HexColor("#0F172A")
SLATE = colors.HexColor("#1E293B")
ACCENT = colors.HexColor("#0E7490")
CONFIRMED_COLOR = colors.HexColor("#047857")
CONFIRMED_BG = colors.HexColor("#ECFDF5")
UNCLEAR_COLOR = colors.HexColor("#B45309")
UNCLEAR_BG = colors.HexColor("#FFFBEB")
MISSING_COLOR = colors.HexColor("#BE123C")
MISSING_BG = colors.HexColor("#FFF1F2")
BORDER = colors.HexColor("#CBD5E1")
MUTED = colors.HexColor("#475569")
BODY_TEXT = colors.HexColor("#1E293B")
LIGHT_BG = colors.HexColor("#F8FAFC")


def sanitize_filename(title: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9\s_-]", "", title or "project-brief").strip()
    cleaned = re.sub(r"[\s_-]+", "-", cleaned).strip("-").lower()
    if not cleaned:
        cleaned = "project-brief"
    cleaned = cleaned[:60].rstrip("-")
    return f"briefready-{cleaned}.pdf"


def _esc(text: str) -> str:
    return escape(text or "").replace("\n", "<br/>")


def _approval_label(raw_status: str) -> str:
    return raw_status.replace("_", " ").upper()


def _build_styles() -> dict:
    base = getSampleStyleSheet()
    return {
        "brand": ParagraphStyle("Brand", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=9.5, textColor=ACCENT, leading=12, spaceAfter=2),
        "title": ParagraphStyle("DocTitle", parent=base["Title"], fontName="Helvetica-Bold", fontSize=19, textColor=NAVY, leading=23, alignment=0, spaceAfter=4),
        "subtitle": ParagraphStyle("Subtitle", parent=base["Normal"], fontName="Helvetica", fontSize=8.8, textColor=MUTED, leading=12.5, spaceAfter=8),
        "h2": ParagraphStyle("H2", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=12, textColor=NAVY, leading=15, spaceBefore=13, spaceAfter=5, keepWithNext=True),
        "h3": ParagraphStyle("H3", parent=base["Heading3"], fontName="Helvetica-Bold", fontSize=9.6, textColor=SLATE, leading=13, spaceBefore=7, spaceAfter=2.5, keepWithNext=True),
        "body": ParagraphStyle("Body", parent=base["Normal"], fontName="Helvetica", fontSize=8.9, textColor=BODY_TEXT, leading=13, spaceAfter=3.5),
        "small": ParagraphStyle("Small", parent=base["Normal"], fontName="Helvetica", fontSize=8, textColor=MUTED, leading=11, spaceAfter=2),
        "quote": ParagraphStyle("Quote", parent=base["Normal"], fontName="Helvetica-Oblique", fontSize=8.5, textColor=SLATE, leading=12.2),
        "bullet": ParagraphStyle("BulletItem", parent=base["Normal"], fontName="Helvetica", fontSize=8.8, textColor=BODY_TEXT, leading=12.5, leftIndent=12, firstLineIndent=-8, spaceAfter=2.5),
        "stat_num": ParagraphStyle("StatNum", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=13, textColor=NAVY, alignment=1, leading=16),
        "stat_lbl": ParagraphStyle("StatLbl", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=6.8, textColor=MUTED, alignment=1, leading=9),
        "table_hdr": ParagraphStyle("TableHdr", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=8, textColor=colors.white, leading=10.5),
        "table_cell": ParagraphStyle("TableCell", parent=base["Normal"], fontName="Helvetica", fontSize=8.1, textColor=BODY_TEXT, leading=11.2, wordWrap="CJK"),
    }


def _bullet_list(items: List[str], style: ParagraphStyle, empty_text: str = TBC) -> List[Paragraph]:
    cleaned = [i.strip() for i in items if i and i.strip()]
    if not cleaned:
        return [Paragraph(f"&bull; {_esc(empty_text)}", style)]
    return [Paragraph(f"&bull; {_esc(item)}", style) for item in cleaned]


def _draw_header_footer(canvas, doc) -> None:
    canvas.saveState()
    width, height = A4

    if doc.page > 1:
        canvas.setStrokeColor(BORDER)
        canvas.setLineWidth(0.5)
        canvas.line(18 * mm, height - 13 * mm, width - 18 * mm, height - 13 * mm)
        canvas.setFont("Helvetica-Bold", 7.2)
        canvas.setFillColor(ACCENT)
        canvas.drawString(18 * mm, height - 10.8 * mm, "BRIEFREADY 2.0")
        canvas.setFont("Helvetica", 7.2)
        canvas.setFillColor(MUTED)
        canvas.drawRightString(width - 18 * mm, height - 10.8 * mm, getattr(doc, "brief_title", "Project Brief")[:70])

    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(18 * mm, 14 * mm, width - 18 * mm, 14 * mm)
    canvas.setFont("Helvetica", 7.2)
    canvas.setFillColor(MUTED)
    canvas.drawString(18 * mm, 9.5 * mm, "BriefReady — Evidence-driven requirement intelligence. Human review required before development.")
    canvas.drawRightString(width - 18 * mm, 9.5 * mm, f"Page {doc.page}")
    canvas.restoreState()


def generate_brief_pdf(payload: PdfExportRequest) -> bytes:
    """Render the complete BriefReady 2.0 client-facing specification PDF."""
    buffer = BytesIO()
    styles = _build_styles()
    doc_width = A4[0] - 36 * mm
    brief = payload.brief

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=19 * mm,
        title=f"BriefReady — {payload.project_title}",
        author="BriefReady",
    )
    doc.brief_title = payload.project_title  # type: ignore[attr-defined]

    story: List[object] = []
    generated_ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    approval_label = _approval_label(brief.approval_status.value)

    story.append(Paragraph("BRIEFREADY  &bull;  EVIDENCE-BACKED PROJECT SPECIFICATION", styles["brand"]))
    story.append(Paragraph(_esc(payload.project_title), styles["title"]))

    meta = [f"Generated: {generated_ts}", f"Approval Status: {approval_label}"]
    if payload.analysis_id:
        meta.append(f"Ref: {payload.analysis_id}")
    if brief.approved_by and brief.approved_at:
        meta.append(f"Reviewed by: {brief.approved_by}")
    story.append(Paragraph("  |  ".join(_esc(m) for m in meta), styles["subtitle"]))
    story.append(HRFlowable(width="100%", thickness=1.4, color=ACCENT, spaceAfter=9))

    # KPI Summary Strip
    crit_q_count = sum(1 for q in payload.questions if q.priority == Priority.CRITICAL)
    kpi = Table(
        [
            [
                Paragraph(str(len(payload.confirmed_requirements)), ParagraphStyle("k1", parent=styles["stat_num"], textColor=CONFIRMED_COLOR)),
                Paragraph(str(len(payload.unclear_requirements)), ParagraphStyle("k2", parent=styles["stat_num"], textColor=UNCLEAR_COLOR)),
                Paragraph(str(len(payload.missing_information)), ParagraphStyle("k3", parent=styles["stat_num"], textColor=MISSING_COLOR)),
                Paragraph(str(len(payload.contradictions)), ParagraphStyle("k4", parent=styles["stat_num"], textColor=MISSING_COLOR)),
                Paragraph(str(len(payload.deliverables)), styles["stat_num"]),
                Paragraph(str(crit_q_count), ParagraphStyle("k6", parent=styles["stat_num"], textColor=MISSING_COLOR)),
            ],
            [
                Paragraph("CONFIRMED", styles["stat_lbl"]),
                Paragraph("UNCLEAR", styles["stat_lbl"]),
                Paragraph("MISSING", styles["stat_lbl"]),
                Paragraph("CONFLICTS", styles["stat_lbl"]),
                Paragraph("DELIVERABLES", styles["stat_lbl"]),
                Paragraph("CRITICAL Qs", styles["stat_lbl"]),
            ],
        ],
        colWidths=[doc_width / 6.0] * 6,
    )
    kpi.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
            ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
            ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER),
            ("TOPPADDING", (0, 0), (-1, 0), 6),
            ("BOTTOMPADDING", (0, 1), (-1, 1), 5),
        ])
    )
    story.append(kpi)
    story.append(Spacer(1, 6))

    # 1. Original Request
    story.append(Paragraph("1. Original Client Request (Immutable Verbatim Source)", styles["h2"]))
    req_box = Table([[Paragraph(_esc(payload.original_request), styles["quote"])]], colWidths=[doc_width])
    req_box.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
            ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
            ("LINEBEFORE", (0, 0), (0, -1), 3, ACCENT),
            ("LEFTPADDING", (0, 0), (-1, -1), 9),
            ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ])
    )
    story.append(req_box)

    # 2. Executive Project Brief
    story.append(Paragraph("2. Executive Project Brief", styles["h2"]))
    exec_sum = brief.executive_summary or brief.overview or TBC
    story.append(Paragraph("Executive Summary", styles["h3"]))
    story.append(Paragraph(_esc(exec_sum), styles["body"]))

    kv_rows = [
        [Paragraph("<b>Business Objective</b>", styles["table_cell"]), Paragraph(_esc(brief.business_objective or TBC), styles["table_cell"])],
        [Paragraph("<b>Target Audience</b>", styles["table_cell"]), Paragraph(_esc(brief.target_audience or TBC), styles["table_cell"])],
        [Paragraph("<b>Confirmed Scope</b>", styles["table_cell"]), Paragraph(_esc(brief.confirmed_scope or brief.scope or TBC), styles["table_cell"])],
        [Paragraph("<b>Timeline</b>", styles["table_cell"]), Paragraph(_esc(brief.timeline or TBC), styles["table_cell"])],
        [Paragraph("<b>Budget</b>", styles["table_cell"]), Paragraph(_esc(brief.budget or TBC), styles["table_cell"])],
        [Paragraph("<b>Approval Status</b>", styles["table_cell"]), Paragraph(_esc(approval_label), styles["table_cell"])],
    ]
    kv_tbl = Table(kv_rows, colWidths=[doc_width * 0.25, doc_width * 0.75])
    kv_tbl.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), LIGHT_BG),
            ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("PADDING", (0, 0), (-1, -1), 5),
        ])
    )
    story.append(Spacer(1, 3))
    story.append(kv_tbl)

    story.append(Paragraph("Functional Requirements (Confirmed)", styles["h3"]))
    story.extend(_bullet_list(brief.functional_requirements or brief.confirmed_requirements, styles["bullet"]))

    if brief.non_functional_requirements:
        story.append(Paragraph("Non-Functional Requirements (Confirmed)", styles["h3"]))
        story.extend(_bullet_list(brief.non_functional_requirements, styles["bullet"]))

    story.append(Paragraph("Assumptions &amp; Exclusions", styles["h3"]))
    story.extend(_bullet_list(brief.assumptions_and_exclusions, styles["bullet"]))

    story.append(Paragraph("Constraints", styles["h3"]))
    story.extend(_bullet_list(brief.constraints, styles["bullet"]))

    story.append(Paragraph("Responsibilities &amp; Dependencies", styles["h3"]))
    story.extend(_bullet_list([*brief.responsibilities, *brief.dependencies], styles["bullet"]))

    if brief.risks:
        story.append(Paragraph("Risks", styles["h3"]))
        story.extend(_bullet_list(brief.risks, styles["bullet"]))

    if brief.acceptance_criteria:
        story.append(Paragraph("Acceptance Criteria", styles["h3"]))
        story.extend(_bullet_list(brief.acceptance_criteria, styles["bullet"]))

    # 3. Contradictions (if any)
    if payload.contradictions:
        story.append(Paragraph("3. Conflicting Client Instructions Detected", styles["h2"]))
        rows = [[
            Paragraph("ID", styles["table_hdr"]),
            Paragraph("Topic", styles["table_hdr"]),
            Paragraph("Conflicting Verbatim Quotes", styles["table_hdr"]),
            Paragraph("Resolution Question", styles["table_hdr"]),
        ]]
        for c in payload.contradictions:
            quotes = f'<b>A:</b> <i>"{_esc(c.statement_a)}"</i><br/><b>B:</b> <i>"{_esc(c.statement_b)}"</i>'
            rows.append([
                Paragraph(_esc(c.id), styles["table_cell"]),
                Paragraph(f"<b>{_esc(c.topic)}</b>", styles["table_cell"]),
                Paragraph(quotes, styles["table_cell"]),
                Paragraph(_esc(c.resolution_question), styles["table_cell"]),
            ])
        tbl = Table(rows, colWidths=[doc_width * 0.1, doc_width * 0.18, doc_width * 0.42, doc_width * 0.3], repeatRows=1)
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), MISSING_COLOR),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, MISSING_BG]),
            ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("PADDING", (0, 0), (-1, -1), 4.5),
        ]))
        story.append(tbl)

    # 4. Confirmed Requirements
    story.append(Paragraph("4. Confirmed Requirements &amp; Verified Evidence", styles["h2"]))
    if payload.confirmed_requirements:
        rows = [[
            Paragraph("ID", styles["table_hdr"]),
            Paragraph("Requirement &amp; Polarity", styles["table_hdr"]),
            Paragraph("Verbatim Source Quote", styles["table_hdr"]),
            Paragraph("Validation", styles["table_hdr"]),
        ]]
        for r in payload.confirmed_requirements:
            pol = f" [{r.polarity.value.upper()}]" if r.polarity.value != "affirmative" else ""
            rows.append([
                Paragraph(_esc(r.id), styles["table_cell"]),
                Paragraph(f"<b>{_esc(r.requirement)}</b>{_esc(pol)}<br/><font color='#64748B'>{_esc(r.category.value)}</font>", styles["table_cell"]),
                Paragraph(f'<i>"{_esc(r.source_phrase)}"</i>', styles["table_cell"]),
                Paragraph(_esc(r.explanation), styles["table_cell"]),
            ])
        tbl = Table(rows, colWidths=[doc_width * 0.11, doc_width * 0.28, doc_width * 0.28, doc_width * 0.33], repeatRows=1)
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), CONFIRMED_COLOR),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, CONFIRMED_BG]),
            ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("PADDING", (0, 0), (-1, -1), 4.5),
        ]))
        story.append(tbl)
    else:
        story.append(Paragraph("No confirmed requirements recorded.", styles["small"]))

    # 5. Unclear Requirements
    story.append(Paragraph("5. Unclear &amp; Conditional Requirements", styles["h2"]))
    if payload.unclear_requirements:
        rows = [[
            Paragraph("ID", styles["table_hdr"]),
            Paragraph("Item &amp; Quote", styles["table_hdr"]),
            Paragraph("Why Unclear", styles["table_hdr"]),
            Paragraph("Clarification Needed", styles["table_hdr"]),
        ]]
        for r in payload.unclear_requirements:
            pol = f" [{r.polarity.value.upper()}]" if r.polarity.value != "affirmative" else ""
            rows.append([
                Paragraph(_esc(r.id), styles["table_cell"]),
                Paragraph(f'<b>{_esc(r.requirement)}</b>{_esc(pol)}<br/><i>"{_esc(r.source_phrase)}"</i>', styles["table_cell"]),
                Paragraph(_esc(r.explanation), styles["table_cell"]),
                Paragraph(_esc(r.clarification_needed or r.suggested_question or TBC), styles["table_cell"]),
            ])
        tbl = Table(rows, colWidths=[doc_width * 0.11, doc_width * 0.3, doc_width * 0.29, doc_width * 0.3], repeatRows=1)
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), UNCLEAR_COLOR),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, UNCLEAR_BG]),
            ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("PADDING", (0, 0), (-1, -1), 4.5),
        ]))
        story.append(tbl)
    else:
        story.append(Paragraph("No unclear items flagged.", styles["small"]))

    # 6. Missing Information
    story.append(Paragraph("6. Missing Information (No Source Quote)", styles["h2"]))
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
                Paragraph(f"<b>{_esc(m.field)}</b>", styles["table_cell"]),
                Paragraph(_esc(m.priority.value.upper()), styles["table_cell"]),
                Paragraph(_esc(m.reason), styles["table_cell"]),
            ])
        tbl = Table(rows, colWidths=[doc_width * 0.11, doc_width * 0.28, doc_width * 0.14, doc_width * 0.47], repeatRows=1)
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), MISSING_COLOR),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, MISSING_BG]),
            ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("PADDING", (0, 0), (-1, -1), 4.5),
        ]))
        story.append(tbl)
    else:
        story.append(Paragraph("No missing information flagged.", styles["small"]))

    # 7. Client Questions
    story.append(Paragraph("7. Client Clarification Questions", styles["h2"]))
    if payload.questions:
        rows = [[
            Paragraph("Priority / Status", styles["table_hdr"]),
            Paragraph("Question &amp; Impact", styles["table_hdr"]),
            Paragraph("Client Answer", styles["table_hdr"]),
        ]]
        for q in payload.questions:
            ref = f" ({q.related_requirement_id})" if q.related_requirement_id else ""
            ans = q.client_answer if q.client_answer else "Awaiting client answer"
            rows.append([
                Paragraph(f"<b>{_esc(q.priority.value.upper())}</b>{_esc(ref)}<br/><font color='#64748B'>{_esc(q.status.value.upper())}</font>", styles["table_cell"]),
                Paragraph(f"{_esc(q.question)}<br/><font color='#64748B'>Impact: {_esc(q.impact_if_unanswered)}</font>", styles["table_cell"]),
                Paragraph(_esc(ans), styles["table_cell"]),
            ])
        tbl = Table(rows, colWidths=[doc_width * 0.2, doc_width * 0.5, doc_width * 0.3], repeatRows=1)
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), SLATE),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
            ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("PADDING", (0, 0), (-1, -1), 4.5),
        ]))
        story.append(tbl)
    else:
        story.append(Paragraph("No clarification questions recorded.", styles["small"]))

    # 8. Deliverables & Scope Protection
    story.append(Paragraph("8. Deliverables &amp; Scope Protection", styles["h2"]))
    if payload.deliverables:
        rows = [[
            Paragraph("Done", styles["table_hdr"]),
            Paragraph("Deliverable", styles["table_hdr"]),
            Paragraph("Status", styles["table_hdr"]),
            Paragraph("Description / Acceptance Criteria", styles["table_hdr"]),
        ]]
        for d in payload.deliverables:
            lbl = (
                "Confirmed"
                if d.status == DeliverableStatus.CONFIRMED
                else ("Optional rec." if d.status == DeliverableStatus.OPTIONAL_RECOMMENDATION else "To be confirmed")
            )
            desc = d.description
            if d.acceptance_criteria:
                desc += f" | Criteria: {d.acceptance_criteria}"
            rows.append([
                Paragraph("[X]" if d.completed else "[  ]", styles["table_cell"]),
                Paragraph(f"<b>{_esc(d.name)}</b>", styles["table_cell"]),
                Paragraph(_esc(lbl), styles["table_cell"]),
                Paragraph(_esc(desc), styles["table_cell"]),
            ])
        tbl = Table(rows, colWidths=[doc_width * 0.08, doc_width * 0.26, doc_width * 0.18, doc_width * 0.48], repeatRows=1)
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
            ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("PADDING", (0, 0), (-1, -1), 4.5),
        ]))
        story.append(tbl)

    if payload.scope_breakdown:
        sb = payload.scope_breakdown
        if sb.potential_scope_expansion:
            story.append(Paragraph("Potential Scope Expansion Risks", styles["h3"]))
            story.extend(_bullet_list(sb.potential_scope_expansion, styles["bullet"]))
        if sb.out_of_scope:
            story.append(Paragraph("Explicitly Out of Scope / Deferred", styles["h3"]))
            story.extend(_bullet_list(sb.out_of_scope, styles["bullet"]))

    # 9. Reviewer Note & Audit Trail
    if brief.reviewer_note:
        story.append(Paragraph("9. Client Review Note", styles["h2"]))
        story.append(Paragraph(_esc(brief.reviewer_note), styles["body"]))

    if payload.audit_trail:
        story.append(Paragraph("Audit Trail", styles["h2"]))
        story.extend(
            _bullet_list(
                [f"[{e.timestamp[:19].replace('T', ' ')}] ({e.actor}) {e.action}: {e.detail}" for e in payload.audit_trail],
                styles["small"],
            )
        )

    if payload.warnings:
        story.append(Paragraph("Validation Guardrail Warnings", styles["h2"]))
        story.extend(_bullet_list(payload.warnings, styles["small"]))

    doc.build(story, onFirstPage=_draw_header_footer, onLaterPages=_draw_header_footer)
    return buffer.getvalue()
