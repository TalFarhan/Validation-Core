# Phase 0 Research: Mass Events Live Filter Sanity

No item is left as NEEDS CLARIFICATION.

## Current failure shape

`apply_screen_filters` applies `block["date"]` through
`_select_dropdown("date", ...)`. That path opens the control named
`בחר תאריך התחלה` and searches for an exact option string. The YAML
value is `23.12.2026 ומעלה`. The live calendar paints day cells such as
`יום רביעי, 23 בדצמבר 2026`. The open dashboard default is today's
start date, for example `27.12.2026 ומעלה`. Exact-string dropdown
selection cannot complete.

The same YAML still stores snapshot numbers from 2026-12-23:

| Leaf | YAML now | Why it cannot stay |
|------|----------|--------------------|
| Screen 1 `summary.total_planned_activities` | `90` | Live Eilat total already moved (`103` on the 082 run). |
| Screen 1 `full_activity.count` | `90` | Same live card. |
| Screen 1 `full_activity.visible_rows_count` | `7` | Live visible count already moved (`8` on the 082 run). |
| Screen 2 summary and full-activity event counts | `1` / `1` / `0` | Daily event volume is live data. |
| Listed activity and event rows | identities dated `23/12/26` | Snapshot rows, including the known `אלי"ן`/`איל"ן` gap. |

`read_screen` indexes `block["summary"]` keys and
`"visible_rows_count" in group`. The tests index `block["title"]`.
Removing those keys without updating the reader raises `KeyError` or
drops the live count from the reading.

## Decision: New spec directory `083-mass-events-live-filters`

- **Decision**: Plan this request in
  `specs/083-mass-events-live-filters`. Repoint
  `.specify/feature.json`. Leave the git checkout on
  `test/mass-events`. Do not edit spec 082.
- **Rationale**: Setup resolved the pinned feature to
  `specs/082-mass-events-yaml-sanity`. That spec requires snapshot
  matches, forbids golden edits, and treats `90` / `7` as compared
  leaves. This request removes those matches and edits the YAML.
  Overwriting 082 would erase a different contract.
- **Alternatives considered**: Rewrite 082 in place (contradicts its
  spec and completed tasks). Switch git branches (planning in this
  repo does not switch the checkout).

## Decision: Default to the dashboard current start date

- **Decision**: On the default sanity path, do not open the calendar
  to force a past day. Keep or confirm the painted current start date
  (`today` and onward, displayed like `27.12.2026 ומעלה`). Record that
  painted value. YAML `date` becomes a dynamic token such as `today`,
  or `null`, so the comparer does not require `23.12.2026 ומעלה`.
- **Rationale**: The user forbade a hardcoded past date against live
  daily data. The dashboard already opens on the current start date.
- **Alternatives considered**: Keep selecting `23.12.2026` through the
  calendar (still pins the suite to a snapshot day). Type the
  `DD.MM.YYYY ומעלה` string into a dropdown (the control is a
  calendar).

## Decision: Map an explicit day onto the calendar cell

- **Decision**: When a check names a specific day, open
  `בחר תאריך התחלה`, map `DD.MM.YYYY` to the Hebrew cell label
  `יום <weekday>, <day> ב<month> <year>`, navigate the month if the
  open calendar is not that month, click the cell, then verify the
  calendar closed and the displayed value contains that day.
- **Rationale**: The user stated the calendar's actual label format
  and required month navigation plus close/update verification.
- **Alternatives considered**: Search for `23.12.2026 ומעלה` inside
  the calendar (that string is the closed-control display, not the
  cell). Reuse the Power BI `SlicerDate` path from Hosen (this report
  is ArcGIS, and the cell labels are the full Hebrew day names).

Hebrew month names used by the mapper: `ינואר`, `פברואר`, `מרץ`,
`אפריל`, `מאי`, `יוני`, `יולי`, `אוגוסט`, `ספטמבר`, `אוקטובר`,
`נובמבר`, `דצמבר`. Weekday names: `יום ראשון` through `יום שבת`.

## Decision: Read unfiltered counts, then apply Eilat, then wait

- **Decision**: Split the current all-at-once apply. Open the screen,
  settle the date, read counts across all instruction areas, apply
  `guidance_area` `אילת` and the remaining YAML filters, wait until
  idle, confirm the painted region contains `אילת`, then read again.
- **Rationale**: The user required a before/after Eilat comparison and
  a refresh wait before assertions. The current tests apply date and
  every filter, then read once.
- **Alternatives considered**: Infer filter effect from the filtered
  reading alone (cannot prove reduction). Apply Eilat before the
  unfiltered read (loses the baseline).

