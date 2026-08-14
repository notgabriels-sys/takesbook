"""Command-line behavior for Takesbook."""

from __future__ import annotations

from takesbook.cli import main
from tests.helpers import write_plan


def test_check_calculates_declared_review_totals_without_writing_a_packet(tmp_path, capsys):
    plan_path = write_plan(tmp_path)

    exit_code = main(["check", str(plan_path)])

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "DECLARED — TAKE, CAPTURE, CONSENT, AND DELIVERY STATUS UNVERIFIED" in output
    assert "Declared take rows: 3" in output
    assert "Total declared duration: 25.750 seconds" in output
    assert "Worksheet-status warnings: 1" in output
    assert not (tmp_path / "packet").exists()


def test_build_writes_a_packet_once_and_refuses_a_repeat(tmp_path, capsys):
    plan_path = write_plan(tmp_path)
    output_dir = tmp_path / "packet"

    first_exit_code = main(["build", str(plan_path), "--output", str(output_dir)])
    first_output = capsys.readouterr().out
    repeat_exit_code = main(["build", str(plan_path), "--output", str(output_dir)])
    repeat_error = capsys.readouterr().err

    assert first_exit_code == 0
    assert "Wrote declared take-review packet" in first_output
    assert (output_dir / "TAKES_MANIFEST.md").is_file()
    assert repeat_exit_code == 1
    assert "error:" in repeat_error
    assert "already exists" in repeat_error


def test_invalid_plan_returns_a_clear_nonzero_error(tmp_path, capsys):
    plan_path = tmp_path / "broken.toml"
    plan_path.write_text("this is not valid = [", encoding="utf-8")

    exit_code = main(["check", str(plan_path)])

    error = capsys.readouterr().err
    assert exit_code == 1
    assert error.startswith("error:")
