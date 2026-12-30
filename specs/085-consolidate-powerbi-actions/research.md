# Research: Consolidate Generic Power BI Actions

## R1. Preserve differences between existing implementations

- **Decision**: Preserve every documented variation in [comparison.md](comparison.md). Use immutable option objects whose fields describe generic behavior. Dashboard pages supply titles, labels, thresholds, and narrow callbacks.
- **Rationale**: The success criterion is identical test results. Dashboards select different visuals, submit inputs with different keys, and return different KPI types.
- **Alternatives considered**: Applying one dashboard's behavior to all dashboards would change results. Passing the entire original function as a callback would leave duplicate implementations in place. Branching in `core/` on dashboard names would violate the constitution.

## R2. Placement of shared actions

- **Decision**: Put page-level overlay dismissal and secondary authentication dispatch in `ReportShell` (`core/portal/page.py`). Put visual container lookup in `core/components/visual.py`, input filling in `core/components/input.py`, and KPI reading in `core/components/kpi.py`. Dashboard pages call widget components through their existing composition pattern.
- **Rationale**: Overlay dismissal and secondary authentication affect the whole report. The other three actions operate on individual widgets. This follows the user's requested placement.
- **Alternatives considered**: Putting all five actions in `ReportShell` would mix widget logic into the portal layer. Putting overlay dismissal only in components would not provide the requested page-level location.

## R3. Sharing page-level dismissal with standalone components

- **Decision**: Implement overlay dismissal once as the public static method `ReportShell.dismiss_overlay_for(page, frame_provider=None, *, options=None, target=None)`. The instance method `ReportShell.dismiss_overlay(...)` delegates to it using `self.page` and `self._report_frame`. Standalone `VisualTable` and `Slicer` components lazily import `ReportShell` inside their dismissal methods and call the static method.
- **Rationale**: `ReportShell` may import components, while a module-level import from components back to `ReportShell` would create a cycle. A lazy call-time import lets standalone components use the same implementation without changing their constructors.
- **Alternatives considered**: Duplicating dismissal in components violates the single-implementation requirement. Requiring every component constructor to receive a dismissal callback would change many existing callers.

## R4. Secondary authentication boundary

- **Decision**: Add a class attribute `secondary_auth_handler = None` to `ReportShell`. Its existing `_bypass_secondary_auth` hook calls the handler with `self.page` and `retry_page=self` when configured. The four gated dashboards assign `secondary_auth_handler = staticmethod(bypass_secondary_auth)` and remove their repeated overrides.
- **Rationale**: The constitution requires the ArcGIS flow to remain in `pages/secondary_auth.py`, and `core/` must not import dashboard pages. A class attribute also works for tests that construct pages with `__new__`. Wrapping the function in `staticmethod` prevents Python from binding the page instance as an extra argument.
- **Alternatives considered**: Moving the ArcGIS flow into `core/` violates the constitution. A mixin in `pages/secondary_auth.py` would remove duplication but would place the page-level dispatch outside `ReportShell`.

## R5. Public virtual grid API

- **Decision**: Rename `_scroll` to `scroll_grid` and `_wait_for_paint` to `wait_for_grid_paint` in `core/components/virtual_grid.py`. Update the internal collector and all authorities callers in the same step.
- **Rationale**: Each function keeps one definition, with unchanged arguments, return values, and errors. No other callers of the private names were found.
- **Alternatives considered**: Public aliases retain unnecessary private names. New wrapper functions add indirection without benefit.

## R6. Compatibility and test doubles

- **Decision**: Replace internal calls directly with shared calls. Retain a dashboard wrapper only when tests, external callers, or an existing public interface depend on its name. A retained wrapper only supplies dashboard data and delegates.
- **Rationale**: `tests/unit/test_page_reader_errors.py` replaces `CreditConsumptionPage._dismiss_overlay` with a mock. Update such tests in the same step if the wrapper is removed, preserving their assertions.
- **Alternatives considered**: Keeping every old method as a wrapper preserves more internal names but adds unnecessary indirection.

## R7. Error handling and retries

- **Decision**: Preserve each caller's retry boundaries, timeouts, exception types, and optional-element behavior. Reuse `BasePage.retry_with_backoff`. Do not add an outer retry around a migrated action.
- **Rationale**: Nested retries multiply waiting time. Treating a failed read as an absent optional element would hide failures.
- **Alternatives considered**: Unifying all error handling during this refactor would change existing test results. Any pre-existing failed-read issue found during migration is recorded separately and is not expanded to new paths.

## R8. Baseline and test execution

- **Decision**: Capture a new baseline from the current working tree, including uncommitted changes. Run the main suite and the rescue capabilities suite separately, then merge results by test identifier.
- **Rationale**: The previous baseline recorded a collection error because `tests/sanity/rescue_capabilities_dashboard/conftest.py` defines `pytest_plugins`; that suite can be collected separately. Previous baselines may not match the current working tree.
- **Alternatives considered**: Reusing the incomplete 084 baseline would leave tests without a reliable before-and-after comparison.

## R9. Delivery order

- **Decision**: Deliver one helper per step: public virtual grid API, overlay dismissal, input filling, visual containers, KPI reading, then secondary authentication. Each step includes all callers of that helper and ends with verification.
- **Rationale**: Input filling uses overlay dismissal. KPI reading can reuse visual container lookup. The virtual grid change is small and independent.
- **Alternatives considered**: Migrating one dashboard at a time would spread each helper across several steps and leave duplicate implementations longer.

## R10. Detecting private dependencies

- **Decision**: Add an offline AST-based unit test that scans every module under `pages/`. Track imports from `core`, aliases, re-exports through other local modules, attribute access on imported modules, and constant-string `getattr`, `import_module`, and `__import__` calls.
- **Rationale**: A repeatable check prevents private dependencies from returning.
- **Alternatives considered**: A text search misses multiline imports and aliases. Manual review alone is not repeatable.
