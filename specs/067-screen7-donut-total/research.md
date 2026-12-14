# Phase 0 Research: Screen 7 Donut Total Count

`test_authorities_screen7_matches_golden` fails while comparing
`educational_institutions.סך_הכל`. The assertion text is
`dashboard.screen_7_educational_institutions.educational_institutions.סך_הכל: ui='100' golden=12`.
The failure screenshot (`result/runs/20261210_111557`) shows `100.0%`
in the donut center and `12` above `סה"כ` on the `מוסדות חינוך` card.
No item is left as NEEDS CLARIFICATION.

## Decision: New spec directory `067-screen7-donut-total`

- **Decision**: Plan this request in `specs/067-screen7-donut-total`. Repoint `.specify/feature.json`. Leave the git checkout on `main`.
- **Rationale**: Setup resolved the pinned feature to `specs/066-screen3-table-back`. That spec is the Screen 3 Show-as-a-table exit. Its plan already exists. This command asks for the Screen 7 donut total. Overwriting 066 would erase a different slice.
- **Alternatives considered**: Fill 066's existing plan (contradicts its Screen 3 spec). Extend 064 in place (that slice is the Screen 7 policy-chip read and is already planned; this failure is the next leaf after that chip matched). Extend 061 in place (that slice built the Screen 4–7 readers; this is a later miss on one leaf).

## Decision: `סך_הכל` is the callout's first token, and that token is the percent

- **Decision**: Treat `ui='100'` as the integer prefix of the donut center `100.0%`, taken by `_donut_callout_number` after `_metric_near` misses `סך הכל`.
- **Rationale**: `read_screen_7_metrics` (about line 9144) returns `read_block_metrics`. An English donut key calls `_read_donut_measures` (about line 7014). For `סך_הכל`, `_filter_role_name` produces `סך הכל` (about line 5888). That caption is not in the visual. `_metric_near` (about line 6688) returns `""`. The leaf then uses `_donut_callout_number` (about line 6967). The callout (about line 6895) matches two to eight Hebrew characters, whitespace, then a number, and skips a token that is contained in a known measure label. The card title `מוסדות חינוך` ends in `חינוך`, which is not one of those labels, and the next line is `100.0%`. The pattern `(\d+(?:\.\d+)?)(?!\s*%)` can match `100` and leave `.0%`: after the optional decimal is given up, the next character is `.`, so the lookahead does not see `%`. The function returns the first hit, which is `100`. The later hit `סה"כ` / `12` is never used. `_assert_value` (yaml_screen.py about line 99) prints `actual`. The string is already `100`. Stripping `%` in the assertion is not what produced this message.
- **Alternatives considered**: Change `_assert_value` so a percent does not satisfy an integer (the value is already `100`, and the helper is shared by every screen). Write golden `סך_הכל: 100` (that stores the opening percent in the count field). Hardcode `12` (the golden file is the expected value).

## Decision: The total is the measure already paired with `סה"כ`

- **Decision**: Read `סך_הכל` with `_metric_near(blob, 'סה"כ', "digit")`. Do not call `_donut_callout_number` for that leaf. Do not look up `מוסדות חינוך` or `סך הכל`.
- **Rationale**: On a blob shaped like the screenshot (`מוסדות חינוך`, then `100.0%`, then `12`, then `סה"כ`, then the slices), `_metric_near` on `סך הכל` is empty and `_metric_near` on `סה"כ` is `12`. `_zipped_metrics` pairs the same caption with `12` and pairs `נפתחו פיזית באופן מלא`, `מקוון`, `קפסולות`, `סגורים`, and `סיום לימודים` with their own measures. That pairing uses the measure line above the caption. The callout uses the number after a Hebrew token, which on a row of columns is the next slice (`סה"כ` followed by `0` when the next slice is `0` and the total above the caption is `12`). The card title is the wrong key because it is also the heading directly above `100.0%`. `_fold_quotes` already treats `"` and `״` as the same mark, so one caption `סה"כ` covers the painted forms.
- **Alternatives considered**: Skip the percent hit and still return the callout's next number (that number can be the following slice). Search `מוסדות חינוך` (the title plus `100.0%` wins). Teach `_metric_near` a global alias from `סך הכל` to `סה"כ` (that helper is shared; this donut is the only leaf that needs the alias).

## Decision: Zero and grouped totals stay on `_metric_near`

- **Decision**: Assign the `סה"כ` result directly. `0` is kept. `1,234` and `1 234` are kept as the whole line. A missing measure stays `""` and is not replaced by the center percent.
- **Rationale**: `_measure_text` (about line 141) accepts `0`, and it accepts `1,234` and `1 234` after commas, spaces, NBSP, and narrow NBSP are removed. `_adjacent_number` returns that whole line. The callout regex `\d+` returns `1` from both grouped forms and returns `0` from a following slice rather than from the caption's own measure. `"0"` is a non-empty string, but chaining `or _donut_callout_number` is the path that filled the empty `סך הכל` lookup with `100`. The totals leaf must not have that chain. `_assert_value` already strips grouping marks before the integer compare, so the reader does not need to reformat the line.
- **Alternatives considered**: Parse the total to an int inside the page (the other donut leaves return display text, and the assertion owns the compare). Treat `0` as missing (golden can be `0`, and the live slices already are).

## Decision: The callout must not accept a percent, and the other leaves stay

- **Decision**: In `_donut_callout_number`, a number that is the start of a percent does not match. `100.0%`, `75.5%`, and `0%` are not counts. The lookahead has to allow an optional `.` plus digits before `%`. Leave `_percent_near_label` on `אחוז_פתיחה`. Leave the `פירוט` loop on `_metric_near`. Do not change `_metric_near`, `_zipped_metrics`, `_adjacent_number`, or `_measure_text`.
- **Rationale**: Those four helpers are how Screen 4's other visuals and this donut's slices already pair a caption with a measure. `_measure_text` rejects `100.0%`, which is why the `סה"כ` pairing skips the center percent. Widening it would let a percent become a measure. Screen 4 donuts are Hebrew keys and use the `count` / `percentage` branch in `_read_typed_visual` (about line 7017). They never call `_read_donut_measures`. Repairing the callout lookahead keeps a percent from becoming a count if any other scalar leaf still falls through. It is not the totals reader.
- **Alternatives considered**: Delete `_donut_callout_number` (other scalar leaves still use it when their own caption is painted and `_metric_near` is empty). Change the percent leaf to ignore `%` (that leaf is `אחוז_פתיחה`, golden `100.0`).

## Decision: The golden block and the Screen 7 walk stay

- **Decision**: Do not edit `data/reshuyot/db_sanity.yaml`, `test_screen7_sanity.py`, or `yaml_screen.py`. `read_screen_7_metrics` still returns the block `read_block_metrics` already returns.
- **Rationale**: The golden total is `12` and the golden percent is `100.0` under `dashboard.screen_7_educational_institutions.educational_institutions`. The date and `מדיניות_התגוננות: "חלקית"` are applied before the read. The failure happens at the first donut leaf. The summary, the compliance table, the daily trend, and the bottom tabs are later keys on the same compare. Leaving them avoids hiding a later miss, and leaving the assertion avoids a shared compare change for one donut.
- **Alternatives considered**: Update golden `סך_הכל` from the screenshot (the screenshot shows `12` on `סה"כ`; the file is already `12`). Skip `סך_הכל` in the test (the anchor is required).
