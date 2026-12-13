# Implementation Plan: Screen 7 Donut Total Count

**Branch**: `main` (git checkout stays; spec directory `067-screen7-donut-total`) | **Date**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/067-screen7-donut-total/spec.md`

**Note**: This plan is filled by `/speckit-plan`. The formal `tasks.md` is produced by `/speckit-tasks`.

`.specify/feature.json` was pinned to `specs/066-screen3-table-back`.
That slice is the Screen 3 Show-as-a-table exit and already has a plan.
This command's input is the Screen 7 donut total `סך_הכל` reading `100`
instead of `12`. Planning created `specs/067-screen7-donut-total/` and
repointed `feature.json` here. Spec 066 is not edited. Planning does
not switch the git checkout.

## Summary

`test_authorities_screen7_matches_golden` fails at
`dashboard.screen_7_educational_institutions.educational_institutions.סך_הכל`
with `ui='100' golden=12`
(`result/runs/20261210_111557`). The screenshot shows `100.0%` in the
donut center and `12` above `סה"כ` on the summary row of the
`מוסדות חינוך` card. The five status counts sit on that same row.

`read_screen_7_metrics` calls `read_block_metrics`. The English key
`educational_institutions` with `type: donut` goes to
`_read_donut_measures`. The leaf `סך_הכל` is spaced to `סך הכל`. That
caption is not painted, so `_metric_near` returns `""`. The leaf then
calls `_donut_callout_number`, which returns the first short Hebrew
token that is not one of the measure captions and is followed by a
number. The card title ends in `חינוך` immediately before `100.0%`.
The number pattern can take `100` and leave `.0%`, because `.` is not
`%`, so the negative lookahead does not reject the percent. The
returned string is `100`. `_assert_value` prints that string. It is
not asked to strip a `%` that is no longer in the value.

The count `12` is already paired with `סה"כ` by `_metric_near` /
`_zipped_metrics` (the measure line above the caption). The breakdown
labels use that same pairing. The callout scan reads a number after a
Hebrew token, which can be the next slice, and it cuts a grouped
number down to its first digits (`1` from `1,234`).

The fix stays in `_read_donut_measures` and `_donut_callout_number`.
`סך_הכל` is `_metric_near` on the painted token `סה"כ`. It does not
call the callout. A missing `סה"כ` measure stays empty. The callout's
number pattern must still reject a percent, including the decimal form
`100.0%`, so a later fallback cannot return `100`. Do not look up the
card title `מוסדות חינוך`. Do not edit `_metric_near`,
`_zipped_metrics`, `_adjacent_number`, `_measure_text`, the percent
leaf, the `פירוט` loop, the golden file, or `yaml_screen.py`.

## Technical Context

**Language/Version**: Python 3.11+. The page is the existing Playwright page object. Golden files are PyYAML and are not edited.

**Primary Dependencies**: The donut text blob from `_donut_measure_blob`, plus `_metric_near`, `_fold_quotes`, and `_measure_text` already on this page. No new package. No SQL client.

**Storage**: `data/reshuyot/db_sanity.yaml`, block `dashboard.screen_7_educational_institutions`. `educational_institutions.סך_הכל` is `12`. `אחוז_פתיחה` is `100.0`. `פירוט` stays `12 / 0 / 0 / 0 / 0`. The file is not rewritten. The date `10/06/2026` and `מדיניות_התגוננות: "חלקית"` stay.

**Testing**:

- Gate: `pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`
- Marker `sanity`. Verbosity `-v` matches `pytest.ini` `addopts`.
- Pass means `educational_institutions.סך_הכל` matches `12` after the existing date and policy filter, and the rest of the block still matches, including `אחוז_פתיחה` and `פירוט`.
- On a red run, read the assertion text and `screenshot.png` before changing the caption. The screenshot is the page state at the assertion.
- Screens 1–6 are not part of the gate. Screen 4 donuts use the Hebrew-title branch of `_read_typed_visual` and do not call `_read_donut_measures`. Do not change `_metric_near` or `_measure_text`, which those screens share.
- Fleet smoke is not a gate. Layer 0, Layer 2, and the fleet page are not edited.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing `authorities_status_dashboard` fixture.

**Project Type**: Internal validation framework. Domain page `pages/authorities_status/page.py`. Golden YAML `data/reshuyot/`. Sanity tests `tests/sanity/authorities_status_dashboard/`.

**Performance Goals**: N/A. The donut read already has the container text. This pass does not add a wait, a scroll, or a second visual lookup.

**Constraints**:

