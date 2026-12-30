"""Shared constants, text rules, and grid-binding helpers for the Public Inquiries report."""

from __future__ import annotations

from core.errors import ReadError, redact_read_error
from core.text import TextRules, normalize_text


CELL_TEXT = TextRules(quotes=(), collapse_whitespace=False, input="falsy", dedupe_min_length=4)
SPACE_TEXT = TextRules(bidi=(), quotes=(), input="falsy")
QUOTE_TEXT = TextRules(bidi=(), collapse_whitespace=False, trim=False)


def chart_host_matches(
    own_title: str,
    requested_aliases: tuple[str, ...] | list[str],
    body_text: str,
    other_titles: tuple[str, ...] | list[str],
    *,
    text_known: bool,
    geometric: bool,
) -> bool:
    """True when this host is the requested chart.

    A body that also contains another chart title is a parent card. An
    unreadable host is skipped. Titles are compared after whitespace collapse.
    """
    if not text_known:
        return False
    title = normalize_text(own_title, rules=SPACE_TEXT)
    body = normalize_text(body_text, rules=SPACE_TEXT)
    aliases = tuple(
        normalize_text(str(alias), rules=SPACE_TEXT)
        for alias in requested_aliases
        if normalize_text(str(alias), rules=SPACE_TEXT)
    )
    others = tuple(
        collapsed
        for other in other_titles
        if (collapsed := normalize_text(str(other), rules=SPACE_TEXT))
        and len(collapsed) >= 8
        and collapsed not in aliases
    )
    if any(other == title or other in body for other in others):
        return False
    if title and title in aliases:
        return True
    longest = max(aliases, key=len) if aliases else ""
    if longest and longest in body:
        return True
    return bool(not title and geometric)


# Seen by virtual_grid._store as already filled: strip() keeps this, and a later
# non-blank from another paint cannot replace an in-view empty cell.
LOCKED_EMPTY = "\x00"
_HEADER_MARK = "\x00hdr\x1f"


def normalize_cell(raw: str) -> str:
    """Trim one cell. A non-breaking space or a literal ``&nbsp;`` is empty."""
    text = "" if raw is None else str(raw)
    if text == LOCKED_EMPTY:
        return ""
    text = text.replace("\u00a0", " ").replace("&nbsp;", " ").replace("&NBSP;", " ")
    return normalize_text(text, rules=CELL_TEXT)


def content_band(scroll_top: float, row_top: float) -> int:
    """8px band of a row's top inside the scrolled grid."""
    try:
        content_y = float(scroll_top) + float(row_top)
    except (TypeError, ValueError) as read_error:
        raise ReadError(f'PublicInquiriesPage._content_band: parse failed for grid coordinates: '+type(read_error).__name__+': '+redact_read_error(read_error)) from read_error
    return int(content_y / 8.0 + 0.5)


def _column_key(*, query_ref: str, column_index: str, aria_col: str) -> str:
    """Column id from query ref, then column-index, then aria-colindex."""
    query = normalize_text(str(query_ref or ""), rules=CELL_TEXT)
    if query:
        return "q:" + query
    index = normalize_text(str(column_index or ""), rules=CELL_TEXT)
    if index:
        return "i:" + index
    aria = normalize_text(str(aria_col or ""), rules=CELL_TEXT)
    if aria.isdigit() and int(aria) > 0:
        return "a:" + str(int(aria))
    return ""


