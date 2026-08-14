"""Write declared take-review packets without turning worksheet status into capture evidence."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from takesbook.calculate import SourceSummary, TakeWorksheet, format_seconds

STATE_LABEL = "DECLARED — TAKE, CAPTURE, CONSENT, AND DELIVERY STATUS UNVERIFIED"


@dataclass(frozen=True)
class OutputBundle:
    """The three generated files for one declared take-review worksheet."""

    output_dir: Path
    manifest: Path
    take_log_csv: Path
    review_markdown: Path

    def files(self) -> tuple[Path, Path, Path]:
        """Return generated packet files in a stable order."""

        return (self.manifest, self.take_log_csv, self.review_markdown)


def write_bundle(worksheet: TakeWorksheet, output_dir: Path) -> OutputBundle:
    """Write a new packet, refusing any existing output directory."""

    destination = Path(output_dir)
    if destination.exists():
        raise FileExistsError(f"output directory already exists: {destination}")
    take_log_csv = _render_take_log_csv(worksheet)
    review_markdown = _render_review_markdown(worksheet)
    generated_hashes = {
        "TAKE_LOG.csv": _sha256_bytes(take_log_csv.encode("utf-8")),
        "TAKE_REVIEW.md": _sha256_bytes(review_markdown.encode("utf-8")),
    }
    manifest = _render_manifest(worksheet, generated_hashes)

    destination.mkdir(parents=True, exist_ok=False)
    manifest_path = destination / "TAKES_MANIFEST.md"
    csv_path = destination / "TAKE_LOG.csv"
    review_path = destination / "TAKE_REVIEW.md"
    manifest_path.write_text(manifest, encoding="utf-8")
    csv_path.write_text(take_log_csv, encoding="utf-8")
    review_path.write_text(review_markdown, encoding="utf-8")
    return OutputBundle(
        output_dir=destination,
        manifest=manifest_path,
        take_log_csv=csv_path,
        review_markdown=review_path,
    )


def _render_take_log_csv(worksheet: TakeWorksheet) -> str:
    """Render ordered declared take rows and any review-state warnings."""

    warning_map = _warning_map(worksheet.warnings)
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(
        stream,
        fieldnames=(
            "id",
            "source",
            "take_number",
            "duration_seconds",
            "review_status",
            "comp_status",
            "consent_status",
            "notes",
            "warnings",
        ),
        lineterminator="\n",
    )
    writer.writeheader()
    for take in worksheet.plan.takes:
        writer.writerow(
            {
                "id": take.id,
                "source": take.source,
                "take_number": take.take_number,
                "duration_seconds": format_seconds(take.duration_seconds),
                "review_status": take.review_status,
                "comp_status": take.comp_status,
                "consent_status": take.consent_status,
                "notes": take.notes,
                "warnings": "; ".join(warning_map.get(take.id, ())),
            }
        )
    return stream.getvalue()


def _render_review_markdown(worksheet: TakeWorksheet) -> str:
    """Render a readable declared review worksheet with no capture-status assertion."""

    session = worksheet.plan.session
    warnings = _render_warning_list(worksheet.warnings)
    return (
        "# Take review\n\n"
        f"**State:** `{STATE_LABEL}`\n\n"
        "## Declared context\n\n"
        f"- Title: {_markdown_cell(session.title)}\n"
        f"- Review note: {_markdown_cell(session.review_note)}\n"
        f"- Declared take rows: `{len(worksheet.plan.takes)}`\n"
        f"- Total declared duration: "
        f"`{format_seconds(worksheet.total_duration_seconds)}` seconds\n\n"
        "## Declared status counts\n\n"
        "| Status family | Declaration | Count |\n"
        "| --- | --- | ---: |\n"
        f"{_render_status_rows('review', worksheet.review_status_counts)}\n"
        f"{_render_status_rows('comp', worksheet.comp_status_counts)}\n"
        f"{_render_status_rows('consent', worksheet.consent_status_counts)}\n\n"
        "## Declared source summary\n\n"
        "| Source | Take rows | Declared duration (seconds) | Declared select rows |\n"
        "| --- | ---: | ---: | ---: |\n"
        f"{_render_source_rows(worksheet.source_summaries)}\n\n"
        "## Declared take log\n\n"
        "| ID | Source | # | Duration (seconds) | Review | Comp | Consent | Notes |\n"
        "| --- | --- | ---: | ---: | --- | --- | --- | --- |\n"
        f"{_render_take_rows(worksheet)}\n\n"
        "## Warnings needing evidence\n\n"
        f"{warnings}\n"
        "## Boundary\n\n"
        "This packet organizes supplied worksheet declarations. It does not establish that a take "
        "was captured, exists as a readable audio file, represents a named source, was reviewed, "
        "was selected into a real comp, has valid consent, meets technical requirements, or has "
        "been delivered, accepted, or released.\n"
    )


def _render_status_rows(family: str, counts: tuple[tuple[str, int], ...]) -> str:
    """Render one declared status-family table block."""

    return "\n".join(
        f"| {family} | {_markdown_cell(status)} | {count} |" for status, count in counts
    )


def _render_source_rows(summaries: tuple[SourceSummary, ...]) -> str:
    """Render declared source totals in first-seen source order."""

    return "\n".join(
        (
            f"| {_markdown_cell(summary.source)} | {summary.take_count} | "
            f"{format_seconds(summary.total_duration_seconds)} | "
            f"{summary.declared_select_count} |"
        )
        for summary in summaries
    )


def _render_take_rows(worksheet: TakeWorksheet) -> str:
    """Render declared take values, without converting their statuses into a decision claim."""

    return "\n".join(
        (
            f"| {_markdown_cell(take.id)} | {_markdown_cell(take.source)} | "
            f"{take.take_number} | {format_seconds(take.duration_seconds)} | "
            f"{_markdown_cell(take.review_status)} | {_markdown_cell(take.comp_status)} | "
            f"{_markdown_cell(take.consent_status)} | {_markdown_cell(take.notes)} |"
        )
        for take in worksheet.plan.takes
    )


def _render_warning_list(warnings: tuple[str, ...]) -> str:
    """Render an explicit none-observed marker or a stable list of declared-state warnings."""

    if not warnings:
        return "No worksheet-status warnings were calculated from the supplied declarations.\n\n"
    return "".join(f"- {_markdown_cell(warning)}\n" for warning in warnings) + "\n"


def _render_manifest(worksheet: TakeWorksheet, generated_hashes: dict[str, str]) -> str:
    """Render source-plan provenance and the non-evidentiary packet boundary."""

    source_hash = _sha256_file(worksheet.plan.source_path)
    return (
        "# Takesbook manifest\n\n"
        f"**State:** `{STATE_LABEL}`\n\n"
        "## Declared source plan\n\n"
        f"- Plan file name: `{worksheet.plan.source_path.name}`\n"
        f"- Plan SHA-256: `{source_hash}`\n"
        f"- Declared take rows: `{len(worksheet.plan.takes)}`\n"
        f"- Total declared duration: "
        f"`{format_seconds(worksheet.total_duration_seconds)}` seconds\n\n"
        "## Boundary\n\n"
        "This packet calculates supplied declarations only. It does not establish that a take was "
        "captured, exists, is technically usable, is the stated performance, has valid consent, "
        "is selected in a final comp, satisfies a client or label brief, or has been delivered, "
        "accepted, or released.\n\n"
        "## Generated files\n\n"
        f"- `TAKE_LOG.csv` — SHA-256 `{generated_hashes['TAKE_LOG.csv']}`\n"
        f"- `TAKE_REVIEW.md` — SHA-256 `{generated_hashes['TAKE_REVIEW.md']}`\n"
    )


def _warning_map(warnings: tuple[str, ...]) -> dict[str, tuple[str, ...]]:
    """Group calculated warning labels by declared take ID."""

    grouped: dict[str, list[str]] = {}
    for warning in warnings:
        label, separator, take_id = warning.partition(":")
        if not separator or not take_id:
            continue
        grouped.setdefault(take_id, []).append(f"{label}:{take_id}")
    return {take_id: tuple(labels) for take_id, labels in grouped.items()}


def _markdown_cell(value: object) -> str:
    """Keep one declared text value in a Markdown row without adding table structure."""

    return (
        str(value)
        .replace("\\", "\\\\")
        .replace("|", "\\|")
        .replace("\r\n", "<br>")
        .replace("\n", "<br>")
    )


def _sha256_file(path: Path) -> str:
    """Hash the source plan locally without changing it."""

    return _sha256_bytes(path.read_bytes())


def _sha256_bytes(data: bytes) -> str:
    """Return one lowercase SHA-256 digest."""

    return sha256(data).hexdigest()
