"""Fictional take-plan fixtures for Takesbook behavior tests."""

from __future__ import annotations

from pathlib import Path


def plan_text() -> str:
    """Return one fictional declared take-review plan."""

    return """[session]
title = "Synthetic Take Review"
review_note = "Synthetic declarations only; capture, consent, and delivery remain unverified."

[[takes]]
id = "synth-01"
source = "Synthetic modular pass"
take_number = 1
duration_seconds = "12.500"
review_status = "keep"
comp_status = "candidate"
consent_status = "unverified"
notes = "Synthetic review note."

[[takes]]
id = "synth-02"
source = "Synthetic modular pass"
take_number = 2
duration_seconds = "10.250"
review_status = "maybe"
comp_status = "declared_select"
consent_status = "unverified"
notes = "Synthetic declared selection only."

[[takes]]
id = "voice-01"
source = "Synthetic spoken texture"
take_number = 1
duration_seconds = "3.000"
review_status = "reject"
comp_status = "unassigned"
consent_status = "not_applicable"
notes = "Synthetic rejected review row."
"""


def write_plan(tmp_path: Path, name: str = "takesbook.toml") -> Path:
    """Write one fictional take-review plan and return its path."""

    path = tmp_path / name
    path.write_text(plan_text(), encoding="utf-8")
    return path