## Decision: Keep reader keys; null the live numbers

- **Decision**: Keep `title`, `date`, `filters`, `summary` keys,
  status `label` and `description`, and `visible_rows_count` as a
  present key. Set live counts and visible-row counts to `null`.
  Drop snapshot `activities` / `events` identity lists, or set them
  to `[]` and stop treating them as required golden rows. Keep
  participant bounds as validation rules.
- **Rationale**: `_read_summary` iterates `summary` keys.
  `_read_activity_group` adds `visible_rows_count` only when that key
  exists. `_assert_value` already skips `null`. The user asked to
  inspect the schema first and keep only static configuration.
- **Alternatives considered**: Delete the count keys (reader returns
  no numbers; tests cannot assert consistency). Leave `90` / `7` /
  `1` and ignore mismatches (contradicts the request). Rewrite the
  YAML from a live dump (still stale tomorrow).

## Decision: Replace snapshot compares with live consistency rules

- **Decision**: After the filtered read:
  - counts are non-negative integers;
  - `filtered <= unfiltered`;
  - if unfiltered data exists and any unfiltered visible row is
    outside Eilat, then `filtered > 0` and `filtered < unfiltered`;
  - if every unfiltered visible row is already Eilat, equality is
    accepted;
  - Screen 1 category counts sum to `total_planned_activities`;
  - Screen 2 group planned / upcoming / cancelled sum to the matching
    summary fields;
  - if Screen 1 filtered total `> 0`, then `visible_rows_count > 0`
    and `visible_rows_count <=` filtered total;
  - every visible filtered row has `guidance_area` `אילת`;
  - Screen 1 visible `activity_date` is on or after the selected
    start date.
- **Rationale**: These rules use only the painted UI. They do not
  need a warehouse value.
- **Alternatives considered**: Keep exact YAML numbers (fails on live
  drift). Require `filtered < unfiltered` even when the unfiltered
  screen is already all Eilat (false failure).

## Decision: Earlier start date is a wider range

- **Decision**: After the calendar mapper exists, select one earlier
  day, read the filtered count, restore the later current start date,
  and assert `earlier_count >= later_count`. If the calendar cannot
  expose that earlier day, record the check as `Blocked` rather than
  inventing a count.
- **Rationale**: The user asked for this comparison only if it is
  relevant once the calendar fix is in. The Mass Events date control
  is a start date "and onward", so an earlier start is a wider range.
- **Alternatives considered**: Skip the check entirely (leaves a
  requested rule undesigned). Compare two hardcoded historical days
  from the 2026-12-23 snapshot (reintroduces stale dates).

## Decision: `yaml_screen.py` and the coverage catalog are in scope

- **Decision**: Edit `tests/sanity/mass_events_dashboard/yaml_screen.py`
  and the Mass Events section of `docs/COVERAGE_CATALOG.md`.
- **Rationale**: The helper still exact-compares YAML integers and
  listed rows. Leaving it unchanged would keep asserting `90` / `7` /
  `1` after the YAML edit, or raise on missing row lists. The catalog
  currently describes snapshot compares.
- **Alternatives considered**: Change only the four files named in
  the request (helper would still fail the suite).

## Decision: Known gaps and smoke stay untouched

- **Decision**: Do not repair title `תמ"ץ`/`תמ"צ`, `אלי"ן`/`איל"ן`,
  `"פעילות מלאה /שגרה"`, reversed times, legend colors, or the smoke
  test. If snapshot rows leave the YAML, the `אלי"ן` spelling is no
  longer a compared leaf; it is still not rewritten as a product fix.
- **Rationale**: The user listed those items as out of scope.
- **Alternatives considered**: Fix the gaps while touching the YAML
  (mixes this slice with already classified findings).

## Decision: No DB, no mock, no dashboard UI edit

- **Decision**: Keep the suite YAML/UI-only. Do not add
  `db/clients/mass_events.py`. Do not stub Playwright. Do not edit
  the ArcGIS dashboard.
- **Rationale**: Explicit constraint.
- **Alternatives considered**: Warehouse counts as the new expected
  values (forbidden). Mock the calendar (hides the live failure).

## Decision: Plan phase does not execute the live suite

- **Decision**: `/speckit-plan` writes the design and the derived
  matrix. Live Actual / Status stay unexecuted. `/speckit-implement`
  re-runs both screen tests and reports the displayed date, counts,
  passed checks, and remaining gaps.
- **Rationale**: The plan skill ends after design artifacts.
- **Alternatives considered**: Drive the live report during planning
  (the skill stops at planning).
