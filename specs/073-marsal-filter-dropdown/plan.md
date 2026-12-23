# Implementation Plan: Marsal Filter Dropdown

**Branch**: `test/rescue-dashborad` (planning does not switch the checkout; spec directory `073-marsal-filter-dropdown`) | **Date**: 2026-12-16 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/073-marsal-filter-dropdown/spec.md`, plus the `/speckit-plan` failure report for `test_marsal_dashboard_matches_golden`.

**Note**: This plan is filled by `/speckit-plan`. `tasks.md` is filled by `/speckit-tasks`.

`.specify/feature.json` was pinned to `specs/072-yaml-sanity-suite`. That slice is the rescue YAML engine and already has a plan. This command's input is the Marsal district dropdown, so planning created `specs/073-marsal-filter-dropdown/` and repointed `feature.json` here. Spec 072, spec 062, and spec 071 are not edited. Planning does not switch the git checkout.

## Summary

`test_marsal_dashboard_matches_golden` raises `dashboard.right_sidebar.filters[district]: העוגן לא נמצא ולכן הבלוק לא נבדק` inside `apply_dashboard_filters`. The YAML label `מחוז` is the text of a `span.textRun`. The dropdown that must be operated is a separate node: `div.slicer-dropdown-menu` with `role="combobox"`, `data-testid="slicer-dropdown"`, and `aria-label="MahoznamePQR"`.

The page looks up a combobox by the Hebrew label. `_caption_boxes` only sees `.visual-textbox`, the lookup returns empty, and `_slicer_for` falls back to `role_name` `מחוז`. `Slicer.control` then misses the dropdown.

This pass keeps the golden leaves and keeps `Slicer.select`. The page finds the `span.textRun` for the YAML `label`, takes the nearest ancestor that contains exactly one filter dropdown, and passes that dropdown's `aria-label` to `Slicer`. The same lookup serves every `right_sidebar.filters` entry. `MahoznamePQR` is read from the district dropdown. It is not written into Python.

## Technical Context

**Language/Version**: Python 3.11+. The page is the existing Playwright page object. The golden file is PyYAML and is not edited.

**Primary Dependencies**: Playwright locators already used by `MarsalPage`, `Slicer`, `SlicerDefinition`, `_fold`, `_quote_variants`, and `_plain`. No new package. No SQL client. `Slicer.select` is called, not replaced. `ReportShell._report_frame` is called, not replaced.

**Storage**: `data/marsel/db_sanity.yaml`. `dashboard.right_sidebar.filters` district stays `label: מחוז` and `selected_value: מחוז דן`. The file is not rewritten.

**Testing**:

- Gate: `.\venv\Scripts\python.exe -m pytest tests/sanity/marsal_dashboard/test_dashboard_sanity.py::test_marsal_dashboard_matches_golden -m sanity -v`
- Marker `sanity`. Verbosity `-v` is already in `pytest.ini` `addopts`.
- Pass means the golden comparison finishes, and the district step operated the combobox whose `aria-label` is `MahoznamePQR`.
- A missing caption or a missing one-dropdown ancestor still fails as `dashboard.right_sidebar.filters[<id>]: העוגן לא נמצא ולכן הבלוק לא נבדק`.
- A later mismatch names its own YAML path. Golden numbers stay.
- `tests/ui/marsal_dashboard/` is not part of this gate and is not edited.
- Fleet smoke is not a gate. `navigate` is unchanged. Layer 0 and Layer 2 are not edited.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing `marsal_dashboard` fixture.

**Project Type**: Internal validation framework. Domain page `pages/marsal/page.py`. Golden YAML `data/marsel/`. Sanity tests `tests/sanity/marsal_dashboard/`.

**Performance Goals**: The caption and dropdown lookup stay inside the timeouts `apply_dashboard_filters` and `Slicer.select` already use. No `sleep`, no `wait_for_timeout`, no `networkidle`.

**Constraints**:

- Edit `pages/marsal/page.py`. The change is the filter caption lookup and the `role_name` handed to `Slicer`. A private helper on that page is allowed when it only resolves a `span.textRun` to that dropdown's `aria-label`.
- `tests/sanity/marsal_dashboard/yaml_screen.py` and `test_dashboard_sanity.py` change only if the page edit cannot make the current assertions pass. The golden file stays.
- Leave `read_dashboard`, the date-range writer, `wait_for_dashboard_idle`, and the brand reader unchanged.
- Leave `core/components/slicer.py` unchanged. `Slicer.select` remains the click path. The combobox and the listbox are matched by the `aria-label` this page reads.
- Do not hardcode `MahoznamePQR`. District's dropdown exposes that `aria-label` on the current report. The other filters expose their own field names, which the same lookup reads.
- Do not call `Slicer` with the Hebrew `label` when the lookup returns an empty name. Raise the existing anchor for that filter `id`.
- Match the caption exactly after the existing quote fold. `מחוז` matches a `span.textRun` whose text is `מחוז`. It does not match `מחוז דן` or `מחוזות`.
- Accept the ancestor that contains exactly one visible filter dropdown. An ancestor that contains several, including the report frame, is not a match. Skip `aria-label="SlicerDate"`.
- Comments inside the page stay English.
- Do not switch git branches.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `pages/marsal/page.py` | EDIT | Resolve each sidebar filter from `span.textRun` plus the one dropdown in that slicer. Pass the dropdown `aria-label` to `Slicer`. Drop the Hebrew `role_name` fallback. |
| `tests/sanity/marsal_dashboard/yaml_screen.py` | ONLY IF NEEDED | The comparer already walks the golden tree. |
| `tests/sanity/marsal_dashboard/test_dashboard_sanity.py` | ONLY IF NEEDED | Already calls `apply_dashboard_filters` and compares the dashboard. |
| `data/marsel/db_sanity.yaml` | NONE | District `label` and `selected_value` stay. |
| `tests/ui/marsal_dashboard/` | NONE | Freshness smoke stays. |
| `core/` | NONE | The field name is this report's. `Slicer` stays report-agnostic. |
| `specs/062-marsal-dashboard-sanity/` | NONE | The suite plan stays. |
| `specs/071-marsal-brand-logo/` | NONE | The brand reader stays. |
| `specs/072-yaml-sanity-suite/` | NONE | Rescue stays on its plan. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. `MarsalPage` subclasses `ReportShell` and composes `Slicer`. Login, catalog search, iframe wait, and last-refresh stay on Layer 0. This slice changes the `role_name` the page supplies. `Slicer.select` stays the click path. The page does not copy click-and-retry logic.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. `core/` is not edited. `מחוז` stays in the YAML `label` and is passed into the page. `MahoznamePQR` is read from the district dropdown's `aria-label`. It is not added to `core/` or to the YAML.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. `navigate` and the ready locator stay, so fleet smoke is not the gate. The Marsal golden test is the gate. Its public sequence (`navigate`, `apply_dashboard_filters`, `read_dashboard`) stays. A test edit is allowed only when the current assertions cannot observe a correct page lookup.
- **Page object discipline (IV)**: PASS. The test still calls the page. The `span.textRun` locator and the dropdown locator stay on `MarsalPage`. The test does not gain a locator.
- **Warehouse as source of truth (V)**: PASS for this slice. The contract is UI versus `data/marsel/db_sanity.yaml`. No business SQL is added. The dropdown's field name is chrome, not a measure.
- **Observability (VI)**: PASS. Screenshot and trace hooks on the shared session stay. A missing dropdown still raises the existing anchor from `apply_dashboard_filters`, including the filter id.
- **Extract shared behavior only (VII)**: PASS. Pairing this report's caption with its dropdown is Marsal sidebar behavior. It stays on `MarsalPage`. `Slicer` keeps matching an opaque `role_name`.

**Post-design re-check**: PASS. The design edits the filter lookup on `pages/marsal/page.py` only. The caption is a visible `span.textRun` equal to the YAML `label`. The dropdown is the single `div.slicer-dropdown-menu` combobox (`data-testid="slicer-dropdown"`) in that caption's ancestor, and its `aria-label` is the `Slicer` name. District resolves to `MahoznamePQR` by that read. The Hebrew label is not the fallback name. The golden file, `yaml_screen.py`, the test, `core/`, spec 062, spec 071, and spec 072 stay. No branch switch.

## Project Structure

### Documentation (this feature)

```text
specs/073-marsal-filter-dropdown/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── marsal-filter-dropdown.md
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
pages/marsal/page.py
  # EDIT: apply_dashboard_filters / _slicer_for / caption lookup.
  #       Caption: visible span.textRun whose text equals the YAML label.
  #       Dropdown: the one div.slicer-dropdown-menu combobox
  #       (data-testid=slicer-dropdown) in that caption's ancestor.
  #       role_name: that node's aria-label (district reads MahoznamePQR).
  #       Empty discovery raises the existing filter anchor.
  #       SlicerDate stays on the date-range writer.
