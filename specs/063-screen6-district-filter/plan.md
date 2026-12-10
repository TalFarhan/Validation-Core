# Implementation Plan: Screen 6 District Filter Read

**Branch**: `054-authorities-screen2-sanity` (git checkout stays; spec directory `063-screen6-district-filter`) | **Date**: 2026-12-09 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/063-screen6-district-filter/spec.md`

**Note**: This plan is filled by `/speckit-plan`. The formal `tasks.md` is produced by `/speckit-tasks`.

`.specify/feature.json` was pinned to `specs/062-marsal-dashboard-sanity`.
That slice is the Marsal YAML sanity suite and already has a plan. This
command's input is the Screen 6 read of `בחירת_מחוז` after the chip
`מחוז צפון` is selected, so planning created
`specs/063-screen6-district-filter/` and repointed `feature.json` here.
Specs 054 and 056–062 are not edited. Planning does not switch the git checkout.

## Summary

`test_authorities_screen6_matches_golden` applies `בחירת_מחוז` successfully.
The blue chip `מחוז צפון` is visible inside the `cvSandbox` frame. The golden
compare then fails with
`dashboard.screen_6_yaklar_attendance.filters.בחירת_מחוז: ui='' golden='מחוז צפון'`.

The selection path is unchanged. The read still looks for
`input[placeholder='בחירת מחוז']`. After the choice, that placeholder is gone
and the label lives on the chip's `title`. `_chips` returns `[]`. The later
sandbox read collects that title and then drops it, because a frame-wide
fallback returns a title only when it is the only one in the document.

The fix stays on `pages/authorities_status/page.py`. Resolve the token
container that belongs to the filter, and read the chip `title` from inside
that container. A single-value read returns the string. A many-value read
returns the list. A container with no chip returns `""` or `[]`. The branch
that already returns chips from a still-present placeholder stays, so Screen 1
and any filter that already matches keep their result. `מחוז צפון` is not a
constant. The golden file is not edited. `core/` is not edited.

## Technical Context

**Language/Version**: Python 3.11+. The page is the existing Playwright page object. Golden files are PyYAML and are not edited.

**Primary Dependencies**: Playwright locators and `frame.evaluate` already used by `_sandbox_input`, `_chips`, `_sandbox_chip`, and `_value_for_filter_label`. No new package. No SQL client. `Slicer` is not given a new method.

**Storage**: `data/reshuyot/db_sanity.yaml`, block `dashboard.screen_6_yaklar_attendance.filters.בחירת_מחוז` (golden string `מחוז צפון`). Sibling nulls on Screens 4, 5, and 7 stay `null`. The file is not rewritten.

**Testing**:

- Gate, in this order:
  - `pytest tests/sanity/authorities_status_dashboard/test_screen6_sanity.py -m sanity -v`
  - `pytest tests/sanity/authorities_status_dashboard/test_screen4_sanity.py -m sanity -v`
  - `pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v`
  - `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`
- Marker `sanity`. Verbosity `-v` matches `pytest.ini` `addopts`.
- Screen 6 is the failure this pass fixes. Screens 4, 5, and 7 are the regression gate. Screen 5's only non-null filter is the list `בחירת_משימות_מתוך_יעדים`. Screen 7's only non-null filter is `מדיניות_התגוננות`. Screen 4's filters are all `null`.
- Screens 1–3 are not part of the gate. Their `_chips` call still hits an input whose placeholder is present, and that branch is left as it is. If the placeholder-present branch changes, those three files are re-run before the pass is done.
- Fleet smoke is not a gate. Layer 0, Layer 2, and the fleet page are not edited.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing `authorities_status_dashboard` fixture.

**Project Type**: Internal validation framework. Domain page `pages/authorities_status/page.py`. Golden YAML `data/reshuyot/`. Sanity tests `tests/sanity/authorities_status_dashboard/`.

**Performance Goals**: N/A. One extra scoped query inside sandbox frames that are already enumerated. No new wait, no `sleep`, no `wait_for_timeout`, no `networkidle`.

**Constraints**:

- Edit only `pages/authorities_status/page.py`. Do not edit the Screen 6 test, `yaml_screen.py`, the golden YAML, or `core/`.
- Do not hardcode `מחוז צפון`, the Screen 6 title, or any other golden label.
- The accessible name stays `_filter_role_name`: the YAML key with `_` replaced by a space (`בחירת_מחוז` → `בחירת מחוז`). Do not add that pair to `_FILTER_ROLES`.
- When `input[placeholder='<role name>']` exists, `_chips` keeps today's `TokensContainer` inner-text parse. Screen 1 `read_screen_1_metrics` depends on that.
- A chip title is taken only from the container that belongs to this filter. A `title` on a role card, a municipality row, or a sibling slicer is not this filter's value.
- Reject the role name itself, a `בחר…` prompt, a `גלול…` prompt, and the clear glyphs `×` `✕` `✖` as selected values.
- `many=False` returns `str` (`""` when empty). `many=True` returns `list[str]` (`[]` when empty). `_read_block_filter` already branches on `many`; keep that contract.
- The apply path (`_select_sandbox`, `apply_block_filters`) already selects the chip. Do not change the click.
- Checkbox slicers that already return from `_checked_slicer_labels` stay on that path. Screen 5's task list is that path.
- Comments inside the page stay English.
- Do not switch git branches.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `pages/authorities_status/page.py` | EDIT | Read a selected sandbox chip from the token container's `title` once `input[placeholder='בחירת מחוז']` is gone. Empty controls stay empty. |
| `tests/sanity/authorities_status_dashboard/test_screen6_sanity.py` | NONE | Already asserts the golden block. |
| `tests/sanity/authorities_status_dashboard/yaml_screen.py` | NONE | Compare rule stays `ui` versus golden string. |
| `data/reshuyot/db_sanity.yaml` | NONE | Golden `מחוז צפון` stays. Null filters stay null. |
| `core/` | NONE | The chip title is a domain read. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. `AuthoritiesStatusPage` already subclasses `ReportShell`. Login, catalog search, iframe wait, and last-refresh stay in Layer 0. This pass does not add portal steps. The sandbox token read stays on the domain page, which already owns `_sandbox_input` and `_select_sandbox`.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. `בחירת מחוז` is derived from the YAML key at the call site. `מחוז צפון` is whatever the chip title shows. Neither string is added to `core/`. `core/` is not edited and does not load the golden file.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. `read_block_metrics` and the four thin tests keep their signatures. The Screen 6 test body stays. Fleet smoke is not the gate because Layer 0, Layer 2, and the fleet page are not edited. The authorities gate is Screen 6 plus Screens 4, 5, and 7.
- **Page object discipline (IV)**: PASS. The test still calls `assert_screen_matches_golden`. Locators stay on the page. The assertion helper does not gain a locator.
- **Warehouse as source of truth (V)**: PASS for this slice. The contract is UI versus `data/reshuyot/db_sanity.yaml`. No business SQL is added.
- **Observability (VI)**: PASS. The failure text stays `<yaml path>: ui=... golden=...`. CSV, screenshot, and trace hooks on the shared session stay. No new logging surface.
- **Extract shared behavior only (VII)**: PASS. The token title is this report's sandbox slicer read. It does not move into `core/components/` or `tests/helpers/`. `Slicer` is not widened.

**Post-design re-check**: PASS. The design edits `_chips`, `_sandbox_chip`, and the value lookup they feed, all on `pages/authorities_status/page.py`. The placeholder-present chip parse is unchanged. The document-wide single-title fallback is left in place behind the new container-scoped read, so a filter that already returns from that fallback still can. No `core/` surface, no golden edit, no test edit, no branch switch. A missing chip is still `""` or `[]`, not a title borrowed from another visual.

## Project Structure

### Documentation (this feature)

```text
specs/063-screen6-district-filter/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── screen6-district-filter.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
pages/authorities_status/page.py
  # EDIT: _chips and _sandbox_chip read the selected token's title
  #       from the sandbox container that belongs to the filter
  #       once input[placeholder=<role name>] is gone.
tests/sanity/authorities_status_dashboard/test_screen6_sanity.py
  # NONE
data/reshuyot/db_sanity.yaml
  # NONE — בחירת_מחוז stays "מחוז צפון" on screen 6 and null on 4, 5, 7
core/                               # NOT touched
```

**Structure Decision**: One domain-page read. The Screen 6 test, the
assertion helper, and the golden file already describe the expected
string. No new module.

## Complexity Tracking

No constitution violations require justification.

The read stays on the authorities page because the token container and
the Hebrew filter name are this report's slicer chrome. Moving that
lookup into `core/components/` would put a report label, or a second
sandbox parser, into Layer 2 for a one-line miss.

## Phase 0 and Phase 1 outputs

- [research.md](./research.md) — why the title is dropped, and the container-scoped read that replaces the frame-wide unique-title guess.
- [data-model.md](./data-model.md) — the filter key, the chip title, and the string-versus-list result.
- [contracts/screen6-district-filter.md](./contracts/screen6-district-filter.md) — `_read_block_filter`, `_chips`, and `_sandbox_chip` after the fix.
- [quickstart.md](./quickstart.md) — the file to edit and the four pytest commands.
