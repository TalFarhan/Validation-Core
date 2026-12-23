# Contract: Screen 4 survey count

Authorities Screen 4 summary only. `core/` is not part of the contract.

## Signature

```text
read_screen_4_metrics(block: dict) -> dict
```

The Screen 4 golden walk reads `summary.רשויות_הזינו_את_הסקר`. The current golden integer is `1`. The companion golden integer `רשויות_מתוך` is `259`.

## Read

1. Locate the visible caption `רשויות הזינו את הסקר`.
2. Read the painted authority count for that card.
3. Accept a pure number beside the caption.
4. Accept the leading number on a line such as `1 רשויות מתוך 259`.
5. When visual `inner_text` has no digit, read SVG `text` / `tspan`, including `text.value`, on that card.
6. Return the digit string. Return `""` only when the card has no painted digit.

The reader does not insert `1` for a miss. The existing integer compare then still prints `ui='' golden=1`.

## Walk order

The golden summary walk compares `רשויות_הזינו_את_הסקר` first. After that value is `1`, `רשויות_מתוך` can be compared to `259`.

## Evidence

Run `20261220_084406` failed with `ui='' golden=1`. The screenshot showed `1 רשויות מתוך 259` under `רשויות הזינו את הסקר`.

## Out of scope

- Changing `_measure_text` for every table and summary on the page
- Editing `data/reshuyot/db_sanity.yaml`
- Screen 1 `_digit_text` callers, except as a pattern this card may reuse locally