core/components/slicer.py
  # NONE — Slicer.select keeps clicking combobox and option by role_name
data/marsel/db_sanity.yaml
  # NONE — label מחוז, selected_value מחוז דן
tests/sanity/marsal_dashboard/test_dashboard_sanity.py
  # ONLY IF NEEDED
```

**Structure Decision**: Validation Core domain page. The Marsal page owns the caption-to-dropdown pairing. Layer 2 `Slicer` receives an opaque accessible name. The golden file stays Layer 3 under `data/marsel/`. The sanity test stays in `tests/sanity/marsal_dashboard/`.

## Complexity Tracking

No constitution violation. The page already composes `Slicer`. This slice changes the name it passes. A Layer 2 helper that searched by Hebrew caption would put a report rule in `core/`, so the pairing stays on `MarsalPage`.

## Implementation slices

Dependencies run downward. `tasks.md` remains the task list.

### Slice 1 — Caption to dropdown name

**Objective**: `apply_dashboard_filters` binds each sidebar filter to the dropdown in that slicer.

**Areas**: `pages/marsal/page.py` only. See `contracts/marsal-filter-dropdown.md`.

**Changes**: Find `span.textRun` by the YAML `label`. Use the ancestor that contains exactly one filter dropdown. Read `aria-label`. Remove the fallback that passes the Hebrew label to `Slicer`. Keep `Slicer.select`, Escape, and `wait_for_dashboard_idle`. Leave the date-range writer on `SlicerDate`.

**Exit**: A code read shows district's `role_name` comes from the dropdown attribute, and an empty lookup raises `dashboard.right_sidebar.filters[district]` with the existing anchor. `MahoznamePQR` does not appear as a Python literal.

### Slice 2 — Golden gate

**Objective**: The reported test gets past district and completes the comparison.

**Areas**: No new files. A page fix stays in `pages/marsal/page.py`. Golden numbers stay.

**Exit**:

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/marsal_dashboard/test_dashboard_sanity.py::test_marsal_dashboard_matches_golden -m sanity -v
```

