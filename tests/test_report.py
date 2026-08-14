"""Generated review-packet behavior for declared take plans."""

from __future__ import annotations

import csv
from hashlib import sha256

import pytest

from takesbook.calculate import calculate_plan
from takesbook.config import load_plan
from takesbook.report import STATE_LABEL, write_bundle
from tests.helpers import write_plan


def _sha256(path):
    return sha256(path.read_bytes()).hexdigest()


def test_writes_declared_take_review_packet_without_changing_the_source_plan(tmp_path):
    plan_path = write_plan(tmp_path)
    source_before = plan_path.read_bytes()
    worksheet = calculate_plan(load_plan(plan_path))

    bundle = write_bundle(worksheet, tmp_path / "packet")

    assert plan_path.read_bytes() == source_before
    assert {path.name for path in bundle.files()} == {
        "TAKE_LOG.csv",
        "TAKES_MANIFEST.md",
        "TAKE_REVIEW.md",
    }
    manifest = bundle.manifest.read_text(encoding="utf-8")
    assert STATE_LABEL in manifest
    assert str(plan_path.resolve()) not in manifest
    assert "does not establish that a take was captured" in manifest
    assert f"`TAKE_LOG.csv` — SHA-256 `{_sha256(bundle.take_log_csv)}`" in manifest
    assert f"`TAKE_REVIEW.md` — SHA-256 `{_sha256(bundle.review_markdown)}`" in manifest

    with bundle.take_log_csv.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert [
        (
            row["id"],
            row["source"],
            row["take_number"],
            row["duration_seconds"],
            row["review_status"],
            row["comp_status"],
            row["consent_status"],
            row["warnings"],
        )
        for row in rows
    ] == [
        (
            "synth-01",
            "Synthetic modular pass",
            "1",
            "12.500",
            "keep",
            "candidate",
            "unverified",
            "",
        ),
        (
            "synth-02",
            "Synthetic modular pass",
            "2",
            "10.250",
            "maybe",
            "declared_select",
            "unverified",
            "declared_select_with_unverified_consent:synth-02",
        ),
        (
            "voice-01",
            "Synthetic spoken texture",
            "1",
            "3.000",
            "reject",
            "unassigned",
            "not_applicable",
            "",
        ),
    ]
    review = bundle.review_markdown.read_text(encoding="utf-8")
    assert "25.750" in review
    assert "declared_select_with_unverified_consent:synth-02" in review
    assert str(plan_path.resolve()) not in review


def test_refuses_to_overwrite_an_existing_packet(tmp_path):
    worksheet = calculate_plan(load_plan(write_plan(tmp_path)))
    output_dir = tmp_path / "packet"

    write_bundle(worksheet, output_dir)

    with pytest.raises(FileExistsError, match="already exists"):
        write_bundle(worksheet, output_dir)
