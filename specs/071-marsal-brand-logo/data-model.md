# Data Model: Marsal Brand Logo and Visible Text

**Date**: 2026-12-13 | **Source**: `data/marsel/db_sanity.yaml` key `dashboard.right_sidebar.brand`

The page never loads this file. The helper loads `dashboard` and passes the mapping into `read_dashboard`. This pass does not change any leaf. It names the brand leaves, the logo image, and the visible text those leaves must match.

## Brand block (unchanged)

`dashboard.right_sidebar.brand` is a mapping of two strings:

| Key | Role |
|-----|------|
| `name` | Visible dashboard text. Compared with quote folding. Not read from the logo image. |
| `subtitle` | Visible dashboard text. Compared with quote folding. Not read from the logo image. |

Both leaves stay in the YAML. The page receives them on the `brand` node. It does not store a second copy.

No other key under `brand` is added. A key that is absent from the node is not invented. Locator keys elsewhere in `dashboard` (`title`, `label`, `id`, `chart_type`, `type`, `direction`, `theme`, `table_columns`) stay locators and are not part of this model.

## Sidebar logo

The logo is not a YAML field.

| Fact | Rule |
|------|------|
| Element | `div.imageContainer img` in the report frame |
| Sidebar | The pane that contains the filter comboboxes, when more than one image container is visible |
| Visible | The element is visible |
| Loaded | `naturalWidth > 0` inside the page timeout |
| `alt` | Empty. Not compared. Not a source for `name` or `subtitle` |
| Text | `innerText` and `textContent` of the `img` are not the brand phrases |

A chart image is not this logo.

## Visible brand text

For each string value on the brand node:

| Fact | Rule |
|------|------|
| Where | Visible text in the report frame, including a dashboard header line and a footer line |
| Excluded | The logo `img`, its `alt`, and any text outside the report frame (portal catalog, host page) |
| Match | The folded phrase is contained in the folded visible text. The whole line may be longer than the phrase |
| Fold | ASCII `"` and Hebrew gershayim `״` (U+05F4), via the existing `_fold` / `_quote_variants` on the page and `_fold_quotes` in `yaml_screen.py` |
| Returned value | The on-screen slice that matched, so the comparer can show `ui` and `golden` |
| Missing phrase | The key is omitted. The comparer raises the missing-anchor message on `dashboard.right_sidebar.brand.<key>` |

## State of one brand read

1. The logo image is resolved, visible, and loaded. Otherwise the read fails with visibility and `naturalWidth`, and the phrases are not filled in.
2. Each present string leaf is matched in report visible text, or omitted.
3. The mapping that remains is what `assert_dashboard_matches` compares to the YAML brand block.

`date_range`, `filters`, KPI values, and the other dashboard children are outside this model. Their readers stay as spec 062 defined them.