The district combobox used in the run has `aria-label="MahoznamePQR"`. If a later path fails, stop and report that path.

## Verification

| Requirement | Check |
|---|---|
| US1, FR-001, FR-002, FR-003, FR-004, SC-001 | The golden test passes district. The operated combobox is `div.slicer-dropdown-menu` with `aria-label="MahoznamePQR"`. The literal is absent from the page source. |
| US2, SC-002 | The same run applies `sub_district`, `authority`, `desks`, `request_status`, and `need_status` through the same lookup. |
| FR-005, SC-004 | Empty discovery raises the existing anchor and does not call `Slicer` with `מחוז`. |
| FR-006, FR-007, AC-001 through AC-005, SC-003 | Diff stays in `pages/marsal/page.py` unless the test cannot observe the lookup. `core/` and the YAML are untouched. Comments stay English. |
| Edge: `SlicerDate` | The date-range writer is unchanged. The filter lookup skips that `aria-label`. |
| Edge: extra `מחוז` text | Exact caption text, and only a one-dropdown ancestor, select the slicer. |

Fleet smoke is not a gate. `core/`, `pages/fleet_dashboard/`, and `specs/072-yaml-sanity-suite/` are not edited.

## Risks

| Risk | What fails | Mitigation |
|---|---|---|
| Caption and dropdown share only the report frame | The ancestor contains every sidebar dropdown, so district still raises the anchor. | Accept only an ancestor with exactly one filter dropdown. Report the anchor. Do not hardcode `MahoznamePQR` in that run. |
| Listbox accessible name differs from the combobox | `Slicer.select` waits on the option and times out after the dropdown opens. | Stop and report the combobox `aria-label` and the listbox name. Leave `core/components/slicer.py` unchanged until that evidence exists. |
| Field rename | A published model changes `MahoznamePQR`. | The page reads `aria-label` from the caption's dropdown, so the new name is picked up without a Python edit. |
| Neighbor slicer | A wide row match would select `נפה` for the `מחוז` caption. | The one-dropdown ancestor replaces the horizontal gap test for this lookup. |
| Later golden mismatch | District is applied and a KPI or table leaf differs. | Stop on that YAML path. Do not rewrite `data/marsel/db_sanity.yaml`. |

**Compatibility**: No migration. The filename, the filter ids, and the Hebrew labels stay. Other dashboards keep their own page objects. There is no feature flag.

**Rollout**: The page lookup lands first. The golden test is the gate. A district anchor after the lookup change stops the slice. The suite is opt-in by path.

## Agent context

`.cursor/rules/specify-rules.mdc` points at this plan. No `update-agent-context` script is present under `.specify/scripts/`. The marker edit is the update this command defines.
