# Data Model: Explicit Failures in Page Object Readers

## Inventory entry

| Field | Description |
| --- | --- |
| ID | Stable identifier, `E001`–`E833`; `B001`–`B009` for the browser-session appendix |
| File and line | Original location of the handler |
| Function | Enclosing function or nested function |
| Classification | `feeds an assertion`, `optional UI`, or `cleanup` |
| Current handler | Behavior before the change |
| Rationale | Why the classification applies |
| Planned action | Retry, fail, tolerate documented absence, retain cleanup, or preserve an existing failure |

The inventory is a planning record. During implementation, each entry is reconciled with the current source. Any newly discovered handler is added before that file is completed.

## Page read result

A successful read returns the existing value and type, including `0`, `False`, empty text, or an empty collection when that is what the source contains. No new persisted data is introduced.

Validation:
- An empty collection is valid only after a complete successful read or a documented optional absence.
- A failed item invalidates the collection; partial data is not returned as complete.
- Retrying a collection starts with fresh accumulated state.

## Read failure

| Field | Description |
| --- | --- |
| Report context | Page-object class or report context, supplied by the domain page when available |
| Reader and step | Function name and operation, such as reading selected filter labels |
| Target | Logical field name, visual title, or locator description |
| Cause | Original exception, retained through exception chaining |
| Retry details | Attempted time budgets, when retries were used |

Messages exclude credentials, tokens, cookies, and unnecessary page content. An existing contextual failure keeps its original context when propagated.

## Optional condition

Records the optional element, the observable condition that means it is absent, the allowed result, and the reason. This documentation lives beside the reader.

## Test result comparison and finding

| Field | Description |
| --- | --- |
| Test ID | Full pytest node identifier |
| Delivery step | Increment in which the result changed |
| Before / after | `passed`, `failed`, `error`, `skipped`, or `not run` |
| Failure context | Reader, target, and original error |
| Classification | Newly exposed read failure, implementation regression, pre-existing failure, or environment issue |
| Evidence | Paths to the run report, screenshot, and trace |
| Status | Open or resolved; newly failing tests remain open until separately fixed |

## State transitions

```text
Read started
  -> successful value ----------------------> return existing value
  -> confirmed absence of optional UI ------> return documented optional result
  -> transient browser error ---------------> BasePage.retry_with_backoff
       -> later attempt succeeds -----------> return complete value
       -> attempts exhausted ---------------> contextual test failure
  -> parsing error / closed browser --------> contextual test failure
  -> unexpected programming error ----------> propagate failure
```

Cleanup runs after success or failure and preserves the primary failure. A contextual failure remains a test failure through every helper and caller.
