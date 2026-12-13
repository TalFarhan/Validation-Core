# Data Model: Portal Shell Sanity

**Date**: 2026-12-10 | **Source**: `data/portal/catalog.yaml`

The page never loads this file. The test loads it and passes one entry
at a time into `PortalPage`. Titles stay in the file. This document
lists those titles because they are the catalog contract already
present on the page objects. It does not add products.

## Catalog file

Top-level key `dashboards`: a list of 13 mappings. Order is the order
the load test opens them. Each mapping has only:

| Field | Type | Rule |
|-------|------|------|
| `title` | string | Catalog search text. Required. Non-empty. The same string must be visible after the product opens. |
| `secondary_auth` | boolean | Required. `true` only for the four ArcGIS products below. |

No `value`, filter, screen id, or KPI field. An empty list fails the
load test before any product opens. A row missing `title` or
`secondary_auth` fails while the file is loaded, and the message names
the row index.

### Rows

1. `שליטה בניוד` — `secondary_auth: false`
2. `ניתוח התרעות` — `secondary_auth: false`
3. `צריכת אשראי` — `secondary_auth: false`
4. `תמונת מצב הפסקות חשמל` — `secondary_auth: false`
5. `מרס"ל` — `secondary_auth: false`
6. `הערכת מצב רשויות` — `secondary_auth: false`
7. `תמ"צ חוסן` — `secondary_auth: false`
8. `כשירויות חילוץ במרחב האזרחי` — `secondary_auth: false`
9. `ניתוח פניות הסברה` — `secondary_auth: false`
10. `תמ"צ אירועים המוניים` — `secondary_auth: true`
11. `תמ"צ שליטה - סטטוס הנחיות מצילות חיים` — `secondary_auth: true`
12. `מערכת המא"יה` — `secondary_auth: true`
13. `תמ"צ מחסים ציבוריים` — `secondary_auth: true`

Quote style in the file matches the page object: `מרס"ל`, `תמ"צ`,
`המא"יה` use the ASCII double quote, as those classes do.

These are not extra rows: authorities screens 1–7, hosen screens,
credit export, alerts status picture, alerts population. They are
screens inside a title already listed.

## Catalog entry (runtime)

The test builds one object or mapping per row:

- `title: str`
- `secondary_auth: bool`

`PortalPage` stores the title on the instance as
`DASHBOARD_SEARCH_TERM` for the duration of that open, because
`ReportShell._catalog_search_term` reads that attribute. The ready
phrase for that open is the same title. The secondary-auth flag selects
whether `_bypass_secondary_auth` calls the shared helper.

## Shell section

Not a YAML entity. Two settings:

| Setting | Default | Used for |
|---------|---------|----------|
| `PORTAL_PERSONAL_AREA_LABEL` | empty | Personal Area control name |
| `PORTAL_FAQ_LABEL` | empty | FAQ control name |
| `PORTAL_ALL_PRODUCTS_LABEL` | `למעבר לקטלוג המוצרים` | Catalog control, already present |

An empty Personal Area or FAQ label is a failed precondition, not a
skipped section.

## Clean load

Observed on one open. Not stored.

| Check | Pass | Fail |
|-------|------|------|
| Report iframe | Visible within the page timeout | Title plus URL in the message |
| Title | `title` visible on the page or in the iframe | Title plus URL |
| Spinner / skeleton | No visible match of `[class*='spinner'], [class*='skeleton'], [aria-busy='true']` in the iframe after the wait | Title |
| Error banner | No visible alert or status banner listed in the contract | Banner text plus title |

State of a product during the load test: Catalog → opened → checked →
Catalog. The next entry starts from the Catalog. Personal Area and FAQ
do not change catalog entries.

## Relationships

- One catalog file has many entries.
- One test run has one `PortalPage` and reads every entry.
- An entry with `secondary_auth: true` uses `pages/secondary_auth.py`.
  The other entries do not.
- No entry references a report page class, a golden YAML, or a SQL
  client.