class RowKeyState:
    """Row ids for one grid walk.

    ``aria-rowindex`` is the id while that index stays on one 8px band, allowing
    one band of jitter. A repeated index on a distant band leaves the first row
    on its original id and keys the new row by content Y.
    """

    def __init__(self) -> None:
        self._bands: dict[str, set[int]] = {}
        self._key_for_band: dict[tuple[str, int], str] = {}

    def row_key(self, aria: str, band: int) -> str:
        ykey = f"y:{int(band)}"
        text = normalize_text(str(aria or ""), rules=CELL_TEXT)
        if text.isdigit():
            text = str(int(text))
        else:
            text = ""
        if not text:
            return ykey
        known = self._bands.setdefault(text, set())
        close = [prev for prev in known if abs(prev - band) <= 1]
        if close:
            prev = min(close, key=lambda item: abs(item - band))
            known.add(band)
            self._key_for_band[(text, band)] = self._key_for_band[(text, prev)]
            return self._key_for_band[(text, prev)]
        if known:
            known.add(band)
            self._key_for_band[(text, band)] = ykey
            return ykey
        known.add(band)
        key = f"a:{text}"
        self._key_for_band[(text, band)] = key
        return key


def header_index_at_x(headers: list[tuple[str, dict]], center_x) -> int | None:
    """Index of the narrowest in-view header whose x-range contains ``center_x``."""
    try:
        x = float(center_x)
    except (TypeError, ValueError) as read_error:
        raise ReadError(f'PublicInquiriesPage._header_index_at_x: parse failed for grid coordinates: '+type(read_error).__name__+': '+redact_read_error(read_error)) from read_error
    best: int | None = None
    best_width: float | None = None
    for index, (key, header) in enumerate(headers):
        if not key:
            continue
        try:
            left = float(header.get("left"))
            right = float(header.get("right"))
        except (TypeError, ValueError) as read_error:
            raise ReadError(f'PublicInquiriesPage._header_index_at_x: parse failed for grid coordinates: '+type(read_error).__name__+': '+redact_read_error(read_error)) from read_error
        if right < left:
            left, right = right, left
        if left - 1 <= x <= right + 1:
            width = right - left
            if best_width is None or width < best_width:
                best = index
                best_width = width
    return best


def _prepared_headers(payload: dict) -> list[tuple[str, dict]]:
    prepared: list[tuple[str, dict]] = []
    for header in payload.get("headers") or []:
        if not isinstance(header, dict):
            continue
        key = _column_key(
            query_ref=str(header.get("queryRef") or ""),
            column_index=str(header.get("columnIndex") or ""),
            aria_col=str(header.get("ariaCol") or ""),
        )
        if not key:
            label = normalize_cell(str(header.get("text") or ""))
            key = f"h:{label}" if label else ""
        prepared.append((key, header))
    return prepared


def _is_painted_header_row(cells: list[dict], headers: list[tuple[str, dict]]) -> bool:
    labels = [
        normalize_cell(str(header.get("text") or ""))
        for _, header in headers
    ]
    labels = [label for label in labels if label]
    texts = [normalize_cell(str(cell.get("text") or "")) for cell in cells]
    texts = [text for text in texts if text]
    return bool(labels) and texts == labels


