"""Offline binding tests for the Hasbara grid reader. No browser."""

from core.components.virtual_grid import store_grid_rows
from pages.public_inquiries.page import (
    PublicInquiriesPage,
    LOCKED_EMPTY,
    RowKeyState,
    bind_viewport,
    map_bound_rows,
    normalize_cell,
    project_bound_row,
)
from reports.test_run_report import validation_step

_INVESTIGATION = PublicInquiriesPage.INVESTIGATION_HEADERS
_FEEDBACK = PublicInquiriesPage.FEEDBACK_HEADERS


def _headers() -> list[dict]:
    return [
        {"text": "מזהה פנייה", "queryRef": "", "columnIndex": "", "ariaCol": "1", "left": 0, "right": 80},
        {"text": "שם מטפל", "queryRef": "", "columnIndex": "", "ariaCol": "2", "left": 80, "right": 160},
        {"text": "נושא", "queryRef": "", "columnIndex": "", "ariaCol": "3", "left": 160, "right": 280},
        {"text": "מזהה שיחה", "queryRef": "", "columnIndex": "", "ariaCol": "4", "left": 280, "right": 360},
    ]


def _cell(text: str, aria: str, center_x: float, **extra) -> dict:
    return {
        "text": text,
        "queryRef": extra.get("query_ref", ""),
        "columnIndex": extra.get("column_index", ""),
        "ariaCol": aria,
        "centerX": center_x,
    }


def _viewport(headers: list[dict], rows: list[dict], scroll_top: float = 0) -> dict:
    return {"scrollTop": scroll_top, "headers": headers, "rows": rows}


def _row(aria: str, top: float, cells: list[dict]) -> dict:
    return {"ariaRow": aria, "top": top, "cells": cells}


def _merge(passes: list[list[dict]]) -> list[dict]:
    found: dict[str, dict[str, str]] = {}
    for rows in passes:
        store_grid_rows(found, rows, lambda row: row["\x00row"])
    return [project_bound_row(row) for row in found.values()]


def test_store_keeps_sentinel_and_treats_nbsp_as_blank():
    """Objective: Confirm virtual_grid._store fill rule for empty cells.

Preconditions / Active Filters: None

Test Steps:
1. Merge a non-breaking-space cell with a later value.
2. Merge a locked-empty sentinel with a later value.

Expected Result: The non-breaking space is replaced. The sentinel stays locked.
"""
    with validation_step("The non-breaking space is replaced. The sentinel stays locked."):
        blank: dict[str, dict[str, str]] = {}
        store_grid_rows(blank, [{"\x00row": "y:1", "agent": "\u00a0"}], lambda row: row["\x00row"])
        store_grid_rows(blank, [{"\x00row": "y:1", "agent": "Admin"}], lambda row: row["\x00row"])
        assert blank["y:1"]["agent"] == "Admin"

        locked: dict[str, dict[str, str]] = {}
        store_grid_rows(locked, [{"\x00row": "y:1", "agent": LOCKED_EMPTY}], lambda row: row["\x00row"])
        store_grid_rows(locked, [{"\x00row": "y:1", "agent": "Admin"}], lambda row: row["\x00row"])
        assert locked["y:1"]["agent"] == LOCKED_EMPTY


def test_nbsp_and_entity_stay_in_agent_column():
    """Objective: An empty agent cell stays on its own column.

Preconditions / Active Filters: None

Test Steps:
1. Bind a row whose agent cell is a non-breaking space.
2. Bind a row whose agent cell is the literal entity.

Expected Result: agent_name is empty and the topic stays on נושא.
"""
    with validation_step("agent_name is empty and the topic stays on נושא."):
        assert normalize_cell("\u00a0") == ""
        assert normalize_cell("&nbsp;") == ""
        assert normalize_cell("Admin\u00a0") == "Admin"
        headers = _headers()
        for agent in ("\u00a0", "&nbsp;"):
            payload = _viewport(headers, [
                _row("8", 80, [
                    _cell("124472", "1", 40),
                    _cell(agent, "2", 120),
                    _cell("ערכות מגן", "3", 200),
                    _cell("164403", "4", 320),
                ]),
            ])
            mapped = map_bound_rows(_merge([bind_viewport(payload, RowKeyState())]), _INVESTIGATION)
            assert len(mapped) == 1
            assert mapped[0]["request_id"] == "124472"
            assert mapped[0]["agent_name"] == ""
            assert mapped[0]["topic"] == "ערכות מגן"
            assert mapped[0]["chat_id"] == "164403"


def test_missing_middle_cell_does_not_shift_columns():
    """Objective: A missing in-view cell leaves that column empty.

Preconditions / Active Filters: None

Test Steps:
1. Bind a row that has no node for the agent column.
2. Place the topic by header x-range, with no aria-colindex.

Expected Result: agent_name is empty and topic keeps the topic text.
"""
    with validation_step("agent_name is empty and topic keeps the topic text."):
        headers = _headers()
        payload = _viewport(headers, [
            _row("8", 80, [
                _cell("124472", "", 40),
                _cell("ערכות מגן", "", 200),
                _cell("164403", "4", 320),
            ]),
        ])
        mapped = map_bound_rows(_merge([bind_viewport(payload, RowKeyState())]), _INVESTIGATION)
        assert mapped[0]["request_id"] == "124472"
        assert mapped[0]["agent_name"] == ""
        assert mapped[0]["topic"] == "ערכות מגן"
        assert mapped[0]["chat_id"] == "164403"


