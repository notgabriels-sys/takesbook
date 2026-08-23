# Takesbook

Takesbook is an offline Python command-line tool for turning a declared take-review worksheet
into a compact, exact-duration review packet. It is useful after a session when you need to
organize notes about possible takes and comp candidates before you have enough evidence to call
anything approved.

Every packet carries this state:

    DECLARED — TAKE, CAPTURE, CONSENT, AND DELIVERY STATUS UNVERIFIED

This is intentional. Takesbook records supplied worksheet declarations only. It does not inspect
audio, DAW sessions, performer releases, consent evidence, client briefs, or delivery results.

## What it calculates

From a strict TOML plan, Takesbook produces:

- each declared take row with an exact decimal duration;
- total declared duration;
- per-source declared duration and take-row counts;
- counts by review, comp, and consent declarations;
- explicit worksheet warnings, such as a declared selection whose consent declaration remains
  unverified.

The warning is a prompt for evidence. It is not a legal, technical, editorial, or performance
verdict.

## Install

Takesbook has no runtime dependencies beyond Python 3.11 or newer.

    python -m pip install .

For local development:

    python -m pip install -e ".[dev]"

## Declare a plan

The included fictional example is safe to copy:

    [session]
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

All fields are required. Takesbook rejects unknown fields, duplicate take IDs, duplicate
source/take-number pairs, blank text, non-positive or boolean take numbers, unsupported statuses,
and durations that are not positive decimal strings.

### Status declarations

Review status:

- unreviewed
- keep
- maybe
- reject

Comp status:

- unassigned
- candidate
- declared_select

Consent status:

- unverified
- declared_confirmed
- not_applicable

Declared_confirmed means that the plan contains that declaration. It is not proof of permission.
Declared_select means that the plan contains a proposed selection. It is not proof of a final comp.

Durations stay exact internally. For a declared duration string d:

    total_declared_duration = sum(d for every declared take row)

## Run it

Inspect the plan without creating files:

    takesbook check examples/synthetic-takesbook.toml

Write a new packet:

    takesbook build examples/synthetic-takesbook.toml --output review/takes-packet

Build refuses to overwrite an existing output directory. Use a new path for each review packet.

## Packet contents

A successful build creates:

- TAKES_MANIFEST.md — declared source-plan filename/hash, output hashes, and boundaries;
- TAKE_LOG.csv — machine-readable declared take rows and calculated warning labels;
- TAKE_REVIEW.md — a readable declared context, summaries, full log, and warning list.

The manifest records only the plan filename, not an absolute local path. Takesbook reads the plan
but never changes it.

## Scope and boundaries

Takesbook does not:

- prove that a take was captured, exists, is readable, is complete, or represents a stated source;
- inspect timing, pitch, audio quality, technical integrity, performance, or a DAW/session;
- determine the validity of consent, ownership, or contractual clearance;
- turn a proposed comp selection into a final editorial decision;
- establish that material meets a client/label brief or has been delivered, accepted, or released.

For delivery decisions, compare actual exported media and the real written brief before assigning a
delivery verdict.

## Development

Run tests and linting:

    python -m pytest -q
    python -m ruff format --check src tests
    python -m ruff check src tests

## License

MIT. See LICENSE.

---

---

<!-- funnel-footer -->
Part of the Gabriel Tools + Code catalog — [browse all tools, products, repositories, and services](https://gabriel-tools-and-code.notgabriels960914.chatgpt.site/).

Free and open source: [theme-contrast](https://github.com/notgabriels-sys/theme-contrast) (WCAG contrast checking for colour themes) · [htmlshot](https://github.com/notgabriels-sys/htmlshot) (HTML → exact-size PNG/PDF) · [50 dark themes for Claude Code](https://github.com/notgabriels-sys/claude-code-50-dark-themes).

Hologram People soundware and Gabriel audio/product work are linked from the master catalog above.

Mixing and mastering enquiries — [public preview](https://gabriel-mixing-and-mastering-d1dmyt.v2.appdeploy.ai/).