def bind_viewport(payload: dict, state: RowKeyState) -> list[dict[str, str]]:
    """Place one viewport on row and column ids. An in-view hole stays locked empty."""
    if not isinstance(payload, dict):
        return []
    try:
        scroll_top = float(payload.get("scrollTop") or 0)
    except (TypeError, ValueError) as read_error:
        raise ReadError(f'PublicInquiriesPage._bind_viewport: parse failed for grid coordinates: '+type(read_error).__name__+': '+redact_read_error(read_error)) from read_error
    headers = _prepared_headers(payload)
    found: list[dict[str, str]] = []
    for raw_row in payload.get("rows") or []:
        if not isinstance(raw_row, dict):
            continue
        cells = [cell for cell in (raw_row.get("cells") or []) if isinstance(cell, dict)]
        if _is_painted_header_row(cells, headers):
            continue
        try:
            top = float(raw_row.get("top") or 0)
        except (TypeError, ValueError) as read_error:
            raise ReadError(f'PublicInquiriesPage._bind_viewport: parse failed for grid coordinates: '+type(read_error).__name__+': '+redact_read_error(read_error)) from read_error
        row_key = state.row_key(str(raw_row.get("ariaRow") or ""), content_band(scroll_top, top))
        item: dict[str, str] = {"\x00row": row_key}
        for cell in cells:
            own = _column_key(
                query_ref=str(cell.get("queryRef") or ""),
                column_index=str(cell.get("columnIndex") or ""),
                aria_col=str(cell.get("ariaCol") or ""),
            )
            at_x = header_index_at_x(headers, cell.get("centerX"))
            if own:
                col = own
            elif at_x is not None and headers[at_x][0]:
                col = headers[at_x][0]
            else:
                continue
            text = normalize_cell(str(cell.get("text") or ""))
            stored = text if text else LOCKED_EMPTY
            current = item.get(col)
            if current is None or (current == LOCKED_EMPTY and stored != LOCKED_EMPTY):
                item[col] = stored
            label = ""
            for key, header in headers:
                if key == col:
                    label = normalize_cell(str(header.get("text") or ""))
                    break
            if not label and at_x is not None and not own:
                label = normalize_cell(str(headers[at_x][1].get("text") or ""))
            if label:
                item.setdefault(f"{_HEADER_MARK}{col}", label)
        for key, header in headers:
            if not key:
                continue
            label = normalize_cell(str(header.get("text") or ""))
            if label:
                item.setdefault(f"{_HEADER_MARK}{key}", label)
            item.setdefault(key, LOCKED_EMPTY)
        if any(
            not str(key).startswith("\x00") and value != LOCKED_EMPTY
            for key, value in item.items()
        ):
            found.append(item)
    return found


def project_bound_row(row: dict) -> dict[str, str]:
    """Header labels. A locked empty cell is ``''``."""
    labels: dict[str, str] = {}
    for key, value in row.items():
        name = str(key)
        if name.startswith(_HEADER_MARK):
            labels[name[len(_HEADER_MARK) :]] = normalize_cell(str(value))
    item: dict[str, str] = {}
    for key, value in row.items():
        name = str(key)
        if name.startswith("\x00"):
            continue
        label = labels.get(name) or name
        text = "" if value == LOCKED_EMPTY else normalize_cell(str(value))
        if label in item:
            label = f"{label}\x00{name}"
        item[label] = text
    return item


def match_header_field(
    header: str, header_map: dict[str, tuple[str, ...]]
) -> str | None:
    text = normalize_text(header, rules=CELL_TEXT)
    if not text:
        return None
    for field, aliases in header_map.items():
        if text in aliases:
            return field
    best = None
    best_len = 0
    for field, aliases in header_map.items():
        for alias in aliases:
            if len(alias) >= 4 and alias in text and len(alias) > best_len:
                best = field
                best_len = len(alias)
    return best


def map_bound_rows(
    rows: list[dict[str, str]],
    header_map: dict[str, tuple[str, ...]],
) -> list[dict]:
    """Map header labels onto fields. An empty cell stays empty. The full tuple dedupes."""
    seen: set[tuple[str, ...]] = set()
    ordered: list[dict] = []
    fields = tuple(header_map)
    for row in rows:
        data = [
            (str(key), value)
            for key, value in row.items()
            if not str(key).startswith("\x00")
        ]
        values = [
            "" if value == LOCKED_EMPTY else normalize_cell(str(value))
            for _, value in data
        ]
        first = values[0] if values else ""
        if first.startswith('סה"כ') or first.startswith("סה״כ"):
            continue
        item = {field: "" for field in fields}
        bound: set[str] = set()
        for header, cell in data:
            key = normalize_text(str(header).split("\x00", 1)[0], rules=CELL_TEXT)
            field = match_header_field(key, header_map)
            if field and field not in bound:
                item[field] = "" if cell == LOCKED_EMPTY else normalize_cell(str(cell))
                bound.add(field)
        if not any(item.values()):
            continue
        identity = tuple(item[field] for field in fields)
        if identity in seen:
            continue
        seen.add(identity)
        ordered.append(item)
    return ordered
