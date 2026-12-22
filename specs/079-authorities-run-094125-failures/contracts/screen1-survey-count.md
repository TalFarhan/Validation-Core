# Contract: Screen 1 survey count

Authorities Screen 1 survey card only. `core/` is not part of the contract.

## Signature

```text
read_screen_1_metrics() -> dict
```

The Screen 1 walk compares `survey_status.filled` and `survey_status.out_of`. The current golden integers are both `18`.

## Read

1. Locate the visible survey card caption `רשויות הזינו את הסקר`.
2. Read the painted digit from SVG `text` / `tspan` on that card.
3. Prefer that painted digit over `aria-label`.
4. Use `aria-label` only when painted text has no digit.
5. Return the digit string. Return `""` only when neither painted text nor the fallback label has a digit.

The reader does not insert `18`. The existing integer compare then still prints the live value against golden `18`.

## Current failure

Run `20261222_094125` failed with `ui='53' golden=18`. The screenshot paints `18` under `רשויות הזינו את הסקר` after `מחוז חיפה` and `נפת גדור`. `_digit_text` currently returns the first number in `aria-label` before painted text.

## Out of scope

- Editing `data/reshuyot/db_sanity.yaml`
- Changing Screen 4 `_survey_filled_count`
- Reversing `_digit_text` for every SVG caller, including status counts and facility measures
- Changing `core/`
