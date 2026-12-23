# Implementation Plan: Marsal Category Row Pair Read

**Branch**: `fix/marael` (implementation did not switch the checkout; spec directory `081-marsal-row-pair-read`) | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/081-marsal-row-pair-read/spec.md`.

## Summary

`שינוע` was read as `10` because the small card pair missed the stacked `tspan` and `_row_text` climbed to a dashboard-sized ancestor. The reader now returns the leftover number when the evaluate root contains the needle and exactly one number, and `_row_text` uses `_ROW_JS` on a one-number host before climbing.

The live suite then exposed a chart pair: `אחר` took `12` from the adjacent `מזון` bar. Adjacent bars sit about 25px apart, so the pair now stays within 18px vertically and uses 2D distance as the tie-break. The passing gate is `result/runs/20261223_131516`.

## Scope

| Path | Change |
|------|--------|
| `pages/marsal/page.py` | EDIT |
| `data/marsel/db_sanity.yaml` | NONE |
| `tests/sanity/marsal_dashboard/yaml_screen.py` | NONE |
| `core/` | NONE |
