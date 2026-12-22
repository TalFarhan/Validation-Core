# Contract: Golden data verification against DWH

Screen 2 `protection_data` and Screen 7 `alerts.table_data` only. Reader code for these compares stays unchanged. `core/` is not part of the contract.

## Inputs

```text
data/reshuyot/db_sanity.yaml
  dashboard.screen_2_service_targets.protection_data
  dashboard.screen_7_educational_institutions.bottom_tabs_section.alerts.table_data
```

Screen 2 filters: date `10/03/2026`, district `מחוז דרום`, sub-district `נפת לכיש`.

Screen 7 alerts identity: `רשות` `מטה יהודה`, measure `מתחילת_המלחמה`.

## Verification

1. Do not edit YAML during Screen 1 or Screen 5 reader work.
2. After Screen 5 returns to the report, re-run Screen 2 and Screen 7.
3. Record live UI values.
4. Query DWH read-only for the same date, filters, and identities.
5. Update a golden value only when DWH matches the live UI and differs from YAML.
6. If DWH still matches YAML, leave the golden file and report a product or reader mismatch.
7. If DWH cannot be queried, leave the golden file and stop the data slice.

Authorities have no warehouse client today. The check uses the existing read-only SQL Server connection. Business SQL does not move into `pages/authorities_status/page.py` or `core/`.

## Known live deltas on run 20261222_094125

Screen 2 screenshot:

| Path | Live UI | Golden |
|---|---|---|
| `mamad_mamak.count` | `317,607` | `313848` |
| `mamad_mamak.population_percentage` | `51.4` | `50.8` |

The same screenshot also differs on `shared_shelter` and `without_shelter`. Those buckets are part of the same DWH check.

Screen 7 did not open on this run. The reported later mismatch is `מטה יהודה` `מתחילת_המלחמה` `4,843` versus golden `5434`. Confirm the live value after navigation is unblocked, then run the same DWH rule.

## Out of scope

- Changing `_read_protection_data` or the Screen 7 alerts reader to force a golden match
- Editing YAML from a screenshot alone
- Adding authorities SQL to `core/`
