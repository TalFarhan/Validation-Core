# Data Model: Portal Shell Sanity

**Date**: 2026-12-14 | **Source**: `data/portal/catalog.yaml`, shell settings, and the shell chrome on `PortalPage`

The page never loads the catalog file. The test loads it and passes one
entry at a time into `PortalPage`. Catalog card names stay in the file.
Personal Area and FAQ labels stay in settings. The other shell tab
labels and the filter caption are not rows in the catalog file.

## Catalog file

Top-level key `dashboards`: a list of 13 mappings. Order is the order
the load test opens them. This plan does not add or rename rows.

| Field | Type | Rule |
|-------|------|------|
| `title` | string | Catalog card and search text. Required. Non-empty. Used to launch the product. Not compared to the report header. |
| `secondary_auth` | boolean | Required. `true` only for the four ArcGIS products below. |
| `internal_title` | string | Optional. When present, non-empty. Checked inside the report iframe. When absent, the render check is a visible visual container. |
| `external_auth` | boolean | Optional. Absent means false. `true` on `מערכת המאי"ה` and `תמ"צ מחסים ציבוריים`. Those rows cancel an ArcGIS Online OAuth popup and may pass with `external ArcGIS Online authentication required`. |

No `value`, filter, screen id, environment name, or KPI field. An empty
list fails the load test before any product opens. A row missing
`title` or `secondary_auth`, or with a present but blank
`internal_title`, fails while the file is loaded, and the message
names the row index. A present `external_auth` that is not a boolean
fails the same way: `data/portal/catalog.yaml row <n>: external_auth must be a boolean when set`.

The 13 current rows do not set `internal_title`. A later edit may add
that field on a row whose report header is known. This plan does not
invent those strings. An English comment at the top of the file says
`internal_title` and `external_auth` are optional.

Titles below are the strings already in `data/portal/catalog.yaml`.
This plan does not rename them. `external_auth: true` is added only
on row 12.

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
10. `אירועים המוניים` — `secondary_auth: true`
11. `תמ"צ שליטה - סטטוס הנחיות מצילות חיים` — `secondary_auth: true`
12. `מערכת המאי"ה` — `secondary_auth: true`, `external_auth: true`
13. `תמ"צ מחסים ציבוריים` — `secondary_auth: true`, `external_auth: true`

Quote style in the file uses the ASCII double quote inside
`מרס"ל`, `תמ"צ`, and `המאי"ה`. `pages/maya_system/page.py` still
contains `מערכת המא"יה` and is not part of this catalog list.

These are not extra rows: authorities screens 1–7, hosen screens,
credit export, alerts status picture, alerts population. They are
screens inside a title already listed.

## Catalog entry (runtime)

The test builds one mapping per row:

- `title: str` — catalog card name
- `secondary_auth: bool`
- `internal_title: str | None` — `None` when the key is absent
- `external_auth: bool` — `False` when the key is absent

`PortalPage` stores the catalog title on the instance as
`DASHBOARD_SEARCH_TERM` for the duration of that open, because
`ReportShell._catalog_search_term` reads that attribute. It stores
`internal_title` only for the content check. The secondary-auth flag
selects whether `_bypass_secondary_auth` calls the shared helper.

## Dashboard load result

Not stored in the catalog. One record per open, written to the run
report on success and carried in the assertion on failure.

| Field | Source |
|-------|--------|
| `catalog_name` | The row's `title` |
| `url` | `page.url` after the open attempt |
| `status` | `pass` or `fail` |
| `reason` | `report rendered`, `internal title visible`, `secondary auth screen visible`, `external ArcGIS Online authentication required`, or one of the failure reasons in the contract |

## Shell labels

| Label | Source |
|-------|--------|
| `למעבר לקטלוג המוצרים` | `settings.PORTAL_ALL_PRODUCTS_LABEL` (existing default) |
| `אזור אישי` | `settings.PORTAL_PERSONAL_AREA_LABEL` default |
| `שאלות ותשובות` | `settings.PORTAL_FAQ_LABEL` default |
| `קטלוג`, `כלים נוספים`, `אודות` | Constants on `PortalPage` |
| `סנן מוצרים לפי סביבה מבצעית` | Constant on `PortalPage` |

`_env` returns a set-but-empty environment value instead of the
default. A local `.env` that still sets either shell label to empty
overrides the new default. The shell test then fails and names that
setting. `.env.example` carries the Hebrew defaults so a new copy does
not start empty.

The header is one persistent bar. It is visible on the post-login
landing page and inside the Catalog, including after each section
open. A tab is exact text. `קטלוג` is not the landing button.

The shell test walks sections in this order, after the landing click:
`אזור אישי`, `כלים נוספים`, `שאלות ותשובות`, `אודות`, `קטלוג`.
The Personal Area and FAQ strings are the setting values, which match
that list when the defaults are in force.

## Operational-environment option

Not stored. A string read from the open filter control at runtime.
The page does not contain a list of legal values. The sanity tests do
not select one and do not compare one to an expected name. An empty
read is valid when the control has no list.

## Clean load

Observed on one open. Not stored in YAML.

| Check | Where | Pass | Fail |
|-------|-------|------|------|
| Landing button | After login | `למעבר לקטלוג המוצרים` visible | That label plus URL |
| Shell header | Landing, Catalog, after each section | All five tabs and the filter caption visible | The missing label |
| Shell section | After a tab click | Selected tab, matching heading, or (Catalog only) the search box; no error banner | Section name, banner text if any, URL |
| Report iframe | Dashboard only | Visible within the page timeout | `catalog_name`, URL, `iframe not visible` |
| Error banner | Shell and dashboard | No visible alert or status banner listed in the contract | Banner text, `catalog_name` or section, URL |
| Spinner / skeleton | Dashboard iframe | No visible match of `[class*='spinner'], [class*='skeleton'], [aria-busy='true']` | `catalog_name`, URL, `spinner still visible` |
| Rendered content | Dashboard iframe | `internal_title` visible when set; otherwise one visible visual container | `catalog_name`, URL, and `internal title not visible` or `report visuals did not render` |
| ArcGIS OAuth popup | `external_auth: true` only | Popup URL contains `arcgis.com` and `oauth2/authorize`, then `בטל` is clicked or the popup page is closed. Main tab rendered, or the external-auth reason is recorded | Other rows do not use this row. A blocked main tab on the flagged product is not `iframe not visible` or `spinner still visible` |
| Return | After each dashboard, including the external-auth outcome | `קטלוג` tab clicked and the search box visible | The tab name plus URL |

The catalog title inside the report is not a row in this table.

State of a product during the load test: Catalog → opened by card name
→ checked → Catalog, via the `קטלוג` tab. The next entry starts from
the Catalog.

## Relationships

- One catalog file has many entries.
- One test run has one `PortalPage` and reads every entry.
- One shell header has five tabs and one filter control.
- Two of those tabs are setting values. Three tabs and the filter are
  page constants.
- The filter control has zero or more option labels discovered at run
  time. None of those labels is a catalog entry.
- An entry with `secondary_auth: true` may show the in-portal ArcGIS
  gate. The crawl does not start the SMS helper for the OAuth popup.
- An entry with `external_auth: true` is `מערכת המאי"ה` or
  `תמ"צ מחסים ציבוריים`. Its ArcGIS Online authorize popup is
  cancelled by `PortalPage`. The other entries do not set the flag.
- An entry with `internal_title` uses that phrase as its content check.
  The other entries use a visual container.
- One open produces one load-result log line.
- No entry references a report page class, a golden YAML, or a SQL
  client.
