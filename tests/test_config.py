"""Declared take-plan parsing expectations."""

from __future__ import annotations

from fractions import Fraction

import pytest

from takesbook.config import ConfigError, load_plan
from tests.helpers import plan_text, write_plan


def test_loads_ordered_fictional_take_declarations_with_exact_duration_values(tmp_path):
    plan_path = write_plan(tmp_path)

    plan = load_plan(plan_path)

    assert plan.source_path == plan_path.resolve()
    assert plan.session.title == "Synthetic Take Review"
    assert [
        (take.id, take.source, take.take_number, take.duration_seconds, take.comp_status)
        for take in plan.takes
    ] == [
        ("synth-01", "Synthetic modular pass", 1, Fraction(25, 2), "candidate"),
        ("synth-02", "Synthetic modular pass", 2, Fraction(41, 4), "declared_select"),
        ("voice-01", "Synthetic spoken texture", 1, Fraction(3, 1), "unassigned"),
    ]


def test_rejects_nonpositive_or_boolean_take_numbers_and_nonpositive_durations(tmp_path):
    zero_number_path = tmp_path / "zero-number.toml"
    zero_number_path.write_text(
        plan_text().replace("take_number = 1", "take_number = 0", 1), encoding="utf-8"
    )
    boolean_number_path = tmp_path / "boolean-number.toml"
    boolean_number_path.write_text(
        plan_text().replace("take_number = 1", "take_number = true", 1), encoding="utf-8"
    )
    zero_duration_path = tmp_path / "zero-duration.toml"
    zero_duration_path.write_text(
        plan_text().replace('duration_seconds = "12.500"', 'duration_seconds = "0"'),
        encoding="utf-8",
    )

    with pytest.raises(ConfigError, match="positive integer"):
        load_plan(zero_number_path)
    with pytest.raises(ConfigError, match="positive integer"):
        load_plan(boolean_number_path)
    with pytest.raises(ConfigError, match="positive decimal string"):
        load_plan(zero_duration_path)


def test_rejects_duplicate_ids_duplicate_source_numbers_unknown_fields_and_bad_statuses(tmp_path):
    duplicate_id_path = tmp_path / "duplicate-id.toml"
    duplicate_id_path.write_text(
        plan_text().replace('id = "synth-02"', 'id = "synth-01"'), encoding="utf-8"
    )
    duplicate_number_path = tmp_path / "duplicate-number.toml"
    duplicate_number_path.write_text(
        plan_text().replace("take_number = 2", "take_number = 1"), encoding="utf-8"
    )
    unknown_path = tmp_path / "unknown.toml"
    unknown_path.write_text("unexpected = true\n" + plan_text(), encoding="utf-8")
    bad_status_path = tmp_path / "bad-status.toml"
    bad_status_path.write_text(
        plan_text().replace('review_status = "keep"', 'review_status = "approved"'),
        encoding="utf-8",
    )

    with pytest.raises(ConfigError, match="duplicate take id"):
        load_plan(duplicate_id_path)
    with pytest.raises(ConfigError, match="duplicate take number"):
        load_plan(duplicate_number_path)
    with pytest.raises(ConfigError, match="unknown field"):
        load_plan(unknown_path)
    with pytest.raises(ConfigError, match="must be one of"):
        load_plan(bad_status_path)
