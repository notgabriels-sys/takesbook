"""Declared take-review worksheet calculations."""

from __future__ import annotations

from fractions import Fraction

from takesbook.calculate import calculate_plan, format_seconds
from takesbook.config import load_plan
from tests.helpers import write_plan


def test_calculates_exact_take_and_source_totals_with_explicit_review_warnings(tmp_path):
    worksheet = calculate_plan(load_plan(write_plan(tmp_path)))

    assert worksheet.status == "declared_take_capture_consent_delivery_unverified"
    assert worksheet.total_duration_seconds == Fraction(103, 4)
    assert [
        (
            summary.source,
            summary.take_count,
            format_seconds(summary.total_duration_seconds),
            summary.declared_select_count,
        )
        for summary in worksheet.source_summaries
    ] == [
        ("Synthetic modular pass", 2, "22.750", 1),
        ("Synthetic spoken texture", 1, "3.000", 0),
    ]
    assert worksheet.warnings == ("declared_select_with_unverified_consent:synth-02",)
