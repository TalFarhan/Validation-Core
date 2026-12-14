# Contract: Screen 7 Gap Tab Grid

**Feature**: `070-screen7-gap-tab-scope` | **Date**: 2026-12-13

This revision edits the no-`time_range_filter` branch of
`_read_tab_section` for `gap_reasons_breakdown`. The alerts branch is
[screen7-alerts-show-as-table.md](./screen7-alerts-show-as-table.md).

Marsal, Hosen, Hasbara, Credit, Alerts, fleet, and `core/` stay unchanged.
Root `conftest.py` stays. Spec 069 stays.
`data/reshuyot/db_sanity.yaml` stays, including
`bottom_tabs_section.gap_reasons_breakdown.table_data` first row
`פער: "סיום לימודים"`, `פער_מופיע: 1`.
`yaml_screen.py` stays.
`tests/sanity/authorities_status_dashboard/test_screen7_sanity.py` stays
unless the page edit cannot make this contract observable.

The live miss is UI `פער_מופיע` `0` for `סיום לימודים`.

## Page

`pages/authorities_status/page.py`

Class `AuthoritiesStatusPage` inherits `ReportShell`.

| Rule | Value |
|------|--------|
| Screen entry | `read_screen_7_metrics` still returns `read_block_metrics`. |
| Tab dispatch | `bottom_tabs_section` still uses `_read_tab_section`. |
| Click | Each `tab_name` is still clicked, then `wait_for_block_idle`, before that child's table. |
| Order | `expected.items()` stays YAML order: `alerts`, `gap_reasons_breakdown`, `institutions_analysis`. `available_tabs` stays a label check. |
| When | The gap grid is read in the gap iteration, after `פילוח סיבות לפערי פתיחה` is clicked and before `נתוני פתיחת מוס"ח` is clicked. |
| Alerts branch | Specified in the alerts contract. This contract does not open Show as a table on the gap chart when the gap grid already has the header pair. |
| Compliance and daily trend | `_read_section` still calls `_grid_for_headers` with no root, and still matches on one distinctive header. |
| Other tables | `_read_table_rows` still calls `_grid_for_headers` with no root. |
| Menu helpers | `_open_show_as_table`, `_read_menu_rows`, `_back_to_report`, and `_menu_host` stay. The gap tab does not call `_read_menu_rows` on a host that fails the gap header pair. |

`core/components/` stays. The accepted grid stays on the domain page.

## Active grid

After the click and the idle wait, for `gap_reasons_breakdown`:

1. Resolve the selected control for `spec["tab_name"]` with the same quote folding `_click_named` already uses.
2. Build the required header set from the schema. For this tab the set is `פער` and `פער_מופיע`. Both are required on one grid. `רשות` is not in this schema.
3. Prefer the closest visual under that tab whose grid shows the full set. A container whose top sits above the tab and whose box also covers the tab is a page-level ancestor and is not the visual.
4. Accept a grid only when that same grid shows every header in the set. The first `פער_מופיע` header on a different grid does not qualify.
5. When the tab region is known and the grid is not there yet, wait inside `self.timeout` for that set on one grid in the region. One matching header does not end the wait. Do not take a frame-level `פער_מופיע` during that wait. No `sleep`, no `wait_for_timeout`, no `networkidle`.
6. `סיום לימודים` and `1` are not literals written into the row. They arrive because that grid's cell is `1`.

## Rejected grids

While the gap tab is the active iteration, the following are not read:

| Grid | Rejection |
|------|-----------|
| `נתוני פתיחת מוס"ח` | Its headers are not `פער` and `פער_מופיע`. A visible `סה"כ` of `12`, or a grid with zero column headers, does not qualify. |
| `כל הרשויות` | Summary card. No gap column headers. |
| `שינוי מגמה חיובי` | Summary card. No gap column headers. |
| `_menu_host()` | The first visible grid, when it fails the gap pair. Show as a table is not opened on it for this tab. |

Those titles are recognition for the mismatch log. They are not a
deny-list stored in `core/`. A card fails because it has no column
headers for the schema. The institutions matrix fails because its
headers are a different schema.

`_read_labeled_bars` does not supply `פער_מופיע` for this tab. Its
zero fill for a Hebrew label with no number is the `0` this contract
closes.

## Institutions tab

`institutions_analysis` uses this same method after its own click. Its
headers are its own schema (`סיבות_לפערי_פתיחה`, `רשות`, `סהכ`, and the
status columns). The institutions grid with `סהכ` `12` is accepted for
that iteration. Its golden row remains `סיום לימודים` / `גליל עליון` /
`סהכ` `12`. The gap rejection rules are the gap schema, not a ban on
that grid for the rest of the screen.

A visual that renders outside a nested tab panel may still use the
frame search when the search accepts only a grid that covers the active
schema. `_read_section` and `_read_table_rows` keep today's one-header
match.

## Rows

1. `_identity_keys` still treats `פער` as the gap identity and `סיבות_לפערי_פתיחה` plus `רשות` as the institutions identity.
2. `_align_record` still copies folded headers onto the schema. An empty header still becomes `""`.
3. A golden `0` on the other gap labels stays `0` when that is the cell in the accepted grid.
4. When no grid covers the gap pair, the failure is not a synthetic `0`.

## Mismatch log

When a grid was selected and it does not cover `פער` and `פער_מופיע`,
or the `סיום לימודים` row was taken from a rejected grid, the assertion
includes:

- the selected grid's column headers
- the values on the row whose identity is `סיום לימודים`

The log does not click and does not replace `פער_מופיע` with `1`.

## What stays green

- `alerts.table_data` returns `מטה יהודה` under `מתחילת_המלחמה` by the alerts contract.
- `pikud_haoref_compliance.table_data` and `daily_trend_summary.table_data` stay on `_read_section`.
- `institutions_analysis.table_data` and `total` still match.
- The donut, `summary`, the policy filter, and the date stay on their current readers.
- Screen 2, Screen 3, and Screen 5 keep the Show as a table helpers. Those helpers are not rewritten.

## Out of scope

- Rewriting `פער_מופיע` in the golden file.
- Editing `_open_tab_chart` or the shared menu helpers.
- Scoping `_read_section` or `_read_table_rows`.
- Treating the institutions table's status `0` or `סה"כ` `12` as the gap measure.
- Fleet smoke.
