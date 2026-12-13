# Implementation Plan: Marsal Brand Logo and Visible Text

**Branch**: `test/dashboards-sanity` (git checkout stays; spec directory `071-marsal-brand-logo`) | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/071-marsal-brand-logo/spec.md`, plus the `/speckit-plan` direction for `right_sidebar.brand`:

Keep `data/marsel/db_sanity.yaml` untouched (`brand.name: 'מרס"ל'`, `brand.subtitle: "מרכז סיוע לאזרח"`). Power BI paints the sidebar logo as `div.imageContainer img` with empty `alt=""`, so `brand.name` and `brand.subtitle` are not read from that `<img>`. The logo image must be visible and loaded (`naturalWidth > 0`). Each string value under `brand` must appear as visible text somewhere on the dashboard (footer or dashboard header included), using the suite's ASCII/Hebrew quote folding. Those phrases are not hardcoded in Python.

**Note**: This plan is filled by `/speckit-plan`. The formal `tasks.md` is produced by `/speckit-tasks`.

`.specify/feature.json` was pinned to `specs/070-screen7-gap-tab-scope`. That slice is Screen 7 of הערכת מצב רשויות and already has a plan. This command's input is the Marsal `brand` block, so planning created `specs/071-marsal-brand-logo/` and repointed `feature.json` here. Spec 070 is not edited. Spec 062 is the Marsal suite and is not edited. Planning does not switch the git checkout.

## Summary

`read_dashboard` already dispatches `right_sidebar.brand` to `_read_brand`. That method asks `_visible_phrase` for an element whose entire inner text equals `name` and, separately, `subtitle`. The sidebar logo cannot satisfy that check: it is `div.imageContainer img` and its `alt` is empty, so the words are not inside the image. A header or footer line that contains the phrase among other words also fails, because the comparison is equality of the whole element.

This pass keeps the golden leaves in the YAML and keeps the comparer. `_read_brand` gains two checks, both driven by the `brand` node it already receives:

1. The sidebar logo is the visible `div.imageContainer img` in the report frame. `naturalWidth` must be greater than 0 before the page timeout ends. `alt`, `innerText`, and `textContent` of that image are not `brand.name` or `brand.subtitle`.
2. Each string value on the brand node is searched as visible text in the report frame. A match is containment after the existing quote fold, so a longer header or footer line counts. The value returned for that key is the slice found on screen. `yaml_screen._fold_quotes` then compares it to the YAML leaf.

The catalog search term is the same characters as `brand.name`. The text search stays inside the report frame so the portal chrome cannot satisfy it. A missing phrase still omits that key and the existing anchor message fires. An image that is missing, hidden, or still at `naturalWidth` 0 raises from the brand read and does not copy the golden phrases into the result.

`apply_dashboard_filters`, the KPI and chart readers, `yaml_screen.py`, and the test stay unless the page edit cannot make the current comparison pass. `core/` stays.

## Technical Context

**Language/Version**: Python 3.11+. The page is the existing Playwright page object. The golden file is PyYAML and is not edited.

**Primary Dependencies**: Playwright locators already used by `MarsalPage._report_frame`, `expect`, `_fold`, and `_quote_variants`. `naturalWidth` is read from the image element with `evaluate`. No new package. No SQL client. `ReportShell._report_frame` is called, not replaced.

**Storage**: `data/marsel/db_sanity.yaml`. `dashboard.right_sidebar.brand.name` stays `'מרס"ל'`. `dashboard.right_sidebar.brand.subtitle` stays `"מרכז סיוע לאזרח"`. The file is not rewritten.

**Testing**:

- Gate: `.\venv\Scripts\python.exe -m pytest tests/sanity/marsal_dashboard/test_dashboard_sanity.py -m sanity -v`
- Marker `sanity`. Verbosity `-v` is already in `pytest.ini` `addopts`.
- Pass means the current dashboard comparison still matches, including `brand.name` and `brand.subtitle`, and the brand read has already required a visible logo image with `naturalWidth > 0`.
- A missing phrase still fails as `dashboard.right_sidebar.brand.<key>: העוגן לא נמצא ולכן הבלוק לא נבדק`.
- A missing, hidden, or unloaded logo fails from the page with path `dashboard.right_sidebar.brand` and the image result (`visible` and `naturalWidth`). It does not look like a filled-in golden string.
- `tests/ui/marsal_dashboard/` is not part of this gate and is not edited.
- Fleet smoke is not a gate. `navigate` is unchanged. Layer 0 and Layer 2 are not edited.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing `marsal_dashboard` fixture.

**Project Type**: Internal validation framework. Domain page `pages/marsal/page.py`. Golden YAML `data/marsel/`. Sanity tests `tests/sanity/marsal_dashboard/`.

**Performance Goals**: The logo wait and the visible-text read stay inside `self.timeout`. They do not wait past it. No `sleep`, no `wait_for_timeout`, no `networkidle`.

**Constraints**:

- Edit `pages/marsal/page.py`. A new private helper on that page is allowed when it only resolves the sidebar logo or the visible brand text. It does not move into `core/`.
- `tests/sanity/marsal_dashboard/yaml_screen.py` and `test_dashboard_sanity.py` change only if the page edit cannot make the current assertions pass. The golden file stays.
- Leave `apply_dashboard_filters`, `wait_for_dashboard_idle`, `_read_button`, `_kpi_value`, `_read_shape`, and the filter readers unchanged.
- Do not hardcode `מרס"ל` or `מרכז סיוע לאזרח` in the new page code or in the tests. The brand node passed into `_read_brand` is the source of those strings. `DASHBOARD_SEARCH_TERM` stays as it is and is not reused as the brand proof.
- Do not read `alt`, `innerText`, or `textContent` of `div.imageContainer img` as `brand.name` or `brand.subtitle`. Empty `alt` is expected.
- Build quote variants with the existing `_quote_variants` and compare with the existing `_fold` (`"` and `״`). Do not add a second normalizer.
- Search visible text in the report frame only. A match is containment of the folded phrase, including when the phrase is part of a longer header or footer line.
- On a logo failure, include whether the image was visible and the `naturalWidth` that was read. Collect that before returning a brand dict. Do not substitute the YAML strings.
- On a missing phrase, omit that key so `assert_dashboard_matches` keeps the current anchor message.
- Comments inside the page stay English.
- Do not switch git branches.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `pages/marsal/page.py` | EDIT | `_read_brand`: require a visible loaded `div.imageContainer img`; find each brand string in report-frame visible text; do not read those strings from the image. |
| `tests/sanity/marsal_dashboard/yaml_screen.py` | ONLY IF NEEDED | Already fold-compares `brand.name` and `brand.subtitle`. |
| `tests/sanity/marsal_dashboard/test_dashboard_sanity.py` | ONLY IF NEEDED | Already calls `read_dashboard` and `assert_dashboard_matches`. |
| `data/marsel/db_sanity.yaml` | NONE | `brand.name` and `brand.subtitle` stay. |
| `tests/ui/marsal_dashboard/` | NONE | Freshness smoke stays. |
| `core/` | NONE | The logo and the brand phrases are this report's. |
| `specs/062-marsal-dashboard-sanity/` | NONE | Already planned the suite. |
| `specs/070-screen7-gap-tab-scope/` | NONE | Screen 7 stays on its plan. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. `MarsalPage` already subclasses `ReportShell`. Login, catalog search, iframe wait, and last-refresh stay in Layer 0. The logo locator and the brand text search stay on the domain page. `_report_frame` is called, not reimplemented.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. `core/` is not edited. The brand phrases stay in `data/marsel/db_sanity.yaml` and are passed into the page. The image class `imageContainer` is this report's logo check and stays on `pages/marsal/page.py`. `core/` does not load the golden file.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. `navigate` and `verify_freshness` are unchanged, so the fleet smoke suite and the Marsal smoke test are not the gate. `read_dashboard` still returns the brand strings for `assert_dashboard_matches`. A test edit is allowed only when the current assertions cannot observe a correct page read.
- **Page object discipline (IV)**: PASS. The test still calls `navigate`, `apply_dashboard_filters`, `wait_for_dashboard_idle`, and `read_dashboard`. The image locator and the text search stay on the page. The test does not gain a locator.
- **Warehouse as source of truth (V)**: PASS for this slice. The contract is UI versus `data/marsel/db_sanity.yaml`. No business SQL is added. The logo has no warehouse column; it is the visual the brand block identifies, checked as a loaded image. The phrases are read from dashboard text.
- **Observability (VI)**: PASS. Screenshot and trace hooks on the shared session stay. A missing phrase still raises the anchor message from the comparer. A logo that is not visible or not loaded raises from the brand read with `naturalWidth` and does not invent a passing phrase.
- **Extract shared behavior only (VII)**: PASS. The logo check and the brand text search are this report's sidebar. They stay on `MarsalPage`. They are not copied into `core/components/`.

