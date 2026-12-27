# Contract: Shared Power BI Actions

These are internal Python interfaces between dashboard pages and shared code. All option objects are frozen dataclasses. Their names and values describe generic behavior and never identify a dashboard. Defaults preserve the behavior of existing shared callers.

## Common rules

- Pages import only public names from `core/`. Import component functions from their defining modules, for example `core.components.visual`, consistent with existing pages.
- `core/` does not import `pages/`.
- Resolve frames lazily through a provider when the original action resolved the frame conditionally.
- Callbacks supply only dashboard-specific anchors, predicates, or surrounding operations. The shared action owns the generic sequence.
- Preserve return values and types, including `None`, zero, empty strings, and dashboard-owned sentinels.
- Preserve existing retry boundaries. Diagnostic context passed by a caller must exclude secrets.
- Existing public methods on `KPI`, `Chart`, `Slicer`, and `VisualTable` keep their current contracts.

## 1. Visual containers — `core/components/visual.py`

```python
def find_visual_container(
    root: FrameLocator | Locator | None,
    title: str | None = None,
    *,
    anchor: Locator | None = None,
    options: VisualContainerOptions | None = None,
    retry_page: BasePage | None = None,
) -> Locator | None: ...
```

`VisualContainerOptions` contains:

- `lookup`: ordered generic title-search strategies: exact visible text, substring visible text, regex text, named group, or named button.
- `selection`: ordered ancestors, ancestor walk, smallest candidate, or marked DOM ancestor.
- `ancestor_paths`: ordered XPath expressions. Define reusable generic paths once in this module.
- `max_depth`, `max_candidates`, minimum and maximum dimensions, and plot dimensions.
- `include_anchor`, `require_digit`, required and blocked phrases, and excluded titles.
- `accept`: optional narrow predicate for dashboard-specific conditions, such as paintability.
- `filter_anchor`: optional callback used to exclude tooltips.
- `marker_attribute`: attribute supplied by the caller for marked DOM ancestors.
- `retry`: whether the original probes used retries, with the original timeout for bounding-box reads.
- `missing`: return `None`, return the anchor, or raise `AssertionError` with caller-supplied context.

Callers may supply either a title or an already resolved anchor. Dashboard-specific anchor resolution and final fallbacks remain with the caller. `Chart._container` delegates to this function while retaining its scoped search and named-group fallback.

## 2. Overlay dismissal — `core/portal/page.py`

```python
class ReportShell(BasePage):
    def dismiss_overlay(
        self,
        *,
        options: OverlayOptions | None = None,
        target: Locator | None = None,
    ) -> None: ...

    @staticmethod
    def dismiss_overlay_for(
        page: Page,
        frame_provider: Callable[[], FrameLocator] | None = None,
        *,
        options: OverlayOptions | None = None,
        target: Locator | None = None,
    ) -> None: ...
```

`OverlayOptions` lives in `core/portal/page.py` and contains:

- `escape_count`: number of Escape presses; zero for backdrop-only dismissal.
- `escape_wait_ms`: wait after each successful Escape.
- `click_backdrop`: whether to click `.cdk-overlay-backdrop-showing` in the supplied frame.
- `cleanup_errors`: propagate errors or pass them to `handle_cleanup_error`.
- `diagnostic`: caller context for cleanup errors.

The default dismisses only an existing backdrop. `target`, when supplied, receives Escape instead of the page. If an Escape cleanup handler returns, stop any remaining Escape presses. If `click_backdrop` is enabled, still perform the backdrop step independently, as credit consumption does today.

`VisualTable` and `Slicer` use a lazy import of `ReportShell` at call time.

## 3. Input filling — `core/components/input.py`

```python
def fill_input(
    page: Page,
    target: Locator | Callable[[], Locator | None] | tuple[float, float],
    value: str,
    *,
    options: InputOptions | None = None,
    retry_page: BasePage | None = None,
) -> bool: ...
```

