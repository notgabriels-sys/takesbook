"""Calculate declared take-review totals without treating them as capture or comp approval."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from takesbook.config import Take, TakePlan

REVIEW_STATUS_ORDER = ("unreviewed", "keep", "maybe", "reject")
COMP_STATUS_ORDER = ("unassigned", "candidate", "declared_select")
CONSENT_STATUS_ORDER = ("unverified", "declared_confirmed", "not_applicable")


@dataclass(frozen=True)
class SourceSummary:
    """Exact declared duration and selected-row count for one declared source label."""

    source: str
    take_count: int
    total_duration_seconds: Fraction
    declared_select_count: int


@dataclass(frozen=True)
class TakeWorksheet:
    """Numeric take-review worksheet with all capture and delivery facts left unverified."""

    plan: TakePlan
    total_duration_seconds: Fraction
    source_summaries: tuple[SourceSummary, ...]
    review_status_counts: tuple[tuple[str, int], ...]
    comp_status_counts: tuple[tuple[str, int], ...]
    consent_status_counts: tuple[tuple[str, int], ...]
    warnings: tuple[str, ...]
    status: str


def calculate_plan(plan: TakePlan) -> TakeWorksheet:
    """Calculate declared worksheet totals and surface review-state inconsistencies."""

    grouped_takes: dict[str, list[Take]] = {}
    for take in plan.takes:
        grouped_takes.setdefault(take.source, []).append(take)
    source_summaries = tuple(
        SourceSummary(
            source=source,
            take_count=len(takes),
            total_duration_seconds=sum((take.duration_seconds for take in takes), Fraction()),
            declared_select_count=sum(take.comp_status == "declared_select" for take in takes),
        )
        for source, takes in grouped_takes.items()
    )
    return TakeWorksheet(
        plan=plan,
        total_duration_seconds=sum((take.duration_seconds for take in plan.takes), Fraction()),
        source_summaries=source_summaries,
        review_status_counts=_status_counts(plan.takes, "review_status", REVIEW_STATUS_ORDER),
        comp_status_counts=_status_counts(plan.takes, "comp_status", COMP_STATUS_ORDER),
        consent_status_counts=_status_counts(plan.takes, "consent_status", CONSENT_STATUS_ORDER),
        warnings=_warnings(plan.takes),
        status="declared_take_capture_consent_delivery_unverified",
    )


def format_seconds(value: Fraction) -> str:
    """Format a non-negative exact duration rounded to three decimal places."""

    scaled = value * 1000
    rounded_milliseconds = (2 * scaled.numerator + scaled.denominator) // (2 * scaled.denominator)
    whole, decimal = divmod(rounded_milliseconds, 1000)
    return f"{whole}.{decimal:03d}"


def _status_counts(
    takes: tuple[Take, ...],
    field: str,
    status_order: tuple[str, ...],
) -> tuple[tuple[str, int], ...]:
    """Count declared status strings in the explicit display order."""

    return tuple(
        (status, sum(getattr(take, field) == status for take in takes)) for status in status_order
    )


def _warnings(takes: tuple[Take, ...]) -> tuple[str, ...]:
    """Flag review combinations that need proof without declaring a take unusable."""

    warnings = []
    for take in takes:
        if take.comp_status != "declared_select":
            continue
        if take.consent_status == "unverified":
            warnings.append(f"declared_select_with_unverified_consent:{take.id}")
        if take.review_status in {"unreviewed", "reject"}:
            warnings.append(f"declared_select_with_{take.review_status}_review:{take.id}")
    return tuple(warnings)
