# Contract: Marsal brand logo and visible text

**Surface**: `MarsalPage._read_brand(node)` called from `read_dashboard` for `dashboard.right_sidebar.brand`.

**Caller**: `tests/sanity/marsal_dashboard/test_dashboard_sanity.py` via `read_dashboard` and `assert_dashboard_matches`. The test does not locate the image.

The golden file is not an input to the page. `node` is the `brand` mapping the helper already loaded.

## Logo

Resolve `div.imageContainer img` inside the report frame (`_report_frame`).

When several such images are visible, use the image in the sidebar that contains the filter comboboxes. Do not use an image inside a chart.

The check passes only when that image is visible and `naturalWidth > 0`. The wait ends at `self.timeout`. Empty `alt` is not read and is not a failure by itself.

The image check does not return a YAML field. It runs before the brand mapping is returned. On failure the method raises `dashboard.right_sidebar.brand` with:

- whether the image was visible
- the `naturalWidth` that was read

It does not put `name` or `subtitle` into the result in order to pass.

## Text

For each string value on `node` (`name` and `subtitle` in the current file):

- Take the phrase from `node`. Do not replace it with a literal in Python.
- Build quote variants with `_quote_variants` and fold with `_fold`.
- Search visible text in the report frame. Header text and footer text count.
- Ignore the logo `img` (`alt`, `innerText`, `textContent`).
- Ignore the host page and the catalog search box.
- A longer visible line that contains the folded phrase is a match.
- Return that key mapped to the on-screen slice.

`yaml_screen._assert_value` then requires `_fold_quotes` of that slice to equal `_fold_quotes` of the YAML leaf.

When the phrase is absent, omit the key. The comparer raises:

`dashboard.right_sidebar.brand.<key>: העוגן לא נמצא ולכן הבלוק לא נבדק`

## Unchanged

- `read_dashboard` still returns a dict in the shape of `dashboard`.
- `brand.name` and `brand.subtitle` remain compared leaves.
- `apply_dashboard_filters`, the smoke test, `core/`, and `data/marsel/db_sanity.yaml` stay as they are.
- `DASHBOARD_SEARCH_TERM` is not evidence for `brand.name`.
