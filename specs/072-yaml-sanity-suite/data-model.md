# Data Model: YAML Sanity Suite

The page does not load `data/rescue/db_sanity.yaml`. The schema test
and the screen test load it and pass a screen block into
`RescueCapabilitiesPage`.

## SanityDocument

| Field | Type | Rule |
|---|---|---|
| `dashboard` | map of Screen | Required. The only root key the loader returns. |

## Screen

| Field | Type | Rule |
|---|---|---|
| key | YAML key, e.g. `screen_1_national_status` | Parametrize id. Not compared as a caption. |
| `title` | string | Required, non-empty. Proves the screen opened. |
| `view_code` | string, optional | Context only. Rescue value is `"02"`. |
| `filters` | map of Filter | Optional. |
| `summary_cards` | map of leaves | Optional. Read after filters, before tabs. |
| `tabs` | map of Tab | Optional. |
| `event_breakdown` | map of EventGraph | Optional. Screen-level, after filters. |
| `tags` | list of strings, optional | Selected by `--sanity-tag`. Not a leaf. |
| `card_titles` | map of strings, optional | Locator map for summary cards. Not a leaf. |

## Filter

| Field | Type | Rule |
|---|---|---|
| key | `district`, `sub_district`, `authority`, `unit` | Filter id. It is the `<id>` segment in a filter `actual=missing` path. |
| `label` | string | Required when `value` is not `null`. Visible caption. |
| `value` | string, number, or `null` | `null` means do not change the slicer. `"X"` is not a filter value. |

The 2026-12-15 Smart Filter amendment adds no field. `label` still
identifies the sandbox `ul.TokensContainer`. `value` is still the chip
text. The page accepts a shell only when its box has `width <= 450`
and `height <= 80`. A taller box is the filter column and is not a
second entity. A filter miss is not a comparer leaf. It is
`dashboard.filters.<id>` with `actual=missing`, `stage` (`input`,
`option`, or `chip`), and `label`. `stage=option` also carries the
clicked shell box as `x,y,width,height`.

Applied context on a failure is the map of ids whose `value` is not
`null`.

## Tab

| Field | Type | Rule |
|---|---|---|
| key | `saar`, `mihaletz_02` | Parametrize id `tabs-<key>`. |
| `label` | string | Required. The control the page clicks. |
| `has_table` | bool | Required. `false` forbids a `table` block and forbids UI rows. |
| measures | maps and leaves | `active_units_planned` may be a number (סער) or a map (מחלץ). The walker handles both. |
| `chart` | map, optional | Compared leaves only. All-null chart is skipped. |
| `table` | Table, optional | Present only when `has_table` is true. |
| `tags` | list of strings, optional | Same tag rule as Screen. |
| `captions` | map of strings, optional | Locator map for tab measures. Not a leaf. |

## Table

| Field | Type | Rule |
|---|---|---|
| `rows` | list of Row | Source of truth for the view projections. |
| `views` | map of View | Optional. Expanded before the leaf walk. |
| `columns` | map of strings, optional | Locator map for column headers. Not a leaf. |

### Row

Scalar fields from the current מחלץ row: `district`, `sub_district`,
`authority`, `unit`, `establishment_year`, `unit_size`,
`current_year_event`, `execution_status`, `next_year_event`, `score`.

Identity fields are the non-null strings (`district`, `sub_district`,
`authority`, `unit`, `current_year_event`, `next_year_event`).
`execution_status: "X"` is presence-only and is not identity.
`establishment_year`, `unit_size`, and `score` are measures.

### View

| Field | Type | Rule |
|---|---|---|
| `kind` | `composed_path` or `summary` | Required. |
| `parts` | list of source field names | `composed_path` only. Order is the join order. |
| `join` | string | `composed_path` only. Rescue uses `", "`. |
| `path_field` | string | Name of the joined leaf. Rescue uses `next_year_event_path`. |
| `label` | string | `summary` only. Expected caption, compared as text. |
| `aggregate` | `copy_when_single` | The only accepted aggregate in this slice. |
| `overrides` | map of leaves | Replaces the projected leaf, including `"X"` and `null`. |

Expansion for the rescue מחלץ row:

- Path = `ביקורת חטיבה` + `, ` + `מועצה אזורית אשכול` + `, ` + `אשכול` + `, ` + `נפת הבשור` + `, ` + `מחוז דרום`.
- Projected leaves follow the source row.
- Both views override `unit_size` with `"X"`.
- `score: null` on the source stays a skip on the views.

## EventGraph

| Field | Type | Rule |
|---|---|---|
| key | `graph_1_2026`, `graph_2_2027` | Parametrize id. |
| `year` | int | Exact. |
| `legend` | list of strings | Membership. Extras ignored. |
| `percentage` | float | Numeric rule. `100.0` is 100. |
| `representation_table` | list of `{event, percentage}` | Identity is `event`. `percentage: 1` is the number 1. |

Legend text and `event` text are not aliases of each other.

## Placeholder

| Written form | Class | Compare |
|---|---|---|
| empty YAML (`score:`) | `null` | Skip. |
| `null` | `null` | Skip. |
| missing key | absent | Skip. The schema does not require the key. |
| `"X"` | presence | UI text non-empty, not `nan`, not `error`. |
| `0` | value | Exact integer 0. |
| `""` | value | Exact empty string after normalization. |
| any other token such as `TODO` | invalid | Schema failure. No browser run for that file. |

## Reading

The dict returned by `read_screen` uses the same keys as the golden
block for the section under test. View keys arrive as already-read UI
structures (`drilldown`, `total`), not as the declaration. The
comparer expands the declaration, then compares.

`has_table`, `label`, `kind`, `parts`, `join`, `tags`, `title`,
`view_code`, `card_titles`, `captions`, and `columns` are not required
in the reading.

## Failure

| Field | Source |
|---|---|
| `path` | Dotted YAML path, row identity in brackets. |
| `expected` | Golden leaf, or the expanded view leaf. |
| `actual` | UI leaf, or `missing`. |
| `context.screen` | Screen key. |
| `context.tab` | Tab key, or empty when the section is screen-level. |
| `context.filters` | Applied filter values. |
| `reason` | Present when the section anchor is missing. Fixed sentence: `העוגן לא נמצא ולכן הבלוק לא נבדק`. |

## State

The golden file has no workflow state. The only transition is
placeholder to concrete value, done by editing the YAML. The suite
does not write back to the file.

## Live file gap (2026-12-16)

`data/rescue/db_sanity.yaml` currently has `views.show_as_table` and
representation `value: 1`. The contracted shape is `views.drilldown`,
`views.total`, and representation `percentage: 1`. Labels, concrete
measures, `score: null`, and the locator maps stay. The plan's Phase 3
restores the contracted shape. The schema does not reject the drifted
file, because `composed_path` and a numeric `value` are legal on their
own.
