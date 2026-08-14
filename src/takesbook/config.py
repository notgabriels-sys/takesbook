"""Parse strict declared take-review plans without asserting real capture or consent facts."""

from __future__ import annotations

import re
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

TOP_LEVEL_FIELDS = frozenset({"session", "takes"})
SESSION_FIELDS = frozenset({"title", "review_note"})
TAKE_FIELDS = frozenset(
    {
        "id",
        "source",
        "take_number",
        "duration_seconds",
        "review_status",
        "comp_status",
        "consent_status",
        "notes",
    }
)
REVIEW_STATUSES = frozenset({"unreviewed", "keep", "maybe", "reject"})
COMP_STATUSES = frozenset({"unassigned", "candidate", "declared_select"})
CONSENT_STATUSES = frozenset({"unverified", "declared_confirmed", "not_applicable"})
DURATION_PATTERN = re.compile(r"(?:0|[1-9]\d*)(?:\.\d+)?\Z")


class ConfigError(ValueError):
    """Raised when a declared Takesbook plan cannot be interpreted safely."""


@dataclass(frozen=True)
class Session:
    """Declared review context; it does not establish a real session or consent state."""

    title: str
    review_note: str


@dataclass(frozen=True)
class Take:
    """A declared worksheet row, not proof that an audio take exists or has been approved."""

    id: str
    source: str
    take_number: int
    duration_seconds: Fraction
    review_status: str
    comp_status: str
    consent_status: str
    notes: str


@dataclass(frozen=True)
class TakePlan:
    """One local collection of declared take-review rows."""

    source_path: Path
    session: Session
    takes: tuple[Take, ...]


def load_plan(path: Path) -> TakePlan:
    """Load one exact-schema TOML take-review plan."""

    source_path = Path(path).resolve()
    raw = _as_mapping(tomllib.loads(source_path.read_text(encoding="utf-8")), "document")
    _require_exact_fields(raw, TOP_LEVEL_FIELDS, "document")
    session = _load_session(_as_mapping(raw["session"], "session"))
    raw_takes = raw["takes"]
    if not isinstance(raw_takes, list) or not raw_takes:
        raise ConfigError("takes must contain at least one take table")

    takes = []
    take_ids = set()
    source_numbers = set()
    for index, raw_take in enumerate(raw_takes):
        take = _load_take(_as_mapping(raw_take, f"takes[{index}]"), index)
        if take.id in take_ids:
            raise ConfigError(f"duplicate take id: {take.id!r}")
        key = (take.source, take.take_number)
        if key in source_numbers:
            raise ConfigError(
                f"duplicate take number {take.take_number} declared for source {take.source!r}"
            )
        take_ids.add(take.id)
        source_numbers.add(key)
        takes.append(take)

    return TakePlan(source_path=source_path, session=session, takes=tuple(takes))


def _load_session(raw_session: Mapping[str, object]) -> Session:
    """Validate the minimal declared review context."""

    _require_exact_fields(raw_session, SESSION_FIELDS, "session")
    return Session(
        title=_require_text(raw_session["title"], "session.title"),
        review_note=_require_text(raw_session["review_note"], "session.review_note"),
    )


def _load_take(raw_take: Mapping[str, object], index: int) -> Take:
    """Validate one declared take row and preserve exact duration arithmetic."""

    location = f"takes[{index}]"
    _require_exact_fields(raw_take, TAKE_FIELDS, location)
    take_number = raw_take["take_number"]
    if type(take_number) is not int or take_number <= 0:
        raise ConfigError(f"{location}.take_number must be a positive integer")
    return Take(
        id=_require_text(raw_take["id"], f"{location}.id"),
        source=_require_text(raw_take["source"], f"{location}.source"),
        take_number=take_number,
        duration_seconds=_parse_positive_duration(raw_take["duration_seconds"], location),
        review_status=_require_status(
            raw_take["review_status"], REVIEW_STATUSES, f"{location}.review_status"
        ),
        comp_status=_require_status(
            raw_take["comp_status"], COMP_STATUSES, f"{location}.comp_status"
        ),
        consent_status=_require_status(
            raw_take["consent_status"], CONSENT_STATUSES, f"{location}.consent_status"
        ),
        notes=_require_text(raw_take["notes"], f"{location}.notes"),
    )


def _parse_positive_duration(value: object, location: str) -> Fraction:
    """Parse a positive decimal string exactly instead of accepting binary floating point."""

    if not isinstance(value, str) or not DURATION_PATTERN.fullmatch(value):
        raise ConfigError(f"{location}.duration_seconds must be a positive decimal string")
    duration = Fraction(value)
    if duration <= 0:
        raise ConfigError(f"{location}.duration_seconds must be a positive decimal string")
    return duration


def _require_status(value: object, allowed: frozenset[str], location: str) -> str:
    """Require one explicit, supported declaration status."""

    if not isinstance(value, str) or value not in allowed:
        options = ", ".join(sorted(allowed))
        raise ConfigError(f"{location} must be one of: {options}")
    return value


def _as_mapping(value: object, location: str) -> Mapping[str, object]:
    """Require a TOML table at the stated location."""

    if not isinstance(value, Mapping):
        raise ConfigError(f"{location} must be a table")
    return value


def _require_exact_fields(
    values: Mapping[str, object], expected: frozenset[str], location: str
) -> None:
    """Reject absent required values and unrecognized fields before they become assumptions."""

    missing = sorted(expected.difference(values))
    if missing:
        raise ConfigError(f"{location} is missing required field(s): {', '.join(missing)}")
    unknown = sorted(set(values).difference(expected))
    if unknown:
        raise ConfigError(f"{location} has unknown field(s): {', '.join(unknown)}")


def _require_text(value: object, location: str) -> str:
    """Require a nonblank declared text value without rewriting it."""

    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{location} must be a nonempty string")
    return value