`InputOptions` contains:

- `entry`: direct fill, keyboard replacement, or clear followed by sequential typing.
- `typing_delay_ms`, `click` mode (`none`, `normal`, `force`), and `force_fill`.
- `timeout_ms`, `require_visible`, and `skip_if_hidden`.
- `commit`: ordered sequence of `Enter`, `Tab`, and `Escape`; empty means no key.
- `commit_timeout_ms`.
- `before` and `after`: callbacks for overlay dismissal, settling, or resolving a replaced field.
- `skip_if_current`: optional predicate preserving Marsal's already-displayed check.
- `attempts` and recovery settings for Hosen's replaced textbox.
- `missing`: return `False` or raise the caller's specified error.
- `error_context`: optional conversion of interaction errors to `ReadError`.

Add one public lookup function in the same module:

```python
def find_input(
    frame: FrameLocator | Locator,
    labels: Sequence[str],
    *,
    exact: bool = False,
) -> Locator: ...
```

This function only locates an input by accessible-label prefixes or exact labels; it does not implement another filling action.

Coordinate targets are absolute page coordinates. Authorities continues to calculate the frame offset before calling the shared action. The return value is `True` when the action completes and `False` only for an explicitly configured optional absence. Existing callers that return `None` ignore this value.

## 4. KPI reading — `core/components/kpi.py`

Keep `KPI.card`, `read_text`, `value`, `number`, and `scale` unchanged for existing callers. Add:

```python
def read(
    self,
    title: str | None = None,
    *,
    container: Locator | None = None,
    scope: str | None = None,
    options: KPIReadOptions | None = None,
) -> Any: ...
```

`KPIReadOptions` contains:

- `source`: standard card, supplied container, grouped visual text, matching button, visible text with image fallback, SVG grade with snapshot fallback, or gauge image.
- `output`: raw text, normalized text, integer, number, percentage string, text line, gauge scale, or card record.
- `visual_title`, excluded titles, and optional narrow callbacks for dashboard-specific text extraction.
- `retry_page` and the original retry conditions.
- `missing`: return `None`, return an empty string, or raise.

Add public module-level functions to `core/components/kpi.py` for callers that do not have a `KPI` instance:

```python
def read_kpi_locator(locator: Locator, *, output: str = "integer") -> Any: ...
```

`BasePage._read_kpi_value` lazily imports this function and retains its strict integer conversion. Existing extraction functions remain the only implementations of their parsing rules; route duplicate generic extraction through them.

Dashboard pages retain metric dictionaries, business labels, trend interpretation, and logging. Marsal maps a missing shared result back to its own omission sentinel.

## 5. Secondary authentication — `core/portal/page.py`

```python
class ReportShell(BasePage):
    secondary_auth_handler = None

    def _bypass_secondary_auth(self) -> None:
        handler = self.secondary_auth_handler
        if handler is not None:
            handler(self.page, retry_page=self)
```

The four gated pages set:

```python
secondary_auth_handler = staticmethod(bypass_secondary_auth)
```

The handler signature is `(page: Page, *, retry_page: BasePage | None = None) -> None`. Navigation continues to call the hook at the same point. The default remains a no-op. Existing overrides remain possible for compatibility, but the four current overrides are removed.

## 6. Virtual grid — `core/components/virtual_grid.py`

```python
def scroll_grid(grid: Locator, mode: str) -> bool: ...
def wait_for_grid_paint(grid: Locator) -> None: ...
```

- `scroll_grid` supports the existing modes: `top`, `x-start`, `x`, and vertical downward movement for other values, including `page` and `down`. It returns whether scrolling occurred.
- `wait_for_grid_paint` waits for two animation frames.
- Both raise `ReadError` with the existing message and cause when Playwright fails.
- `collect_virtualized_rows` and `pages/authorities_status/page.py` use these public functions.
- Remove the old private definitions after updating all callers.
