# Contract: Page Reader Errors and Retries

## Successful reads

Public page-object methods retain their names, arguments, and successful return values. Tests continue to use the same assertions and reference data.

## Failed reads

A required read that cannot locate, retrieve, or parse its data raises an explicit failure. The message contains:

```text
<page object>.<reader>: <step> failed for <target>: <error type>: <original message>
```

Use `raise AssertionError(...) from exc` for an immediate failure. For exhausted retries, use the existing `LoadTimeoutError`, whose description carries the same context and whose `__cause__` is the original error.

Callers must propagate these failures. They must not return fallback data, omit the affected assertion, or call `pytest.skip` because of the failure.

## Exception selection

| Operation | Caught exception | Result |
| --- | --- | --- |
| Wait for visibility or another timed state | `playwright.sync_api.TimeoutError` | Retry through `BasePage.retry_with_backoff`, then fail |
| Browser read or evaluation | `playwright.sync_api.Error` | Retry if repeatable and the page is open; otherwise fail |
| Direct Playwright `expect()` check | `AssertionError`, limited to that check | Retry or raise a contextual failure |
| Parse retrieved data | Relevant `ValueError`, `TypeError`, or `KeyError` | Fail immediately with context |
| Closed page or browser | Playwright error plus `page.is_closed()` | Fail immediately with context |
| Unexpected programming error | Not caught by the reader | Propagate |

## Retry interface

Existing interface in `core/base_page.py`:

```python
def retry_with_backoff(
    self,
    attempt: Callable[[int], T],
    *,
    description: str,
    timeout_ms: int | None = None,
    recover: Callable[[], None] | None = None,
) -> T
```

Add the optional keyword-only argument:

```python
retry_on: tuple[type[Exception], ...] | None = None
```

- `None` preserves the behavior of existing callers during migration.
- Migrated readers pass the specific exceptions they retry.
- The callback receives the current step's timeout in milliseconds.
- A successful result, including an empty or false value, is returned immediately.
- Exhaustion raises `LoadTimeoutError` chained to the last error.
- An inner `LoadTimeoutError` is not retried by an outer boundary.

Example for a selected-filter read:

```python
def read_label(step_ms: int) -> str:
    return _plain(control.inner_text(timeout=min(step_ms, 2000)))

shown = self.retry_with_backoff(
    read_label,
    description=f"{type(self).__name__}._current_filter_labels: read selected labels for {slicer_id!r}",
    timeout_ms=self.timeout,
    retry_on=(PlaywrightError,),
)
```

## Shared components

`Chart`, `Slicer`, `VisualTable`, and affected helper functions accept an optional keyword-only `retry_page: BasePage | None = None`. Domain pages pass themselves. Existing callers remain valid through the lazy `BasePage` fallback described in [research.md](../research.md). Shared core code uses generic descriptions and caller-supplied targets.

## Optional UI

- Confirm absence with a successful presence check.
- Document the optional element and why its absence is allowed beside the reader.
- If the element exists and its content is required, a failed content read fails the test.
- A closed browser is never interpreted as optional absence.

## Cleanup

- Catch only expected browser errors for browser cleanup, and expected file errors for file cleanup.
- Preserve the primary exception if cleanup also fails; attach cleanup details with `add_note()`.
- If cleanup is required to restore the report and fails after a successful read, raise a contextual failure.
- Diagnostic collection for an already failing test may omit supplementary details without changing the failure.
