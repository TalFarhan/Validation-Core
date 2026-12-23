# Feature Specification: Marsal Category Row Pair Read

**Feature Branch**: `fix/marael` (spec directory `081-marsal-row-pair-read`)

**Created**: 2026-12-23

**Status**: Implemented

**Input**: Fix the UI extraction bug in `pages/marsal/page.py` causing `dashboard.top_kpis[resource_categories_summary].items[category=שינוע].value: ui='10' golden=0`. Do not modify `data/marsel/db_sanity.yaml` or `yaml_screen.py`.

## User Scenarios

### User Story 1 - שינוע reads the painted 0 (Priority: P1)

The `שינוע` card reads `0`. The dark card `סה"כ שת"פ ארגונים` stays `10`.

### User Story 2 - All six category cards keep their painted values (Priority: P1)

`שינוע`, `מזון`, `רפואי`, `כ"א`, `אמצעים`, and `אחר` read `0`, `5`, `0`, `0`, `0`, `0`.

### User Story 3 - Other Marsal rows stay correct (Priority: P2)

Chart rows, including `resources_by_category` `אחר` = `0` and `מזון` = `12`, still match the golden file.

## Success

`pytest tests/sanity/marsal_dashboard/ -m sanity -v` passes. Product diff is `pages/marsal/page.py`.
