"""Orchestrates the 9-stage BriefReady 2.0 requirement intelligence pipeline."""

from datetime import datetime, timezone
from typing import List, Optional
import uuid

from app.schemas.analysis import AnalysisResponse, AnalysisSummary, RawGeminiAnalysis
from app.schemas.brief import TBC
from app.schemas.request import AnsweredQuestionInput
from app.schemas.requirement import (
    ApprovalStatus,
    AuditTrailEntry,
    Classification,
    DeliverableStatus,
    EvidenceLabel,
    EvidenceSpan,
    PipelineStageRecord,
    Priority,
    RequirementPolarity,
)
from app.services.brief_service import build_grounded_brief_and_scope
from app.services.evidence_service import sort_evidence_spans
from app.services.gemini_service import GeminiService
from app.services.question_service import normalize_questions
from app.validators.contradiction_validator import verify_and_detect_contradictions
from app.validators.response_validator import validate_and_normalize_requirements


def build_analysis_response(
    original_request: str,
    raw: RawGeminiAnalysis,
    model_used: str,
    answered_questions: Optional[List[AnsweredQuestionInput]] = None,
    previous_analysis_id: Optional[str] = None,
) -> AnalysisResponse:
    """
    Execute Stages 3-9 deterministically on raw structured LLM output while
    keeping `original_request` strictly immutable.
    """
    now_iso = datetime.now(timezone.utc).isoformat()
    answers_list = answered_questions or []
    extra_corpus = "\n".join(
        f"{item.question_text}: {item.answer}" for item in answers_list
    )

    # Stage 4 + 5: Evidence matching + semantic consistency verification
    (
        confirmed,
        unclear,
        missing,
        deliverables,
        evidence_spans,
        rejected_records,
        req_warnings,
        rejected_count,
        downgraded_count,
    ) = validate_and_normalize_requirements(
        original_request, raw, extra_evidence_corpus=extra_corpus
    )

    # Stage 6: Contradiction verification & deterministic conflict detection
    contradictions, con_warnings = verify_and_detect_contradictions(
        original_request, raw.contradictions
    )

    # Add contradiction spans for Evidence Explorer highlighting
    for con in contradictions:
        if con.statement_a_start is not None and con.statement_a_end is not None:
            evidence_spans.append(
                EvidenceSpan(
                    requirement_id=con.id,
                    classification=Classification.UNCLEAR,
                    start=con.statement_a_start,
                    end=con.statement_a_end,
                    phrase=con.statement_a,
                    evidence_label=EvidenceLabel.CONFLICTING_EVIDENCE,
                )
            )
        if con.statement_b_start is not None and con.statement_b_end is not None:
            evidence_spans.append(
                EvidenceSpan(
                    requirement_id=con.id,
                    classification=Classification.UNCLEAR,
                    start=con.statement_b_start,
                    end=con.statement_b_end,
                    phrase=con.statement_b,
                    evidence_label=EvidenceLabel.CONFLICTING_EVIDENCE,
                )
            )

    # Stage 7: Prioritized clarification questions (including contradiction resolution Qs)
    questions, q_warnings = normalize_questions(
        raw.questions, confirmed, unclear, missing, contradictions=contradictions
    )

    all_warnings = [*req_warnings, *con_warnings, *q_warnings]
    sorted_spans = sort_evidence_spans(evidence_spans)

    project_title = (
        (raw.project_title or "").strip()
        or (raw.brief.title.strip() if raw.brief and raw.brief.title else "")
        or TBC
    )

    # Honest approval status (never falsely marked Approved by the system!)
    open_q_count = sum(1 for q in questions if q.status.value == "open")
    approval_status = (
        ApprovalStatus.AWAITING_CLARIFICATION
        if (unclear or missing or contradictions or open_q_count > 0)
        else ApprovalStatus.AWAITING_APPROVAL
    )

    # Stage 8: Grounded 18-section brief + scope breakdown
    brief, scope_breakdown = build_grounded_brief_and_scope(
        original_request=original_request,
        project_title=project_title,
        draft=raw.brief,
        confirmed=confirmed,
        unclear=unclear,
        missing=missing,
        contradictions=contradictions,
        deliverables=deliverables,
        questions=questions,
        approval_status=approval_status,
    )

    confirmed_del_count = sum(
        1 for d in deliverables if d.status == DeliverableStatus.CONFIRMED
    )
    optional_del_count = sum(
        1 for d in deliverables if d.status == DeliverableStatus.OPTIONAL_RECOMMENDATION
    )
    suggested_del_count = len(deliverables) - confirmed_del_count - optional_del_count
    critical_q_count = sum(1 for q in questions if q.priority == Priority.CRITICAL)
    negated_count = sum(
        1
        for r in [*confirmed, *unclear]
        if r.polarity == RequirementPolarity.NEGATED
    )
    conditional_count = sum(
        1
        for r in [*confirmed, *unclear]
        if r.polarity == RequirementPolarity.CONDITIONAL
    )

    summary = AnalysisSummary(
        total_extracted_count=len(confirmed) + len(unclear) + len(missing),
        confirmed_count=len(confirmed),
        unclear_count=len(unclear),
        missing_count=len(missing),
        contradictions_count=len(contradictions),
        negated_count=negated_count,
        conditional_count=conditional_count,
        deliverables_count=len(deliverables),
        confirmed_deliverables_count=confirmed_del_count,
        suggested_deliverables_count=suggested_del_count,
        optional_deliverables_count=optional_del_count,
        critical_questions_count=critical_q_count,
        total_questions_count=len(questions),
        questions_awaiting_answers=open_q_count,
        warnings_count=len(all_warnings),
        rejected_evidence_count=rejected_count,
        downgraded_evidence_count=downgraded_count,
    )

    # Stage 9: Transparent 9-stage pipeline execution trace
    pipeline_stages = [
        PipelineStageRecord(
            stage=1,
            name="Input Preservation",
            status="completed",
            detail=f"Preserved {len(original_request):,} raw characters verbatim.",
        ),
        PipelineStageRecord(
            stage=2,
            name="AI Requirement Extraction",
            status="completed",
            detail=f"Structured extraction completed via {model_used}.",
        ),
        PipelineStageRecord(
            stage=3,
            name="Requirement Categorization",
            status="completed",
            detail=f"Categorized {summary.total_extracted_count} items across structured requirement types.",
        ),
        PipelineStageRecord(
            stage=4,
            name="Verbatim Evidence Matching",
            status="warning" if rejected_count > 0 else "completed",
            detail=(
                f"Rejected {rejected_count} unverified quote(s); mapped {len(sorted_spans)} source span(s)."
                if rejected_count > 0
                else f"Mapped {len(sorted_spans)} verified source span(s); 0 fabricated quotes accepted."
            ),
        ),
        PipelineStageRecord(
            stage=5,
            name="Semantic Consistency Check",
            status="warning" if downgraded_count > 0 else "completed",
            detail=(
                f"Downgraded {downgraded_count} uncertain/conditional/negation-mismatch item(s) to Unclear."
                if downgraded_count > 0
                else f"Verified negation ({negated_count}) and conditional ({conditional_count}) polarity rules."
            ),
        ),
        PipelineStageRecord(
            stage=6,
            name="Contradiction Detection",
            status="warning" if contradictions else "completed",
            detail=(
                f"Flagged {len(contradictions)} conflicting client instruction pair(s)."
                if contradictions
                else "No conflicting instructions detected."
            ),
        ),
        PipelineStageRecord(
            stage=7,
            name="Final Three-State Classification",
            status="completed",
            detail=f"{len(confirmed)} confirmed · {len(unclear)} unclear · {len(missing)} missing.",
        ),
        PipelineStageRecord(
            stage=8,
            name="Schema & Scope Guardrails",
            status="completed",
            detail=(
                f"Timeline: {brief.timeline} · Budget: {brief.budget} · "
                f"{confirmed_del_count} explicit deliverable(s)."
            ),
        ),
        PipelineStageRecord(
            stage=9,
            name="Report & Brief Assembly",
            status="completed",
            detail=f"Prepared 18-section brief, {len(questions)} prioritized question(s), status: {approval_status.value}.",
        ),
    ]

    audit_trail: List[AuditTrailEntry] = [
        AuditTrailEntry(
            timestamp=now_iso,
            actor="system",
            action="reanalysis_completed" if answers_list else "initial_analysis",
            detail=(
                f"Controlled re-analysis from {previous_analysis_id or 'previous session'} "
                f"with {len(answers_list)} client answer(s)."
                if answers_list
                else f"Initial 9-stage analysis via {model_used}."
            ),
        )
    ]

    return AnalysisResponse(
        analysis_id=f"br-{uuid.uuid4().hex[:12]}",
        original_request=original_request,
        project_title=project_title,
        project_category=(raw.project_category or "").strip() or None,
        approval_status=approval_status,
        summary=summary,
        confirmed_requirements=confirmed,
        unclear_requirements=unclear,
        missing_information=missing,
        contradictions=contradictions,
        evidence_spans=sorted_spans,
        questions=questions,
        deliverables=deliverables,
        scope_breakdown=scope_breakdown,
        brief=brief,
        rejected_evidence=rejected_records,
        pipeline_stages=pipeline_stages,
        audit_trail=audit_trail,
        warnings=all_warnings,
        model_used=model_used,
        analyzed_at=now_iso,
    )


class AnalysisService:
    """High-level analysis service combining Gemini AI + deterministic 9-stage validation."""

    def __init__(self, gemini_service: GeminiService) -> None:
        self._gemini = gemini_service

    async def run_analysis(self, original_request: str) -> AnalysisResponse:
        raw, model_used = await self._gemini.analyze_request(original_request)
        return build_analysis_response(original_request, raw, model_used)

    async def run_clarification_reanalysis(
        self,
        original_request: str,
        answered_questions: List[AnsweredQuestionInput],
        previous_analysis_id: Optional[str] = None,
    ) -> AnalysisResponse:
        raw, model_used = await self._gemini.reanalyze_with_clarifications(
            original_request, answered_questions
        )
        return build_analysis_response(
            original_request,
            raw,
            model_used,
            answered_questions=answered_questions,
            previous_analysis_id=previous_analysis_id,
        )