- Edit only `pages/authorities_status/page.py`, and only `_read_donut_measures` and `_donut_callout_number`.
- Do not edit the Screen 7 test, `yaml_screen.py`, the golden YAML, or `core/`.
- Do not hardcode `12`, `100`, `100.0`, or `חלקית`.
- `סך_הכל` uses `_metric_near` with the painted caption `סה"כ` (quote forms already folded by `_fold_quotes`). Assign that result directly. Do not chain `or _donut_callout_number`.
- Do not search `מוסדות חינוך` or `סך הכל` for this number. `סך הכל` is not painted. The title sits on the percent.
- A line that contains `%` is not the total. `_measure_text` already rejects `100.0%`. Leave that function as it is.
- `0` is a real total. Do not replace it.
- A grouped measure (`1,234`, `1 234`, NBSP, narrow NBSP) is returned as the whole line `_metric_near` already returns. The callout regex `\d+` must not be the totals reader.
- `_donut_callout_number` must not match the integer prefix of a percent. `100.0%`, `75.5%`, and `0%` are not counts. The lookahead has to cover an optional decimal before `%`.
- `אחוז_פתיחה` stays on `_percent_near_label`. `פירוט` stays on `_metric_near` per leaf.
- `read_screen_7_metrics` still returns through `read_block_metrics`. Date, filters, `summary`, tables, and bottom tabs stay.
- Comments inside the page stay English.
- Do not switch git branches.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `pages/authorities_status/page.py` | EDIT | `סך_הכל` reads the measure paired with `סה"כ`. The callout scan no longer accepts a percent as that count. |
| `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py` | NONE | Already compares the golden block, including the date and the policy filter. |
| `tests/sanity/authorities_status_dashboard/yaml_screen.py` | NONE | `_assert_value` already compares an integer after stripping grouping marks. The bug is the string `100` the reader returned. |
| `data/reshuyot/db_sanity.yaml` | NONE | Golden `סך_הכל: 12` and `אחוז_פתיחה: 100.0` stay. |
| `core/` | NONE | The donut labels are this report's. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. `AuthoritiesStatusPage` already subclasses `ReportShell`. Login, catalog search, iframe wait, and last-refresh stay in Layer 0. This pass does not add portal steps.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. `core/` is not edited. `סה"כ`, `סך_הכל`, and the institutions labels stay on the authorities page, where the donut reader already lives. `core/` does not load the golden file.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. `read_screen_7_metrics` keeps its contract. The Screen 7 test body stays. Fleet smoke is not the gate because Layer 0, Layer 2, and the fleet page are not edited. The authorities gate is Screen 7.
- **Page object discipline (IV)**: PASS. The test still calls `read_screen_7_metrics` through `assert_screen_matches_golden`. Locators stay on the page. The test does not gain a donut walk.
- **Warehouse as source of truth (V)**: PASS for this slice. The contract is UI versus `data/reshuyot/db_sanity.yaml`. No business SQL is added. The total is read from the visual text.
- **Observability (VI)**: PASS. `validation_step` stays on the shared Screen 7 walk. CSV, screenshot, and trace hooks on the shared session stay.
- **Extract shared behavior only (VII)**: PASS. The totals caption stays inside the donut reader this page already uses. It is not copied into `core/components/` or `tests/helpers/`. `_metric_near` is called, not widened.

**Post-design re-check**: PASS. The design edits `_read_donut_measures` and `_donut_callout_number` on `pages/authorities_status/page.py` only. `סך_הכל` is the measure `_metric_near` pairs with `סה"כ`. It does not use the card title and it does not use the callout. The callout number pattern rejects a percent so `100.0%` cannot become `100`. `אחוז_פתיחה`, `פירוט`, `_metric_near`, `_measure_text`, `read_screen_7_metrics`, the Screen 7 test, the golden file, and `core/` stay. No branch switch.

## Project Structure

### Documentation (this feature)

```text
specs/067-screen7-donut-total/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── screen7-donut-total.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
pages/authorities_status/page.py
  # EDIT: _read_donut_measures reads סך_הכל with _metric_near on the
  #       painted caption סה"כ. It does not call _donut_callout_number
  #       for that leaf. אחוז_פתיחה and פירוט stay.
  # EDIT: _donut_callout_number does not treat the integer prefix of a
  #       percent (100.0%, 75.5%, 0%) as a count.
tests/sanity/authorities_status_dashboard/test_screen7_sanity.py
  # NONE
tests/sanity/authorities_status_dashboard/yaml_screen.py
  # NONE
data/reshuyot/db_sanity.yaml
  # NONE — סך_הכל stays 12, אחוז_פתיחה stays 100.0
core/                               # NOT touched
```

**Structure Decision**: One domain-page fix inside the donut reader
Screen 7 already uses. The test and the golden block already describe
the total. No new module.

## Complexity Tracking

No constitution violations require justification.

The painted caption `סה"כ` stays on the authorities page because the
YAML key `סך_הכל` is not what the visual paints, and the card title
`מוסדות חינוך` is the heading next to the percent. Moving that caption
into `core/components/` would put this report's donut label into
Layer 2.

## Phase 0 and Phase 1 outputs

- [research.md](./research.md) — why `סך_הכל` is the string `100`, and why the `סה"כ` pairing already holds `12`.
- [data-model.md](./data-model.md) — the donut leaves, the painted captions, and which number each leaf owns.
- [contracts/screen7-donut-total.md](./contracts/screen7-donut-total.md) — `_read_donut_measures` after the fix.
- [quickstart.md](./quickstart.md) — the file to edit and the pytest command.
