# Data Model: Consolidate Generic Power BI Actions

This feature adds no persistent application data. Option objects exist only during a test run.

## Shared action

| Field | Description |
| --- | --- |
| Name | Visual container lookup, overlay dismissal, input filling, KPI reading, or secondary authentication |
| Owner | One module and one public implementation, as defined in [contracts/shared-actions.md](contracts/shared-actions.md) |
| Options | Immutable generic settings that preserve existing variations |
| Callers | Dashboard pages and shared components that use the action |

Validation: exactly one implementation per action; no dashboard names or report-specific labels in `core/`; all cross-module access through public names.

## Dashboard variation

| Field | Description |
| --- | --- |
| Inventory ID | Identifier from [comparison.md](comparison.md), such as `V01` or `I04` |
| Source | Original file, function, and line |
| Behavior | Lookup, interaction order, return value, fallback, retries, and errors |
| Disposition | `migrate`, `reuse existing shared action`, or `retain specialized behavior` |
| Reason | Required when specialized behavior remains |
| Status | `pending`, `migrated`, or `verified` |

Each inventory entry belongs to one action. A delivery step migrates all entries for its action.

State transitions: `pending` → `migrated` → `verified`. If verification fails, the entry returns to `pending` or remains `migrated` until the regression is fixed.

## Private dependency

| Field | Description |
| --- | --- |
| Page | File and line under `pages/` |
| Source module | Module under `core/` that defines the function |
| Function | Private function name |
| Access form | Direct import, alias, re-export, module attribute, or dynamic lookup |
| Replacement | Public function providing the same behavior |

Validation: the final set of private dependencies is empty. Inherited extension points are recorded separately and remain allowed.

## Baseline result

| Field | Description |
| --- | --- |
| Test identifier | Pytest node ID |
| Status | `passed`, `failed`, `error`, `skipped`, or `not run` |
| Source | Result artifact containing the outcome |
| Context | Branch, commit, working-tree state, and environment notes |

The baseline is complete only when every collected test has an executed result. Store it in `baseline.json` and do not overwrite it after migration begins.

## Delivery step

| Field | Description |
| --- | --- |
| Number | Order in the plan |
| Helper | The single helper delivered by the step |
| Dependencies | Earlier steps that must be verified |
| Results | Per-test comparison against the baseline |
| Differences | Test identifier, previous result, new result, explanation, and resolution |

State transitions: `not started` → `in progress` → `verified`. A dependent step starts only after its dependencies are `verified`. A differing result blocks verification until the baseline result is restored.
