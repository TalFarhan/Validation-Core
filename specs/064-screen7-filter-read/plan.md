# Implementation Plan: Screen 7 Policy Filter Read

**Branch**: `054-authorities-screen2-sanity` (git checkout stays; spec directory `064-screen7-filter-read`) | **Date**: 2026-12-09 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/064-screen7-filter-read/spec.md`

**Note**: This plan is filled by `/speckit-plan`. The formal `tasks.md` is produced by `/speckit-tasks`.

`.specify/feature.json` was pinned to `specs/063-screen6-district-filter`.
That slice is the Screen 6 district-chip read and already has a plan.
This command's input is the Screen 7 read of `מדיניות_התגוננות`, which
returns the row selector `בחירת שורה` while the chip `חלקית` is selected.
Planning created `specs/064-screen7-filter-read/` and repointed
`feature.json` here. Spec 063 is not edited. Planning does not switch
the git checkout.

## Summary

`test_authorities_screen7_matches_golden` applies `מדיניות_התגוננות`.
The blue chip `חלקית` is visible. The golden compare then fails with
`dashboard.screen_7_educational_institutions.filters.מדיניות_התגוננות: ui='בחירת שורה' golden='חלקית'`.
`בחירת שורה` is the table row selector on the same screen.

`_chips` reaches `_sandbox_tokens`. The unnamed-chip branch runs only
when the role name starts with `בחיר` (bet, het, yod, resh).
`מדיניות התגוננות` does not, the placeholder input is already gone, and
`_chips` returns `[]`. The read then climbs `_filter_host` to the
`visualContainer` and takes the first non-empty line of `inner_text`.
That line is `בחירת שורה`. The guard `startswith("בחר")` does not match
it: `בחר` is bet, het, resh, and `בחירת` has a yod between het and resh.
`חלקית` is later in the same text and is never reached.

The fix stays on `pages/authorities_status/page.py`. Read the selected
token for a label that does not start with `בחיר`, using the same
"one selected container, siblings still prompting" rule Screen 6 already
uses, and only when this role was not already found empty. Reject both
chrome spellings (`בחר` and `בחיר` / `בחירת`) and `גלול` on the host-text
fallback so `בחירת שורה` cannot be returned ahead of the chip. Do not
narrow `_filter_host`; other callers share that climb. Do not change the
`בחיר` branch Screen 6 already passes through. `חלקית` is not a constant.
The golden file is not edited. `core/` is not edited.

## Technical Context

**Language/Version**: Python 3.11+. The page is the existing Playwright page object. Golden files are PyYAML and are not edited.

**Primary Dependencies**: Playwright locators and `frame.evaluate` already used by `_chips`, `_sandbox_tokens`, `_sandbox_chip`, `_filter_host`, and `_read_block_filter`. No new package. No SQL client. `Slicer` is not given a new method.

**Storage**: `data/reshuyot/db_sanity.yaml`, block `dashboard.screen_7_educational_institutions.filters.מדיניות_התגוננות` (golden string `חלקית`). Sibling filters on that block stay `null`. Screen 6's `בחירת_מחוז: "מחוז צפון"` stays. The file is not rewritten.

**Testing**:

- Gate, in this order:
  - `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`
  - `pytest tests/sanity/authorities_status_dashboard/test_screen6_sanity.py -m sanity -v`
  - `pytest tests/sanity/authorities_status_dashboard/test_screen4_sanity.py -m sanity -v`
  - `pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v`
- Marker `sanity`. Verbosity `-v` matches `pytest.ini` `addopts`.
- Screen 7 is the failure this pass fixes. Screen 6 is the regression gate for the chip path that already returns `מחוז צפון`. Screen 5's only non-null filter is the list `בחירת_משימות_מתוך_יעדים`. Screen 4's filters are all `null`.
- Screens 1–3 are not part of the gate. Their placeholder-present `_chips` branch is left as it is except for the chrome-prefix check, which still drops a `בחר…` prompt. If that inner-text branch starts returning a different list, those three files are re-run before the pass is done.
- Fleet smoke is not a gate. Layer 0, Layer 2, and the fleet page are not edited.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing `authorities_status_dashboard` fixture.

**Project Type**: Internal validation framework. Domain page `pages/authorities_status/page.py`. Golden YAML `data/reshuyot/`. Sanity tests `tests/sanity/authorities_status_dashboard/`.

**Performance Goals**: N/A. The extra acceptance is the scan `_sandbox_tokens` already runs for `בחיר` labels. No new wait, no `sleep`, no `wait_for_timeout`, no `networkidle`.

**Constraints**:

- Edit only `pages/authorities_status/page.py`. Do not edit the Screen 7 test, `yaml_screen.py`, the golden YAML, or `core/`.
- Do not hardcode `חלקית`, `מחוז צפון`, or any other golden label.
- The accessible name stays `_filter_role_name`: the YAML key with `_` replaced by a space (`מדיניות_התגוננות` → `מדיניות התגוננות`). Do not add that pair to `_FILTER_ROLES`.
- Keep the existing unnamed-chip branch for role names that start with `בחיר` (U+05D1 U+05D7 U+05D9 U+05E8). Screen 6 depends on it.
- For a role name that does not start with `בחיר`, accept that same single bare token container only when no container was already matched to this role and left empty. An identified empty control stays `[]` / `""` and does not inherit a sibling chip.
- A chip is taken from the token container that belongs to this filter. A title on a role card, a municipality row, or a sibling slicer is not this filter's value.
- Reject both prompt spellings: `בחר` (U+05D1 U+05D7 U+05E8, as in `בחר שורה`) and `בחיר` (U+05D1 U+05D7 U+05D9 U+05E8, as in `בחירת שורה` and `בחירת מחוז`). Also reject `גלול`.
- Do not change the `_filter_host` climb to `visualContainer`. Filter the text the read accepts. `_select_titled_checkbox` and `_checked_slicer_labels` share that host.
- `many=False` returns `str` (`""` when empty). `many=True` returns `list[str]` (`[]` when empty).
- The apply path (`_select_sandbox`, `apply_block_filters`) already selects the chip. Do not change the click.
- Checkbox slicers that already return from `_checked_slicer_labels` stay on that path when `_chips` is empty. Screen 5's task list is that path. Dropping a `בחיר` / `בחר` / `גלול` label from that list must not drop a real task name.
- Comments inside the page stay English.
- Do not switch git branches.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `pages/authorities_status/page.py` | EDIT | Let `_chips` return the selected token for a label that does not start with `בחיר`. Stop `_read_block_filter` from treating `בחירת שורה` as that value. |
| `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py` | NONE | Already asserts the golden block. |
| `tests/sanity/authorities_status_dashboard/yaml_screen.py` | NONE | Compare rule stays `ui` versus golden string. |
| `data/reshuyot/db_sanity.yaml` | NONE | Golden `חלקית` stays. Null filters stay null. |
| `core/` | NONE | The chip title is a domain read. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. `AuthoritiesStatusPage` already subclasses `ReportShell`. Login, catalog search, iframe wait, and last-refresh stay in Layer 0. This pass does not add portal steps. The sandbox token read stays on the domain page, which already owns `_sandbox_tokens` and `_select_sandbox`.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. `מדיניות התגוננות` is derived from the YAML key at the call site. `חלקית` is whatever the chip shows. Neither string is added to `core/`. `core/` is not edited and does not load the golden file. The chrome prefixes are generic Power BI prompt spellings already used on this page, not new report labels in `core/`.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. `read_block_metrics` and the four thin tests keep their signatures. The Screen 7 test body stays. Fleet smoke is not the gate because Layer 0, Layer 2, and the fleet page are not edited. The authorities gate is Screen 7 plus Screens 6, 4, and 5.
- **Page object discipline (IV)**: PASS. The test still calls `assert_screen_matches_golden`. Locators stay on the page. The assertion helper does not gain a locator.
- **Warehouse as source of truth (V)**: PASS for this slice. The contract is UI versus `data/reshuyot/db_sanity.yaml`. No business SQL is added.
- **Observability (VI)**: PASS. The failure text stays `<yaml path>: ui=... golden=...`. CSV, screenshot, and trace hooks on the shared session stay. No new logging surface.
- **Extract shared behavior only (VII)**: PASS. The token title and the row-selector rejection are this report's filter read. They do not move into `core/components/` or `tests/helpers/`. `Slicer` is not widened. `_filter_host` is not given a second xpath.

**Post-design re-check**: PASS. The design edits `_sandbox_tokens` (the non-`בחיר` acceptance only), the chrome checks on the filter read (`_chips`, `_read_block_filter`, and the sandbox fallbacks that still use only `בחר`), all on `pages/authorities_status/page.py`. The `בחיר` branch Screen 6 uses is unchanged. `_filter_host` still climbs to `visualContainer`. An empty identified control stays `[]` / `""`. No `core/` surface, no golden edit, no test edit, no branch switch.

## Project Structure

### Documentation (this feature)

```text
specs/064-screen7-filter-read/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── screen7-filter-read.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
pages/authorities_status/page.py
  # EDIT: _sandbox_tokens accepts the selected token for a role name
  #       that does not start with בחיר, when that role was not already
  #       found empty.
  # EDIT: filter-read chrome checks reject both בחר and בחיר, and גלול,
  #       so בחירת שורה is not the policy value.
tests/sanity/authorities_status_dashboard/test_screen7_sanity.py
  # NONE
data/reshuyot/db_sanity.yaml
  # NONE — מדיניות_התגוננות stays "חלקית"
core/                               # NOT touched
```

**Structure Decision**: One domain-page read. The Screen 7 test, the
assertion helper, and the golden file already describe the expected
string. No new module.

## Complexity Tracking

No constitution violations require justification.

The read stays on the authorities page because the token container, the
Hebrew filter name, and the row selector are this report's chrome.
Moving that lookup into `core/components/` would put a report label, or
a second sandbox parser, into Layer 2 for one missed chip.

## Phase 0 and Phase 1 outputs

- [research.md](./research.md) — why `בחירת שורה` wins, and the chip read plus chrome prefixes that replace it.
- [data-model.md](./data-model.md) — the policy key, the chip, the row selector, and the string result.
- [contracts/screen7-filter-read.md](./contracts/screen7-filter-read.md) — `_read_block_filter` and `_sandbox_tokens` after the fix.
- [quickstart.md](./quickstart.md) — the file to edit and the four pytest commands.