**Post-design re-check**: PASS. The design edits `_read_brand` only, plus a private helper on the same page if the method would otherwise read the image's `alt` or require a whole text node to equal the phrase. The logo is `div.imageContainer img` in the report frame, visible, `naturalWidth > 0`. Brand strings are contained in other visible text in that frame, folded with the existing quote helpers, and returned as the on-screen slice. The golden file, `yaml_screen.py`, the test, `core/`, spec 062, and spec 070 stay. No branch switch.

## Project Structure

### Documentation (this feature)

```text
specs/071-marsal-brand-logo/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── marsal-brand-logo.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
pages/marsal/page.py
  # EDIT: _read_brand.
  #       Sidebar logo: div.imageContainer img in the report frame.
  #       Visible, naturalWidth > 0.
  #       alt / innerText / textContent of that img are not the brand phrases.
  #       Each string on the brand node must occur in other visible
  #       text in the report frame (header and footer included).
  #       Match with the existing quote fold. Return the on-screen slice.
tests/sanity/marsal_dashboard/yaml_screen.py
  # ONLY IF NEEDED — _fold_quotes already compares the two leaves
tests/sanity/marsal_dashboard/test_dashboard_sanity.py
  # ONLY IF NEEDED
data/marsel/db_sanity.yaml
  # NONE — brand.name and brand.subtitle stay
core/                               # NOT touched
```

**Structure Decision**: One call-site change inside `_read_brand` on the Marsal page the sanity test already calls. The logo is an image load check. The YAML phrases are a visible-text check on the report. The comparer and the golden file stay.

## Complexity Tracking

No constitution violations require justification.

The logo locator stays on `MarsalPage` because it proves this report's brand block. Moving `div.imageContainer` into `core/components/` would make a sidebar logo look like a generic visual reader, and this pass has a single caller.

`_visible_phrase` stays available to `_read_brand` only. Widening it to whole-element equality on every frame would let the portal catalog satisfy `brand.name`, because that catalog term is the same characters. The brand search therefore uses the report frame and containment, and does not become a new shared text helper.

## Phase 0 / Phase 1 outputs

| Artifact | Role |
|----------|------|
| [research.md](./research.md) | Why the image is not the brand text, why whole-element equality misses a header line, and why the search stays in the report frame. |
| [data-model.md](./data-model.md) | Brand leaves, the logo image, and the visible-text match. |
| [contracts/marsal-brand-logo.md](./contracts/marsal-brand-logo.md) | What `_read_brand` checks, what it returns, and how a failure is reported. |
| [quickstart.md](./quickstart.md) | Marsal sanity pytest command, and the files that stay. |
