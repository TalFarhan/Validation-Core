# Data Model: Split Authorities Status Dashboard by Screen

This refactor introduces no persistent application data. The following entities describe ownership and the existing runtime state.

## Authorities Status dashboard

| Field | Description |
| --- | --- |
| Entry point | `pages.authorities_status.page.AuthoritiesStatusPage` |
| Constructor | `AuthoritiesStatusPage(page: Page)` |
| Identity | `DASHBOARD_SEARCH_TERM = "הערכת מצב רשויות"` |
| Portal base | `ReportShell`, inherited through `AuthoritiesStatusCommon` |
| Screens | Seven screen classes, each inheriting from `AuthoritiesStatusCommon` |

The facade combines the seven screen classes into a single instance. Every screen and the common class use that same instance.

## Screen

| Screen | Module | Class | Responsibility |
| --- | --- | --- | --- |
| 1 | `screen1.py` | `AuthoritiesStatusScreen1` | National status, survey status, facilities, and missing daily reports |
| 2 | `screen2.py` | `AuthoritiesStatusScreen2` | Service targets, sector profile, protection data, and grade trends |
| 3 | `screen3.py` | `AuthoritiesStatusScreen3` | Reference table and exported summary |
| 4 | `screen4.py` | `AuthoritiesStatusScreen4` | Protection and activation, survey counts, and fractions |
| 5 | `screen5.py` | `AuthoritiesStatusScreen5` | Tasks and targets |
| 6 | `screen6.py` | `AuthoritiesStatusScreen6` | Attendance by role |
| 7 | `screen7.py` | `AuthoritiesStatusScreen7` | Educational institutions, sections, tabs, and gap charts |

Each screen owns the methods, module-level definitions, and JavaScript assigned to it in [method-mapping.md](method-mapping.md).

## Runtime state

| Attribute | Initial value | Existing use |
| --- | --- | --- |
| `url` | `settings.PORTAL_CATALOG_URL` | Portal catalog location |
| `_screen_2_title` | `""` | Title of Screen 2 |
| `_screen_3_title` | `""` | Title of Screen 3 |
| `_block_title` | `""` | Title passed to generic screen navigation |
| `_block_export_cache` | `None` | Cached exported rows; reset when opening a block screen or starting a block read |
| `_last_nav_match` | `""` | Last matched navigation label |
| `_screen_1_selected` | `{}` | Screen 1 filter selections, restored after date changes |
| `_screen3_menu_samples` | Created when needed | Samples retained during Screen 3 export reading |
| `_gap_chart_debug` | Created when needed | Diagnostic information for Screen 7 gap charts |

`AuthoritiesStatusCommon.__init__` retains the original initialization sequence, starting with `super().__init__(page)`. Screen classes and the facade define no additional constructor.

## Ownership mapping

| Field | Description |
| --- | --- |
| Original definition | Method, function, constant, or class attribute name |
| Original lines | Location in the baseline source |
| Target module | Exactly one of `common.py` and `screen1.py`–`screen7.py` |
| Basis | Screen usage, shared usage, or retained existing definition |
| Public name | Name used when another module imports a previously private module-level definition |

Validation rules:

- Every original definition appears exactly once.
- The baseline source hash matches before implementation begins.
- Nested functions remain inside their enclosing method.
- Existing definitions with no current caller are retained.

## JavaScript asset

| Field | Description |
| --- | --- |
| Path | Relative path under `pages/authorities_status/js/` |
| Owner | Screen or common module that uses the script |
| Content | Exact decoded content of the original Python string, or a template for the dynamic script |
| Form | Static script or template |

Assets are loaded once and cached. The identical attribute-cleanup script used by Screens 3 and 6 is stored once in `js/common/`.

## Baseline and verification record

| Field | Description |
| --- | --- |
| Source snapshot | Copy of the pre-change working-tree source and its SHA-256 |
| Test results | Individual test identifier and pass, fail, or skip result |
| Delivery step | Common extraction or one screen migration |
| Differences | Any changed result, with explanation |

## State transitions

1. **Baseline**: All definitions are in the original `AuthoritiesStatusPage`.
2. **Common extracted**: Shared definitions are in `common.py`; unmoved screen definitions remain on `AuthoritiesStatusPage`.
3. **Screen N extracted**: Screen N and its JavaScript are in their target locations; the facade adds that screen class to its bases.
4. **Complete**: All seven screens are extracted, and `AuthoritiesStatusPage` is a thin facade.

Every transition preserves the dashboard's existing runtime state transitions: open report, navigate to a screen, apply filters, read values, optionally open and leave a table view, and report existing failures.