def test_shared_chat_id_and_reused_aria_stay_separate_rows():
    """Objective: 124472 and 124473 do not borrow each other's cells.

Preconditions / Active Filters: None

Test Steps:
1. Bind both rows with chat id 164403 and the same aria-rowindex on distant bands.
2. Offer Admin to the empty agent cell on a later pass.

Expected Result: Each request keeps its own agent_name and topic.
"""
    with validation_step("Each request keeps its own agent_name and topic."):
        headers = _headers()
        state = RowKeyState()
        first = bind_viewport(_viewport(headers, [
            _row("3", 80, [
                _cell("124472", "1", 40),
                _cell("\u00a0", "2", 120),
                _cell("ערכות מגן", "3", 200),
                _cell("164403", "4", 320),
            ]),
        ]), state)
        second = bind_viewport(_viewport(headers, [
            _row("3", 400, [
                _cell("124473", "1", 40),
                _cell("Admin", "2", 120),
                _cell("אחר", "3", 200),
                _cell("164403", "4", 320),
            ]),
        ]), state)
        later = bind_viewport(_viewport(headers, [
            _row("3", 80, [
                _cell("Admin", "2", 120),
            ]),
        ]), state)
        mapped = map_bound_rows(_merge([first, second, later]), _INVESTIGATION)
        by_id = {row["request_id"]: row for row in mapped}
        assert set(by_id) == {"124472", "124473"}
        assert by_id["124472"]["agent_name"] == ""
        assert by_id["124472"]["topic"] == "ערכות מגן"
        assert by_id["124472"]["chat_id"] == "164403"
        assert by_id["124473"]["agent_name"] == "Admin"
        assert by_id["124473"]["topic"] == "אחר"
        assert by_id["124473"]["chat_id"] == "164403"


def test_later_pass_fills_unseen_column_and_keeps_locked_empty():
    """Objective: Horizontal scroll fills a new column and leaves a locked empty.

Preconditions / Active Filters: None

Test Steps:
1. Read request and an empty agent cell.
2. Read the same band again with the topic column in view.

Expected Result: topic is filled and agent_name stays empty.
"""
    with validation_step("topic is filled and agent_name stays empty."):
        state = RowKeyState()
        opening = _headers()[:2]
        first = bind_viewport(_viewport(opening, [
            _row("5", 80, [
                _cell("124472", "1", 40),
                _cell("&nbsp;", "2", 120),
            ]),
        ]), state)
        second = bind_viewport(_viewport(_headers(), [
            _row("5", 81, [
                _cell("ערכות מגן", "3", 200),
            ]),
        ]), state)
        mapped = map_bound_rows(_merge([first, second]), _INVESTIGATION)
        assert len(mapped) == 1
        assert mapped[0]["request_id"] == "124472"
        assert mapped[0]["agent_name"] == ""
        assert mapped[0]["topic"] == "ערכות מגן"


def test_repeated_feedback_request_id_stays_two_rows():
    """Objective: Screen 4 rows that share 124386 stay distinct.

Preconditions / Active Filters: None

Test Steps:
1. Bind two feedback rows with the same request id, reused aria-rowindex, and different phones.

Expected Result: Both phone numbers are present and agent_name is empty on each.
"""
    with validation_step("Both phone numbers are present and agent_name is empty on each."):
        headers = [
            {"text": "מזהה פנייה", "queryRef": "", "columnIndex": "", "ariaCol": "1", "left": 0, "right": 80},
            {"text": "שם מטפל", "queryRef": "", "columnIndex": "", "ariaCol": "2", "left": 80, "right": 160},
            {"text": "מספר טלפון", "queryRef": "", "columnIndex": "", "ariaCol": "3", "left": 160, "right": 260},
        ]
        state = RowKeyState()
        rows = []
        for top, phone in ((70, "054364285"), (360, "0505383736")):
            rows.append(bind_viewport(_viewport(headers, [
                _row("2", top, [
                    _cell("124386", "1", 40),
                    _cell("\u00a0", "2", 120),
                    _cell(phone, "3", 200),
                ]),
            ]), state))
        mapped = map_bound_rows(_merge(rows), _FEEDBACK)
        phones = sorted(row["phone_number"] for row in mapped)
        assert phones == ["0505383736", "054364285"]
        assert all(row["request_id"] == "124386" and row["agent_name"] == "" for row in mapped)


def test_column_attribute_priority_beats_sibling_position():
    """Objective: query ref, column-index, and aria-colindex beat DOM order.

Preconditions / Active Filters: None

Test Steps:
1. Bind one cell whose query ref names the agent column while its aria-colindex says topic.

Expected Result: The text lands on agent_name.
"""
    with validation_step("The text lands on agent_name."):
        headers = _headers()
        headers[1] = {
            "text": "שם מטפל",
            "queryRef": "AgentName",
            "columnIndex": "2",
            "ariaCol": "2",
            "left": 80,
            "right": 160,
        }
        payload = _viewport(headers, [
            _row("", 90, [
                _cell("124472", "1", 40),
                _cell(
                    "Admin",
                    "3",
                    200,
                    query_ref="AgentName",
                    column_index="9",
                ),
            ]),
        ])
        mapped = map_bound_rows(_merge([bind_viewport(payload, RowKeyState())]), _INVESTIGATION)
        assert mapped[0]["agent_name"] == "Admin"
        assert mapped[0]["topic"] == ""
