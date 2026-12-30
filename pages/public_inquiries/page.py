"""Public Inquiries (Hasbara) report.

Layer 0 portal steps stay on ReportShell. Tab labels, slicer names, chart
titles, and grid headers live on this page.
"""

from __future__ import annotations

import re
import time

from playwright.sync_api import Error, FrameLocator, Locator, Page, expect
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from config.settings import settings
from core.components.kpi import KPI
from core.components.slicer import Slicer, SlicerDefinition
from core.components.virtual_grid import collect_virtualized_rows
from core.components.visual import displayed_title_text
from core.components.visual_table import VisualTable
from core.portal.page import ReportShell
from playwright.sync_api import Error as PlaywrightError
from core.errors import LoadTimeoutError, ReadError, redact_read_error, handle_cleanup_error
from core.portal.page import OverlayOptions
from core.components.input import InputOptions, fill_input, find_input
from core.components.visual import TITLED_VISUAL_CONTAINERS, VISUAL_HOST_ANCESTORS, VisualContainerOptions, find_visual_container
from core.components.kpi import KPIReadOptions
from core.text import TextRules, normalize_text, render_bidi_patterns

CELL_TEXT = TextRules(quotes=(), collapse_whitespace=False, input="falsy", dedupe_min_length=4)
SPACE_TEXT = TextRules(bidi=(), quotes=(), input="falsy")
QUOTE_TEXT = TextRules(bidi=(), collapse_whitespace=False, trim=False)
_DATE_RANGE = re.compile(r"(\d{2}/\d{2}/\d{4})\s*-\s*(\d{2}/\d{2}/\d{4})")
_DURATION = re.compile(r"\d{2}:\d{2}:\d{2}:\d{2}")
_HOUR_LABEL = re.compile(r"\d{1,2}:\d{2}")
_SHOW_TABLE_PATTERN = re.compile(r"הצג\s*כ?\s*טבלה|Show as a table", re.IGNORECASE)
_BACK_TO_REPORT_PATTERN = re.compile(r"חזרה\s*לדוח|Back to report")
_GRID_DATA_JS = render_bidi_patterns("""
(el) => {
  const textOf = (node) => (node.innerText || "")
    .replace(/[{{bidi:standard}}]/g, "")
    .replace(/\\s+/g, " ")
    .trim();
  const headers = el.querySelectorAll("[role='columnheader']").length;
  const scopes = [];
  const mid = el.querySelector(".mid-viewport");
  if (mid) scopes.push(mid);
  scopes.push(el);
  for (const scope of scopes) {
    for (const cell of scope.querySelectorAll("[role='gridcell'], [role='cell'], td")) {
      if (textOf(cell)) return {headers, data: true};
    }
    if (scope === mid) {
      for (const wrap of scope.querySelectorAll(".pivotTableCellWrap")) {
        if (textOf(wrap)) return {headers, data: true};
      }
    }
  }
  for (const row of el.querySelectorAll("[role='row']")) {
    if (row.querySelector("[role='columnheader']")) continue;
    if (textOf(row)) return {headers, data: true};
  }
  return {headers, data: false};
}
""")
_GRID_PAINT_JS = render_bidi_patterns("""
(el) => {
  const textOf = (node) => (node.innerText || "")
    .replace(/[{{bidi:standard}}]/g, "")
    .replace(/\\s+/g, " ")
    .trim();
  const mid = el.querySelector(".mid-viewport");
  const scopes = mid ? [mid, el] : [el];
  for (const scope of scopes) {
    for (const cell of scope.querySelectorAll("[role='gridcell'], [role='cell'], td")) {
      if (textOf(cell)) return true;
    }
    if (scope === mid) {
      for (const wrap of scope.querySelectorAll(".pivotTableCellWrap")) {
        if (textOf(wrap)) return true;
      }
    }
  }
  for (const row of el.querySelectorAll("[role='row']")) {
    if (row.querySelector("[role='columnheader']")) continue;
    if (textOf(row)) return true;
  }
  return false;
}
""")
_GRID_CELLS_JS = """
(el) => {
  const rawText = (node) => ((node.innerText || node.textContent || "").split("\\n")[0]);
  const attr = (node, name) => node.getAttribute(name) || "";
  const colAttr = (node) => attr(node, "column-index") || attr(node, "data-col-index");
  const visible = (node) => {
    const style = window.getComputedStyle(node);
    if (style.display === "none" || style.visibility === "hidden") return false;
    const rect = node.getBoundingClientRect();
    return rect.width >= 2 && rect.height >= 2;
  };
  const box = (node) => {
    const rect = node.getBoundingClientRect();
    return {left: rect.left, right: rect.right, top: rect.top, width: rect.width, height: rect.height};
  };
  const intersects = (rect, view) => (
    rect.right > view.left + 1 && rect.left < view.right - 1
    && (rect.top + rect.height) > view.top + 1 && rect.top < (view.top + view.height) - 1
  );
  const view = box(el);
  const extraY = (node) => node.scrollHeight - node.clientHeight;
  const scrollsY = (node) => {
    const value = window.getComputedStyle(node).overflowY;
    return value === "auto" || value === "scroll" || value === "overlay";
  };
  const family = [];
  const push = (node) => { if (node && family.indexOf(node) === -1) family.push(node); };
  const host = el.parentElement || el;
  push(host);
  host.querySelectorAll("*").forEach(push);
  let scroller = null;
  let room = 0;
  for (const node of family) {
    const gap = extraY(node);
    if (gap > 1 && scrollsY(node) && gap > room) {
      scroller = node;
      room = gap;
    }
  }
  if (!scroller) {
    for (const node of family) {
      const gap = extraY(node);
      if (gap > room) {
        scroller = node;
        room = gap;
      }
    }
  }
  const scrollTop = scroller ? scroller.scrollTop : 0;
  const cellOf = (node) => {
    const rect = box(node);
    return {
      text: rawText(node),
      queryRef: attr(node, "data-query-ref"),
      columnIndex: colAttr(node),
      ariaCol: attr(node, "aria-colindex"),
      centerX: (rect.left + rect.right) / 2
    };
  };
  const headers = [];
  for (const node of el.querySelectorAll("[role='columnheader']")) {
    if (!visible(node)) continue;
    const rect = box(node);
    if (!intersects(rect, view)) continue;
    headers.push({
      text: rawText(node),
      queryRef: attr(node, "data-query-ref"),
      columnIndex: colAttr(node),
      ariaCol: attr(node, "aria-colindex"),
      left: rect.left,
      right: rect.right
    });
  }
  const rows = [];
  const pushRow = (ariaRow, top, nodes) => {
    const cells = [];
    for (const node of nodes) {
      if (!visible(node)) continue;
      const rect = box(node);
      if (!intersects(rect, view)) continue;
      cells.push(cellOf(node));
    }
    if (!cells.length) return;
    rows.push({ariaRow: ariaRow || "", top: top, cells: cells});
  };
  let roleCount = 0;
  for (const row of el.querySelectorAll("[role='row']")) {
    if (!visible(row)) continue;
    if (row.querySelector("[role='columnheader']")) continue;
    const rect = box(row);
    if (!intersects(rect, view)) continue;
    let nodes = row.querySelectorAll("[role='rowheader'], [role='gridcell'], [role='cell'], td");
    if (!nodes.length) nodes = row.querySelectorAll(".pivotTableCellWrap");
    const before = rows.length;
    pushRow(attr(row, "aria-rowindex"), rect.top, nodes);
    if (rows.length > before) roleCount += 1;
  }
  if (!roleCount) {
    const mid = el.querySelector(".mid-viewport") || el;
    const groups = new Map();
    for (const node of mid.querySelectorAll(".pivotTableCellWrap")) {
      if (!visible(node)) continue;
      if (node.closest("[role='columnheader']")) continue;
      const rect = box(node);
      if (!intersects(rect, view)) continue;
      const band = Math.round((scrollTop + rect.top) / 8);
      if (!groups.has(band)) groups.set(band, {ariaRow: "", top: rect.top, cells: []});
      groups.get(band).cells.push(cellOf(node));
    }
    for (const group of groups.values()) {
      if (group.cells.length) rows.push(group);
    }
  }
  return {scrollTop: scrollTop, headers: headers, rows: rows};
}
"""
_FEEDBACK_HEADER = re.compile(r"שליחת הסקר")
_CANVAS_COUNT_PERCENT = re.compile(
    r"(\d[\d,]*)\s*\(\s*(\d+(?:[.,]\d+)?%)\s*\)"
)
_COUNT_TOKEN = re.compile(r"^\d[\d,]*$")
# Runs in the report iframe. Returns the visible total|open token only when
# two polls see the same numbers. Tooltips and hidden nodes are ignored.
_INQUIRY_SETTLED_JS = render_bidi_patterns("""() => {
    const norm = (value) => (value || "").replace(/[{{bidi:standard}}]/g, "").replace(/\\s+/g, " ").trim();
    const visible = (el) => {
        if (!el || el.getAttribute("aria-hidden") === "true") return false;
        if (el.getAttribute("role") === "tooltip" || (el.closest && el.closest("[role='tooltip']"))) return false;
        const style = window.getComputedStyle(el);
        if (style.display === "none" || style.visibility === "hidden") return false;
        const box = el.getBoundingClientRect();
        return box.width >= 1 && box.height >= 1;
    };
    const metricOf = (el) => {
        const label = norm(el.getAttribute && el.getAttribute("aria-label") || "");
        const labelled = label.match(/(\\d[\\d,]*)\\s*\\.?$/);
        if (labelled) return labelled[1];
        const text = norm(el.innerText || el.textContent || "");
        return /^\\d[\\d,]*$/.test(text) ? text : "";
    };
    const countNear = (aliases) => {
        const labels = Array.from(document.body.querySelectorAll("*")).filter((el) => {
            if (!visible(el) || (el.closest && el.closest("a"))) return false;
            const text = norm(el.innerText || el.textContent || "");
            if (!aliases.some((title) => text.includes(title))) return false;
            return text.length <= 40;
        });
        labels.sort((left, right) => {
            const a = left.getBoundingClientRect();
            const b = right.getBoundingClientRect();
            return (a.width * a.height) - (b.width * b.height);
        });
        const label = labels[0];
        if (!label) return "";
        const box = label.getBoundingClientRect();
        const labelCy = box.y + box.height / 2;
        const labelCx = box.x + box.width / 2;
        let best = "";
        let bestScore = 1e9;
        for (const node of document.body.querySelectorAll("*")) {
            if (!visible(node)) continue;
            const metric = metricOf(node);
            if (!metric) continue;
            const rect = node.getBoundingClientRect();
            const dx = Math.abs((rect.x + rect.width / 2) - labelCx);
            const dy = (rect.y + rect.height / 2) - labelCy;
            if (dx > 160 || dy < -40 || dy > 120) continue;
            const score = Math.abs(dy) + dx;
            if (score < bestScore) {
                bestScore = score;
                best = metric;
            }
        }
        return best;
    };
    const total = countNear(['סה"כ פניות', "סה״כ פניות"]);
    const opened = countNear(["פניות פתוחות"]);
    if (!/\\d/.test(total) || !/\\d/.test(opened)) {
        window.__vcInquiryToken = "";
        return false;
    }
    const token = total + "|" + opened;
    if (window.__vcInquiryToken === token) return true;
    window.__vcInquiryToken = token;
    return false;
}""")
# Runs in the report iframe. Returns one state per survey section. A spinner
# counts only inside the card that does not also contain another section title.
_SURVEY_REGION_JS = render_bidi_patterns("""() => {
    const norm = (value) => (value || "").replace(/[{{bidi:standard}}]/g, "").replace(/\\s+/g, " ").trim();
    const visible = (el) => {
        if (!el || el.getAttribute("aria-hidden") === "true") return false;
        if (el.getAttribute("role") === "tooltip" || el.closest("[role='tooltip']")) return false;
        const style = window.getComputedStyle(el);
        if (style.display === "none" || style.visibility === "hidden") return false;
        const box = el.getBoundingClientRect();
        return box.width >= 1 && box.height >= 1;
    };
    const groups = [
        ["phone_center", ["מוקד טלפוני"]],
        ["written_response", ["מענה כתוב"]],
        ["quality_control", ["בקרת איכות", "אחוז תקינות", "שיחות שנבדקו"]],
    ];
    const metricOf = (el) => {
        const label = norm(el.getAttribute && el.getAttribute("aria-label") || "");
        const labelled = label.match(/(\\d[\\d,]*(?:\\.\\d+)?%?|לא ידוע|אין מידע)\\s*\\.?$/);
        if (labelled) return labelled[1];
        const text = norm(el.innerText || el.textContent || "");
        return /^(?:\\d[\\d,]*(?:\\.\\d+)?%?|לא ידוע|אין מידע)$/.test(text) ? text : "";
    };
    const findTitle = (aliases) => {
        const headingSelector = "h1,h2,h3,h4,h5,h6,[role='heading']";
        for (const title of aliases) {
            const headings = Array.from(document.body.querySelectorAll(headingSelector)).filter((el) => {
                if (!visible(el) || (el.closest && el.closest("a"))) return false;
                const text = norm(el.innerText || el.textContent || "");
                return text === title || text.includes(title);
            });
            headings.sort((left, right) => {
                const a = left.getBoundingClientRect();
                const b = right.getBoundingClientRect();
                return (a.width * a.height) - (b.width * b.height);
            });
            if (headings.length) return headings[0];
            const exact = Array.from(document.body.querySelectorAll("div,span,p,text")).filter((el) => {
                if (!visible(el) || (el.closest && el.closest("a"))) return false;
                const text = norm(el.innerText || el.textContent || "");
                return text === title;
            });
            exact.sort((left, right) => {
                const a = left.getBoundingClientRect();
                const b = right.getBoundingClientRect();
                return (a.width * a.height) - (b.width * b.height);
            });
            if (exact.length) return exact[0];
        }
        return null;
    };
    const cardOf = (titleNode, foreign) => {
        let chosen = titleNode;
        let node = titleNode.parentElement;
        while (node && node !== document.body) {
            const text = norm(node.innerText || node.textContent || "");
            if (foreign.some((title) => text.includes(title))) break;
            chosen = node;
            node = node.parentElement;
        }
        return chosen;
    };
    const metricUnder = (titleNode) => {
        const label = titleNode.getBoundingClientRect();
        const labelCenter = label.x + label.width / 2;
        const labelCy = label.y + label.height / 2;
        let best = "";
        let bestScore = 1e9;
        for (const node of document.body.querySelectorAll("*")) {
            if (!visible(node)) continue;
            const text = metricOf(node);
            if (!text) continue;
            const rect = node.getBoundingClientRect();
            const dx = Math.abs((rect.x + rect.width / 2) - labelCenter);
            const dy = (rect.y + rect.height / 2) - labelCy;
            if (dx > 180 || dy < -40 || dy > 140) continue;
            const score = Math.abs(dy) + dx;
            if (score < bestScore) {
                bestScore = score;
                best = text;
            }
        }
        return best;
    };
    const result = {};
    for (const [key, aliases] of groups) {
        const foreign = groups
            .filter(([other]) => other !== key)
            .map(([, otherAliases]) => otherAliases[0]);
        const titleNode = findTitle(aliases);
        if (!titleNode) {
            result[key] = "absent";
            continue;
        }
        const card = cardOf(titleNode, foreign);
        const spinning = Array.from(card.querySelectorAll("[class*='spinner'], [aria-busy='true']")).some(visible);
        if (spinning) {
            result[key] = "loading";
            continue;
        }
        const metric = metricUnder(titleNode);
        result[key] = metric ? ("settled:" + metric) : "empty";
    }
    return result;
}""")
_VISUAL_HOST_SELECTOR = (
    "[class*='visualContainerHost'], [class*='visual-container-host'], "
    "[class*='visualContainer'], [class*='visual-container']"
)


def _looks_like_metric(line: str) -> bool:
    """True when a survey line is a number or a known empty-state phrase."""
    text = line.strip()
    if text in ("לא ידוע", "אין מידע"):
        return True
    return bool(re.search(r"\d", text))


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


def _match_header_field(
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
            field = _match_header_field(key, header_map)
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


class _SatisfactionView(dict):
    """Lazy satisfaction map. Chart keys do not classify survey cards."""

    def __init__(self, page: "PublicInquiriesPage"):
        super().__init__()
        self._page = page

    def __getitem__(self, key: str):
        if key not in self:
            dict.__setitem__(self, key, self._page._satisfaction_section(key))
        return dict.__getitem__(self, key)


class PublicInquiriesPage(ReportShell):
    """Hasbara inquiries report. Screen 1 is the landing written-response page."""

    DASHBOARD_SEARCH_TERM = "ניתוח פניות הסברה"

    SCREEN_TITLES = {
        "screen_1": "ניתוח פניות הסברה - תחקור פניות מענה כתוב",
        "screen_2": "ניתוח פניות הסברה - תחקור פניות מענה כתוב",
        "screen_3": "ניתוח פניות הסברה - ניתוח משובי שביעות רצון",
        "screen_4": "ניתוח פניות הסברה - ניתוח משובי שביעות רצון (תחקור משובים)",
    }
    # Page-navigation accessible names. Screen 3's rail label is the shorter "משובים".
    TAB_LABELS = {
        "screen_2": ("תחקור מענה כתוב",),
        "screen_3": ("ניתוח משובי שביעות רצון", "משובים"),
        "screen_4": ("תחקור משובים",),
    }
    _SCREEN_1_TAB_CANDIDATES = ("מענה כתוב",)

    # Combobox accessible names from the live report. Hebrew captions sit beside them.
    _SLICER_DEFINITIONS = (
        SlicerDefinition(id="hours", role_name="Hour_Formatted", kind="dropdown"),
        SlicerDefinition(id="language", role_name="LanguageLabel", kind="dropdown"),
        SlicerDefinition(id="platform", role_name="InboxChannelName", kind="dropdown"),
        SlicerDefinition(id="topic", role_name="נושא", kind="dropdown"),
        SlicerDefinition(id="settlement", role_name="city", kind="dropdown"),
        SlicerDefinition(id="information", role_name="info_desc", kind="dropdown"),
        SlicerDefinition(id="service_orientation", role_name="serve_desc", kind="dropdown"),
        SlicerDefinition(id="professionalism", role_name="prof_desc", kind="dropdown"),
    )
    _SLICER_ALIASES = {
        "hours": ("Hour_Formatted", "שעות"),
        "language": ("LanguageLabel", "שפה"),
        "platform": ("InboxChannelName", "PLATFORM", "פלטפורמה"),
        "topic": ("נושא", "Label"),
        "settlement": ("city", "יישוב"),
        "information": ("info_desc", "מידע"),
        "service_orientation": ("serve_desc", "אופן השירות"),
        "professionalism": ("prof_desc", "מקצועיות"),
    }

    # Measure id is the live img aria-label. Headings are the visible card titles.
    # Duration widgets are not in this list: each one holds two captions.
    _KPI_SPECS: tuple[tuple[tuple[str, ...], str, tuple[str, ...]], ...] = (
        (("inquiries_summary", "total_chats"), "CountConversationsID", ('סה"כ שיחות', "סה״כ שיחות")),
        (("inquiries_summary", "total_requests"), "CountTotalTickets", ('סה"כ פניות', "סה״כ פניות")),
        (("inquiries_summary", "open_requests"), "CountOpen", ("פניות פתוחות",)),
        (("inquiries_summary", "closed_requests"), "CountTickets", ("פניות סגורות",)),
    )
    # One visual per golden block. The second closing-times title omits the yod.
    _DURATION_WIDGETS: tuple[tuple[str, tuple[str, ...]], ...] = (
        ("request_closing_times", ("זמני סגירת פנייה", "זמני סגירת פניה")),
        ("response_wait_times", ("זמני המתנה למענה",)),
    )
    _DURATION_CAPTIONS: tuple[tuple[str, str], ...] = (
        ("average", "ממוצע"),
        ("maximum", "מקסימלי"),
    )
    _CHART_TITLES = {
        "written_media_breakdown": ("פילוח פניות במדיה כתובה", "פילוח לפי מדיה"),
        "language_breakdown": ("פילוח שפות",),
        "recurring_requests_breakdown": ("פילוח פניות חוזרות",),
        "leading_topics": ("נושאים מובילים",),
        "requests_by_hour_trend": ("מספר פניות לפי שעה",),
        "message_reception": ("האם המידע שהתקבל סייע",),
        "service_reception": (
            "האם השירות שהתקבל היה אדיב",
            "האם השירות שהתקבל היה מקצועי",
        ),
        "leading_contact_channels": (
            "ערוצי פנייה מובילים",
            "ערוצי פניה מובילים",
            "ערוצי יצירת קשר מובילים",
            "ערוצי התקשרות מובילים",
        ),
        "platforms_breakdown": ("פילוח פלטפורמות", "פלטפורמות"),
    }
    # Courtesy sub-tabs sit above the chart in this section. Not a page-rail label.
    _SATISFACTION_SECTION_TITLE = "התקבלות השירות"
    # Each sub-tab shows one question. The reader uses the tab that was clicked.
    _SATISFACTION_TAB_QUESTIONS = {
        "אופן אדיב": "האם השירות שהתקבל היה אדיב",
        "אופן מקצועי": "האם השירות שהתקבל היה מקצועי",
    }
    _CHART_LABEL_FIELD = {
        "written_media_breakdown": "platform",
        "language_breakdown": "language",
        "recurring_requests_breakdown": "type",
        "leading_topics": "topic",
        "message_reception": "level",
        "service_reception": "level",
        "leading_contact_channels": "channel",
        "platforms_breakdown": "platform",
    }
    _SURVEY_SECTIONS = {
        "phone_center": ("מוקד טלפוני",),
        "written_response": ("מענה כתוב",),
        "quality_control": ("בקרת איכות", "אחוז תקינות", "שיחות שנבדקו"),
    }
    _SURVEY_LABELS = {
        "surveys_sent": ("סקרים שנשלחו", "נשלחו"),
        "surveys_filled": ("סקרים שמולאו", "מולאו"),
        "valid_calls_checked": (
            "שיחות שנבדקו ויצאו תקינות",
            "שיחות תקינות שנבדקו",
            "נבדקו",
        ),
        "validity_percentage": ("אחוז תקינות", "אחוז"),
    }
    INVESTIGATION_HEADERS = {
        "request_id": ("מזהה פנייה", "מזהה פניה", "מזהה בקשה"),
        "handling_time": ("זמן טיפול",),
        "platform": ("פלטפורמה",),
        "topic": ("נושא",),
        "initial_response_wait_time": ("זמן המתנה למענה ראשוני", "המתנה למענה"),
        "initial_response_time": ("זמן מענה ראשוני", "מועד מענה ראשוני"),
        "opening_time": ("זמן פתיחה", "מועד פתיחה"),
        "language": ("שפה",),
        "agent_name": ("שם נציג", "נציג", "שם מטפל"),
        "customer_name": ("שם לקוח", "לקוח"),
        "chat_id": ("מזהה צ'אט", "מזהה צ׳אט", "מזהה שיחה"),
    }
    FEEDBACK_HEADERS = {
        "request_id": ("מזהה פנייה", "מזהה פניה", "מזהה בירור"),
        "comments": ("הערות", "הערה"),
        "opening_time": ("זמן פתיחה", "מועד פתיחה", "מועד פתיחת הפנייה"),
        "initial_response_time": ("זמן מענה ראשוני", "מועד מענה ראשוני"),
        "platform": ("פלטפורמה",),
        "customer_name": ("שם לקוח", "לקוח"),
        "agent_name": ("שם נציג", "נציג", "שם מטפל"),
        "survey_sent_time": (
            "זמן שליחת סקר",
            "מועד שליחת סקר",
            "מועד שליחת הסקר",
            "שליחת הסקר",
        ),
        "service_courteous": ("האם השירות היה אדיב", "האם השירות אדיב", "אדיב"),
        "service_professional": ("האם השירות היה מקצועי", "האם השירות מקצועי", "מקצועי"),
        "info_helpful": ("האם המידע סייע", "המידע סייע", "האם מידע סייע"),
        "phone_number": ("מספר טלפון", "טלפון"),
    }

    _PERIOD_TOGGLE_LABELS = ("כלל התאריכים", "יום נוכחי")

    def __init__(self, page: Page):
        super().__init__(page)
        self._current_screen_id = "screen_1"
        self._row_key_state = RowKeyState()
        self.url = settings.PORTAL_CATALOG_URL
        frame = page.frame_locator("main iframe")
        self._kpi = KPI(page=page, frame=frame, timeout_ms=self.timeout)
        self._charts = VisualTable(page=page, frame=frame, timeout_ms=self.timeout, retry_page=self)
        self._slicer = Slicer(
            page=page,
            frame=frame,
            definitions=self._SLICER_DEFINITIONS,
            settle=lambda *_args, **_kwargs: False,
            timeout_ms=self.timeout, retry_page=self,
        )

    def _report_ready_locator(self):
        return self._report_frame().get_by_text(
            "ניתוח פניות הסברה",
            exact=True,
        )

    def phrase_is_visible(self, phrase: str, timeout_ms: int = 2_000) -> bool:
        """True when the report iframe shows this phrase.

        An exact phrase and a `` - `` header match before any comma split.
        A comma-separated string is checked item by item only after both fail.
        """
        if not isinstance(phrase, str) or not phrase:
            return False
        if self._single_phrase_visible(phrase, timeout_ms):
            return True
        core = re.sub(r"\s*\([^)]*\)\s*$", "", phrase).strip()
        parts = [part.strip() for part in core.split(" - ") if part.strip()]
        if len(parts) > 1 and all(self._body_contains(part) for part in parts):
            return True
        tokens = [token.strip() for token in core.split(", ") if token.strip()]
        if len(tokens) > 1:
            return self.items_are_visible(tokens, timeout_ms)
        return False

    def items_are_visible(self, items, timeout_ms: int = 2_000) -> bool:
        """True when every item is visible as its own phrase. Items are not split."""
        if isinstance(items, str) or not items:
            return False
        return all(
            self._single_phrase_visible(str(item), timeout_ms)
            for item in items
            if str(item).strip()
        )

    def _single_phrase_visible(self, phrase: str, timeout_ms: int = 2_000) -> bool:
        """Exact locator or collapsed body text. Does not split on dashes or commas."""
        if not isinstance(phrase, str) or not phrase:
            return False
        locator = self._iframe_phrase_locator(phrase)
        if self.retry_with_backoff(lambda _retry_step: (locator.is_visible(timeout=timeout_ms)), description=f"PublicInquiriesPage._single_phrase_visible: read for phrase={redact_read_error(phrase)}, timeout_ms={redact_read_error(timeout_ms)}", retry_on=(PlaywrightError,)):
            return True
        return self._body_contains(phrase)

    def visual_is_rendered(self, title: str) -> bool:
        """True when a chart or card title is visible. Does not open a table."""
        return self.phrase_is_visible(title)

    def chart_is_rendered(self, chart_key: str) -> bool:
        """True when any live title for this golden chart key is visible."""
        return self._first_visible_title(self._CHART_TITLES.get(chart_key, ())) is not None

    def grid_is_rendered(self, screen_id: str) -> bool:
        """True when this screen's grid is visible.

        Screen 4 uses the survey-sent column header, which is on screen in the
        live grid. Other screens still require their title and a grid.
        """
        if screen_id == "screen_4":
            return self._comments_header_visible()
        title = self.SCREEN_TITLES.get(screen_id, "")
        if title and not self.phrase_is_visible(title):
            return False
        return self._visible_grid() is not None

    def kpi_cards_rendered(self) -> bool:
        """True when at least one screen 1 KPI title is visible."""
        return self._any_kpi_visible()

    def apply_date_range(self, date_range: str) -> None:
        """Show the YAML range. One toggle click leaves the default period."""
        target = self._normalize_range(date_range)
        start, separator, end = target.partition(" - ")
        if (
            not separator
            or not re.fullmatch(r"\d{2}/\d{2}/\d{4}", start)
            or not re.fullmatch(r"\d{2}/\d{2}/\d{4}", end)
        ):
            raise ValueError(
                f"date_range must be DD/MM/YYYY - DD/MM/YYYY, got {date_range!r}"
            )
        if self.read_date_range() == target:
            self._wait_for_report_settled()
            return
        if not self._date_inputs_ready():
            self._click_period_toggle()
            self._expect_date_inputs_ready()
        elif self._current_screen_id == "screen_4":
            # Current-day inputs can already be visible. One click leaves that
            # default period so Tab commits the typed range to the visual.
            self._click_period_toggle()
            self._expect_date_inputs_ready()
        shown = ""
        for _attempt in range(2):
            filled_start = self._fill_date_input("תאריך התחלה", "Start date", start)
            filled_end = self._fill_date_input("תאריך סיום", "End date", end)
            if not filled_start or not filled_end:
                raise AssertionError(
                    "Date inputs stayed unavailable after the period toggle"
                )
            self._wait_for_report_settled()
            shown = self.read_date_range()
            if shown == target:
                return
        raise AssertionError(
            f"Date range shows {shown!r}, expected {target!r}"
        )

    def read_date_range(self) -> str:
        """Range from the two date inputs, or an empty string when they are locked."""
        start = self._input_value("תאריך התחלה", "Start date")
        end = self._input_value("תאריך סיום", "End date")
        if re.fullmatch(r"\d{2}/\d{2}/\d{4}", start) and re.fullmatch(
            r"\d{2}/\d{2}/\d{4}", end
        ):
            return f"{start} - {end}"
        return ""

    def slicer_is_visible(self, slicer_id: str) -> bool:
        """True when this slicer id has a visible combobox. Does not open it."""
        control = self._slicer_control(slicer_id)
        if control is None:
            return False
        return self.retry_with_backoff(
            lambda _retry_step: (control.is_visible(timeout=1_500)),
            description=f"PublicInquiriesPage.slicer_is_visible: read for slicer_id={redact_read_error(slicer_id)}",
            retry_on=(PlaywrightError,),
        )

    def read_slicer_text(self, slicer_id: str) -> str:
        """Visible slicer text. Does not open the dropdown or select a value."""
        control = self._slicer_control(slicer_id)
        if control is None:
            return ""
        return self.retry_with_backoff(
            lambda _retry_step: (normalize_text(control.inner_text(timeout=self.timeout), rules=CELL_TEXT)),
            description=f"PublicInquiriesPage.read_slicer_text: read for slicer_id={redact_read_error(slicer_id)}",
            retry_on=(PlaywrightError,),
        )

    def open_screen(self, screen_id: str) -> None:
        """Open one of the four screens and wait until its title and data locator show."""
        if screen_id not in self.SCREEN_TITLES:
            raise ValueError(f"Unknown screen_id {screen_id!r}")
        self._current_screen_id = screen_id
        if screen_id == "screen_1":
            if not self._any_kpi_visible():
                for label in self._SCREEN_1_TAB_CANDIDATES:
                    if self._tab_is_visible(label):
                        self._click_tab(label)
                        break
        else:
            self._open_tab(self.TAB_LABELS[screen_id])
        self._wait_for_report_settled()

    def read_kpi_metrics(self) -> dict:
        """Nested kpi_metrics. Counts and durations stay display strings.

        Inquiry counts are the visible text inside the inquiries widget, read
        after that widget has settled. Each duration widget is read inside its
        own visual. A caption that is not in that visual is omitted.
        """
        self._wait_for_inquiries_widget()
        container = self._inquiries_container()
        result: dict = {}
        for path, measure_id, titles in self._KPI_SPECS:
            value = self._read_kpi_value(container, measure_id, titles)
            if value is None:
                continue
            cursor = result
            for key in path[:-1]:
                cursor = cursor.setdefault(key, {})
            cursor[path[-1]] = value
        for key, titles in self._DURATION_WIDGETS:
            pair = self._read_duration_widget(titles)
            if pair:
                result[key] = pair
        return result

    def read_screen1_charts(self) -> dict:
        """Screen 1 charts. Counts stay display strings. Hourly entry has no Y values."""
        charts: dict = {}
        for key, label_field in self._CHART_LABEL_FIELD.items():
            if key in ("message_reception", "service_reception", "leading_contact_channels", "platforms_breakdown"):
                continue
            if key == "requests_by_hour_trend":
                continue
            charts[key] = self._read_category_chart(key, label_field)
        charts["requests_by_hour_trend"] = self._read_hourly_trend()
        return charts

    def read_investigation_rows(self) -> list[dict]:
        """Investigation grid rows keyed by the YAML field names. Blank cells are ''."""
        return self._read_grid(self.INVESTIGATION_HEADERS)

    def read_feedback_rows(self) -> list[dict]:
        """Feedback grid rows, including comments. Blank cells are ''.

        After the YAML range is active, wait until the survey-sent visual
        paints a data cell. A header-only body raises with the step, host,
        active range, and cause. It is not returned as ``[]``.
        """
        host = self._feedback_table_host()
        self._settle_grid_host(host)
        host = self._feedback_table_host()
        self._poll_grid_data(host, timeout_ms=self.timeout)
        rows = self._read_grid(self.FEEDBACK_HEADERS)
        if rows:
            return [self._normalize_feedback_row(row) for row in rows]
        host = self._feedback_table_host()
        painted = False
        painted = self.retry_with_backoff(
            lambda _retry_step: (bool(host.evaluate(_GRID_PAINT_JS))),
            description='PublicInquiriesPage.read_feedback_rows: read for host',
            retry_on=(PlaywrightError,),
        )
        grid = self._on_canvas_grid(host, self.FEEDBACK_HEADERS)
        state = (
            self._grid_state(grid)
            if grid is not None
            else self._grid_state(host)
        )
        if painted or int(state["headers"]) > 0 or self._comments_header_visible():
            raise AssertionError(
                "read_feedback_rows: selector=visual-tableEx containing "
                f"שליחת הסקר; range={self.read_date_range()!r}; "
                "cause=header-only body"
            )
        return rows

    def _normalize_feedback_row(self, row: dict) -> dict:
        """Keep feedback display text comparable with the golden strings.

        Show as a table returns the full comment. Hebrew gershayim and a
        trailing sentence period are display variants of the same comment.
        """
        item = dict(row)
        comments = normalize_text(item.get("comments", ""), rules=CELL_TEXT)
        comments = normalize_text(comments, rules=QUOTE_TEXT)
        if comments.endswith("."):
            comments = comments[:-1].rstrip()
        item["comments"] = comments
        return item

    def select_satisfaction_tab(self, label: str) -> None:
        """Select a courtesy-question tab such as the YAML active_tab. Does not load YAML."""
        locator = self._satisfaction_tab_locator(label)
        expect(locator).to_be_visible(timeout=self.timeout)
        self._click_satisfaction_control(locator)
        self._selected_satisfaction_question = self._SATISFACTION_TAB_QUESTIONS.get(label)
        self._hide_satisfaction_spinner()
        expect(self._iframe_phrase_locator(label)).to_be_visible(timeout=self.timeout)

    def _satisfaction_tab_locator(self, label: str) -> Locator:
        """Exact visible courtesy sub-tab in the report frame.

        Search order is tab, button, link, then exact text. Each candidate
        must be visible. A host that contains the service-reception section
        is preferred. Hidden nodes and tooltips are not candidates. This is
        not the page-rail control.
        """

        def match_in(scope: Locator | FrameLocator) -> Locator | None:
            candidates = (
                scope.get_by_role("tab", name=label, exact=True),
                scope.get_by_role("button", name=label, exact=True),
                scope.get_by_role("link", name=label, exact=True),
                scope.get_by_text(label, exact=True),
            )
            for candidate in candidates:
                visible = candidate.filter(visible=True)
                if self.retry_with_backoff(lambda _retry_step: (visible.count() == 0), description=f"PublicInquiriesPage.match_in: read for scope={redact_read_error(scope)}", retry_on=(PlaywrightError,)):
                    continue
                return self._first_outside_tooltip(visible)
            return None

        frame = self._report_frame()
        host: Locator | None
        try:
            host = self._visual_container(self._SATISFACTION_SECTION_TITLE)
        except (ReadError, LoadTimeoutError):
            raise
        except AssertionError:
            # The satisfaction section may have no dedicated host; search the report frame.
            host = None
        if host is not None:
            found = match_in(host)
            if found is not None:
                return found
        found = match_in(frame)
        if found is not None:
            return found
        return self._first_outside_tooltip(
            frame.get_by_text(label, exact=True).filter(visible=True)
        )

    def _click_satisfaction_control(self, label_node: Locator) -> None:
        """Click the button surface that covers this visible label.

        The text run is visible, and a transparent path over it receives the
        pointer. The fill whose box contains the label center is the control.
        A label with no covering fill is clicked directly.
        """
        box = None
        box = self.retry_with_backoff(
            lambda _retry_step: (label_node.bounding_box(timeout=1_000)),
            description=f"PublicInquiriesPage._click_satisfaction_control: read for label_node={redact_read_error(label_node)}",
            retry_on=(PlaywrightError,),
        )
        fill = self._button_fill_over(box) if box is not None else None
        if fill is not None:
            fill.click(force=True)
            return
        label_node.click(force=True)

    def _button_fill_over(self, box: dict) -> Locator | None:
        """Visible button fill in the report frame that contains this box."""
        fills = self._report_frame().locator(".ui-role-button-fill").filter(visible=True)
        count = self.retry_with_backoff(
            lambda _retry_step: (min(fills.count(), 30)),
            description=f"PublicInquiriesPage._button_fill_over: read for box={redact_read_error(box)}",
            retry_on=(PlaywrightError,),
        )
        center_x = box["x"] + box["width"] / 2
        center_y = box["y"] + box["height"] / 2
        best = None
        best_area = None
        for index in range(count):
            fill = fills.nth(index)
            fill_box = self.retry_with_backoff(
                lambda _retry_step: (fill.bounding_box(timeout=500)),
                description=f"PublicInquiriesPage._button_fill_over: read for box={redact_read_error(box)}",
                retry_on=(PlaywrightError,),
            )
            if fill_box is None or fill_box["width"] < 1 or fill_box["height"] < 1:
                continue
            inside_x = fill_box["x"] <= center_x <= fill_box["x"] + fill_box["width"]
            inside_y = fill_box["y"] <= center_y <= fill_box["y"] + fill_box["height"]
            if not inside_x or not inside_y:
                continue
            area = fill_box["width"] * fill_box["height"]
            if best_area is None or area < best_area:
                best = fill
                best_area = area
        return best

    def _hide_satisfaction_spinner(self) -> None:
        """Hide a visible spinner in the service-reception section.

        When that section has no visual host, hide a visible spinner in the
        report frame instead. A missing spinner is not a failure.
        """
        try:
            scope: Locator | FrameLocator = self._visual_container(self._SATISFACTION_SECTION_TITLE)
        except (ReadError, LoadTimeoutError):
            raise
        except AssertionError:
            # Without a dedicated section host, check for the spinner in the report frame.
            scope = self._report_frame()
        spinner = scope.locator("[class*='spinner'], [aria-busy='true']").filter(visible=True)
        if self.retry_with_backoff(lambda _retry_step: (spinner.count() > 0), description='PublicInquiriesPage._hide_satisfaction_spinner: read for spinner', retry_on=(PlaywrightError, AssertionError,)):
            expect(spinner.first).to_be_hidden(timeout=self.timeout)

    def _wait_for_survey_cards(self) -> None:
        """Classify each survey card. A titled card that is still loading raises."""
        self._wait_for_survey_regions()

    def _wait_for_survey_regions(self) -> None:
        """Poll per-card states until two reads match.

        ``absent`` and ``empty`` may stabilize. ``loading``, a changing metric,
        or a missing report frame raises ``Survey cards did not settle``.
        """
        body = self._report_frame().locator("body")
        deadline = time.monotonic() + (self.timeout / 1000)
        previous = None
        latest = None
        while True:
            latest = self.retry_with_backoff(
                lambda _retry_step: (body.evaluate(_SURVEY_REGION_JS)),
                description='PublicInquiriesPage._wait_for_survey_regions: read for body',
                retry_on=(PlaywrightError,),
            )
            stable = (
                isinstance(latest, dict)
                and latest == previous
                and all(not str(value).startswith("loading") for value in latest.values())
            )
            if stable:
                return
            if time.monotonic() >= deadline:
                raise AssertionError("Survey cards did not settle")
            previous = latest
            time.sleep(0.25)

    def _hide_card_spinner(self, title: str) -> None:
        """Hide a visible spinner inside the visual that contains this title."""
        try:
            container = self._visual_container(title)
        except (ReadError, LoadTimeoutError):
            raise
        except AssertionError:
            # An absent card has no spinner; the card reader reports a missing required card.
            return
        spinner = container.locator("[class*='spinner'], [aria-busy='true']").filter(visible=True)
        if self.retry_with_backoff(lambda _retry_step: (spinner.count() > 0), description=f"PublicInquiriesPage._hide_card_spinner: read for title={redact_read_error(title)}", retry_on=(PlaywrightError, AssertionError,)):
            expect(spinner.first).to_be_hidden(timeout=self.timeout)

    def _expect_survey_metrics_settled(self) -> None:
        """Poll until each survey card is stable. A loading card still raises."""
        self._wait_for_survey_regions()

    def read_satisfaction(self) -> dict:
        """Survey cards plus the distributions and channel charts currently on screen.

        Chart keys do not wait for the survey cards. The summary key classifies
        each card and raises when a titled card is still loading.
        """
        return _SatisfactionView(self)

    def _satisfaction_section(self, key: str):
        """One satisfaction block. Only the summary waits on survey cards."""
        if key == "surveys_summary":
            self._wait_for_survey_regions()
            return self._read_surveys_summary()
        if key == "message_reception":
            return {
                "question": "האם המידע שהתקבל סייע",
                "responses": self._read_category_chart("message_reception", "level"),
            }
        if key == "service_reception":
            question = getattr(self, "_selected_satisfaction_question", None) or (
                "האם השירות שהתקבל היה אדיב"
            )
            return {
                "question": question,
                "responses": self._read_category_chart("service_reception", "level"),
            }
        if key == "leading_contact_channels":
            return self._read_category_chart("leading_contact_channels", "channel")
        if key == "platforms_breakdown":
            return self._read_category_chart("platforms_breakdown", "platform")
        raise KeyError(key)

    def _wait_until_ready(self, screen_id: str) -> None:
        """Wait on a screen-specific locator. The full title is split across text runs."""
        frame = self._report_frame()
        if screen_id == "screen_1":
            expect(
                self._first_outside_tooltip(
                    frame.get_by_text("תחקור פניות מענה כתוב", exact=False).filter(visible=True)
                )
            ).to_be_visible(timeout=self.timeout)
            self._wait_for_inquiries_widget()
            return
        if screen_id == "screen_3":
            expect(
                self._first_outside_tooltip(
                    frame.get_by_text("ניתוח משובי שביעות רצון", exact=False).filter(visible=True)
                )
            ).to_be_visible(timeout=self.timeout)
            return
        if screen_id == "screen_4":
            # Headers can show before the October range is applied. Do not wait
            # for a data cell here; the default view may have none.
            expect(self._feedback_comments_header()).to_be_visible(timeout=self.timeout)
            return
        expect(frame.get_by_role("grid").or_(frame.get_by_role("row")).first).to_be_visible(
            timeout=self.timeout
        )

    def _any_kpi_visible(self) -> bool:
        """True when a painted inquiries image or card title is on screen.

        A hidden or tooltip image does not count. The ready check is not an
        iframe-wide match on the first measure image in DOM order.
        """
        frame = self._report_frame()
        images = frame.locator("img[aria-label*='CountTotalTickets']").filter(visible=True)
        count = self.retry_with_backoff(
            lambda _retry_step: (images.count()),
            description='PublicInquiriesPage._any_kpi_visible: read for images',
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            if self._node_is_paintable(images.nth(index)):
                return True
        return self._first_visible_title(('סה"כ פניות', "פניות פתוחות")) is not None

    def _read_duration_widget(self, titles: tuple[str, ...]) -> dict:
        """Average and maximum durations inside one metric-bar widget.

        The value is the DD:HH:MM:SS that follows each caption. A caption with
        no following duration is omitted. An absent title returns {}.
        """
        title = self._first_visible_title(titles)
        if title is None:
            return {}
        frame = self._report_frame()
        self.retry_with_backoff(
            lambda _retry_step: (expect(
                self._first_outside_tooltip(
                    frame.get_by_text(title, exact=False).filter(visible=True)
                )
            ).to_be_visible(timeout=self.timeout)),
            description=f"PublicInquiriesPage._read_duration_widget: read for titles={redact_read_error(titles)}",
            retry_on=(PlaywrightError, AssertionError,),
        )
        window = self._duration_window(self._duration_source_text(title, titles), title, titles)
        found: dict[str, str] = {}
        for key, caption in self._DURATION_CAPTIONS:
            # Do not treat a longer label such as "ממוצע פניות" as this caption.
            located = re.search(re.escape(caption) + r"(?![\u0590-\u05FF])", window)
            if located is None:
                continue
            duration = _DURATION.search(window, located.end())
            if duration is None:
                continue
            found[key] = duration.group(0)
        return found

    def _duration_source_text(self, title: str, titles: tuple[str, ...]) -> str:
        """Text that contains this widget's durations.

        The smallest visual host is sometimes only the title. The durations
        then sit in the report body immediately after that title.
        """
        try:
            container = self._visual_container(title)
        except (ReadError, LoadTimeoutError):
            raise
        except AssertionError:
            # When the title has no visual host, the report body contains the same duration.
            hosted = ""
        else:
            hosted = self.retry_with_backoff(
                lambda _retry_step: normalize_text(container.inner_text(timeout=self.timeout), rules=CELL_TEXT),
                description=f"PublicInquiriesPage._duration_source_text: read for title={redact_read_error(title)}",
                retry_on=(PlaywrightError,),
            )
        if _DURATION.search(self._duration_window(hosted, title, titles)):
            return hosted
        return self.retry_with_backoff(
            lambda _retry_step: (normalize_text(self._report_frame().locator("body").inner_text(timeout=self.timeout), rules=CELL_TEXT)),
            description=f"PublicInquiriesPage._duration_source_text: read for title={redact_read_error(title)}, titles={redact_read_error(titles)}",
            retry_on=(PlaywrightError,),
        )

    def _duration_window(self, text: str, title: str, titles: tuple[str, ...]) -> str:
        """Slice from this title to the other duration widget, if that title follows."""
        collapsed = re.sub(r"\s+", " ", text or "")
        start = 0
        title_at = collapsed.find(title)
        if title_at >= 0:
            start = title_at + len(title)
        end = len(collapsed)
        for _block, other_titles in self._DURATION_WIDGETS:
            for other in other_titles:
                if other in titles:
                    continue
                other_at = collapsed.find(other, start)
                if other_at >= 0:
                    end = min(end, other_at)
        return collapsed[start:end]

    def _wait_for_inquiries_widget(self) -> None:
        """Wait until the inquiries widget has finished painting its visible counts.

        A visible spinner inside the widget must be hidden. The visible total
        and open counts must then be unchanged on two successive reads.
        """
        frame = self._report_frame()
        expect(
            self._first_outside_tooltip(
                frame.get_by_text("פניות פתוחות", exact=False).filter(visible=True)
            )
        ).to_be_visible(timeout=self.timeout)
        container = self.retry_with_backoff(
            lambda _retry_step: (self._inquiries_container()),
            description='PublicInquiriesPage._wait_for_inquiries_widget: read for _wait_for_inquiries_widget',
            retry_on=(PlaywrightError,),
        )
        if container is not None:
            spinner = container.locator("[class*='spinner'], [aria-busy='true']").filter(
                visible=True
            )
            if self.retry_with_backoff(lambda _retry_step: (spinner.count() > 0), description='PublicInquiriesPage._wait_for_inquiries_widget: read for spinner', retry_on=(PlaywrightError, AssertionError,)):
                expect(spinner.first).to_be_hidden(timeout=self.timeout)
        self._expect_inquiry_counts_settled()

    def _expect_inquiry_counts_settled(self) -> None:
        """Poll the iframe body until two reads of the visible counts match.

        ``FrameLocator`` has no ``evaluate`` or ``wait_for_function``. The token
        reset and the settle script both run on the report body.
        """
        self._poll_body_script(
            "() => { window.__vcInquiryToken = ''; }",
            _INQUIRY_SETTLED_JS,
            "Inquiries widget counts did not settle",
        )

    def _poll_body_script(self, reset_js: str, script: str, failure: str) -> None:
        """Evaluate a script on the iframe body until it returns true.

        The report frame is a FrameLocator, so this does not call evaluate or
        wait_for_function on that object. This Playwright build has no
        expect.poll. The script's true result is the ready signal. The short
        pause only paces those reads.
        """
        body = self._report_frame().locator("body")
        try:
            body.evaluate(reset_js)
        except Error as exc:
            raise AssertionError("Report frame is not available") from exc
        deadline = time.monotonic() + (self.timeout / 1000)
        while True:
            if self.retry_with_backoff(lambda _retry_step: (body.evaluate(script)), description=f"PublicInquiriesPage._poll_body_script: read for reset_js={redact_read_error(reset_js)}, script={redact_read_error(script)}", retry_on=(PlaywrightError,)):
                return
            if time.monotonic() >= deadline:
                raise AssertionError(failure)
            time.sleep(0.25)

    def _node_is_paintable(self, node: Locator) -> bool:
        """True when the node is on screen and not inside a tooltip.

        An ``aria-hidden`` node, a tooltip, and an empty box are not values.
        """
        if False:  # Keep callback assignments local to the enclosing function.
            hidden = None
        def _read_attempt_N018(_retry_step):
            nonlocal hidden
            if node.get_attribute("aria-hidden") == "true":
                return ("return", (False))
            box = node.bounding_box(timeout=300)
            if box is None or box["width"] < 1 or box["height"] < 1:
                return ("return", (False))
            hidden = node.evaluate(
                """el => {
                    if (el.closest("[role='tooltip']")) return true;
                    const style = window.getComputedStyle(el);
                    return style.display === "none" || style.visibility === "hidden";
                }"""
            )
        _read_signal_N018 = self.retry_with_backoff(_read_attempt_N018, description=f"PublicInquiriesPage._node_is_paintable: read for node={redact_read_error(node)}", retry_on=(PlaywrightError,))
        if _read_signal_N018 is not None:
            return _read_signal_N018[1]
        return not hidden

    def _first_outside_tooltip(self, locator: Locator) -> Locator:
        """First visible match that is not inside a tooltip."""
        count = self.retry_with_backoff(
            lambda _retry_step: (min(locator.count(), 20)),
            description=f"PublicInquiriesPage._first_outside_tooltip: read for locator={redact_read_error(locator)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            node = locator.nth(index)
            if self._node_is_paintable(node):
                return node
        return locator.first

    def _inquiries_container(self) -> Locator:
        """Smallest visual host that contains the total and open inquiry cards."""
        frame = self._report_frame()
        hosts = (
            frame.locator(_VISUAL_HOST_SELECTOR)
            .filter(has_text="פניות פתוחות")
            .filter(visible=True)
        )
        best: Locator | None = None
        best_area: float | None = None
        count = self.retry_with_backoff(
            lambda _retry_step: (hosts.count()),
            description='PublicInquiriesPage._inquiries_container: read for hosts',
            retry_on=(PlaywrightError,),
        )
        for index in range(min(count, 40)):
            host = hosts.nth(index)
            if not self._node_is_paintable(host):
                continue
            text, box = self.retry_with_backoff(lambda _retry_step: ((normalize_text(host.inner_text(timeout=500), rules=CELL_TEXT)), (host.bounding_box(timeout=500))), description='PublicInquiriesPage._inquiries_container: read for host', retry_on=(PlaywrightError,))
            if not self._contains_inquiry_pair(text):
                continue
            if box is None or box["width"] < 40 or box["height"] < 40:
                continue
            area = box["width"] * box["height"]
            if best_area is None or area < best_area:
                best = host
                best_area = area
        if best is not None:
            return best
        for role in ("heading", "group"):
            named = frame.get_by_role(role, name="פניות", exact=True).filter(visible=True)
            def _read_attempt_N022(_retry_step):
                nonlocal box, host, text
                if named.count() == 0:
                    return ("continue", None)
                title_node = self._first_outside_tooltip(named)
                if not self._node_is_paintable(title_node):
                    return ("continue", None)
                host = self._ancestor_visual_host(title_node)
                if not self._node_is_paintable(host):
                    return ("continue", None)
                text = normalize_text(host.inner_text(timeout=500), rules=CELL_TEXT)
                box = host.bounding_box(timeout=500)
            _read_signal_N022 = self.retry_with_backoff(_read_attempt_N022, description='PublicInquiriesPage._inquiries_container: read for named', retry_on=(PlaywrightError,))
            if _read_signal_N022 is not None:
                if _read_signal_N022[0] == 'continue':
                    continue
            if not self._contains_inquiry_pair(text):
                continue
            if box is None or box["width"] < 40 or box["height"] < 40:
                continue
            return host
        raise AssertionError("Inquiries widget has no visual container")

    def _contains_inquiry_pair(self, text: str) -> bool:
        """True when this host shows both the total-requests and open-requests cards."""
        has_total = 'סה"כ פניות' in text or "סה״כ פניות" in text
        return has_total and "פניות פתוחות" in text

    def _ancestor_visual_host(self, title_node: Locator) -> Locator:
        """Visual container that wraps this title node."""
        return find_visual_container(
            None,
            anchor=title_node,
            options=VisualContainerOptions(
                ancestor_paths=VISUAL_HOST_ANCESTORS,
                retry=True,
                context=lambda: f"PublicInquiriesPage._ancestor_visual_host: read for title_node={redact_read_error(title_node)}",
                missing="anchor",
            ),
            retry_page=self,
        )

    def _read_kpi_value(
        self, container: Locator, measure_id: str, titles: tuple[str, ...]
    ) -> str | None:
        """Visible display text for one inquiry card inside the inquiries widget."""
        return KPI(self.page, None, timeout_ms=self.timeout).read(
            container=container,
            options=KPIReadOptions(
                source="text_with_image",
                retry_page=self,
                context=lambda step: f"PublicInquiriesPage._read_kpi_value: read for measure_id={redact_read_error(measure_id)}, titles={redact_read_error(titles)}",
                read_visible=lambda node: self._visible_card_count(node, titles),
                read_image=lambda node: self._visible_measure_text(node, measure_id),
            ),
        )

    def _visible_card_count(self, container: Locator, titles: tuple[str, ...]) -> str | None:
        """Number painted for this card, taken from visible text in the widget."""
        runs = self._visible_svg_runs(container)
        found = self._count_after_title(runs, titles) if runs else None
        if found:
            return found
        body = self.retry_with_backoff(
            lambda _retry_step: (normalize_text(container.inner_text(timeout=1_000), rules=CELL_TEXT)),
            description=f"PublicInquiriesPage._visible_card_count: read for titles={redact_read_error(titles)}",
            retry_on=(PlaywrightError,),
        )
        lines = [line.strip() for line in re.split(r"[\r\n]+", body) if line.strip()]
        return self._count_after_title(lines, titles)

    def _visible_svg_runs(self, container: Locator) -> list[str]:
        """Visible SVG text runs inside the widget, in document order."""
        runs: list[str] = []
        nodes = container.locator("svg text").filter(visible=True)
        count = self.retry_with_backoff(
            lambda _retry_step: (nodes.count()),
            description=f"PublicInquiriesPage._visible_svg_runs: read for container={redact_read_error(container)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(min(count, 40)):
            node = nodes.nth(index)
            if not self._node_is_paintable(node):
                continue
            raw = self.retry_with_backoff(
                lambda _retry_step: (normalize_text(node.text_content(timeout=300) or "", rules=CELL_TEXT)),
                description=f"PublicInquiriesPage._visible_svg_runs: read for container={redact_read_error(container)}",
                retry_on=(PlaywrightError,),
            )
            compact = raw.replace("\u00a0", "").replace("\u202f", "").strip()
            if compact:
                runs.append(compact)
        return runs

    def _count_after_title(self, runs: list[str], titles: tuple[str, ...]) -> str | None:
        """First grouped integer after this card title and before the next card."""
        others = [
            title
            for _path, _measure, card_titles in self._KPI_SPECS
            for title in card_titles
            if title not in titles
        ]
        for index, run in enumerate(runs):
            matched = next((title for title in titles if title in run), None)
            if matched is None:
                continue
            parts = [run.split(matched, 1)[1]]
            for later in runs[index + 1 :]:
                if any(other in later for other in others):
                    break
                parts.append(later)
            for part in parts:
                match = re.search(r"\d[\d,]*", part.replace(" ", ""))
                if match and _COUNT_TOKEN.fullmatch(match.group(0)):
                    return match.group(0)
        return None

    def _visible_measure_text(self, container: Locator, measure_id: str) -> str | None:
        """Trailing count on a visible measure image inside the widget."""
        images = container.locator(f"img[aria-label*='{measure_id}']").filter(visible=True)
        count = self.retry_with_backoff(
            lambda _retry_step: (images.count()),
            description=f"PublicInquiriesPage._visible_measure_text: read for measure_id={redact_read_error(measure_id)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            image = images.nth(index)
            if not self._node_is_paintable(image):
                continue
            label = self.retry_with_backoff(
                lambda _retry_step: (normalize_text(image.get_attribute("aria-label") or "", rules=CELL_TEXT)),
                description=f"PublicInquiriesPage._visible_measure_text: read for measure_id={redact_read_error(measure_id)}",
                retry_on=(PlaywrightError,),
            )
            match = re.search(r"(\d[\d,]*)\s*\.?$", label)
            if match:
                return match.group(1)
        return None

    def _chart_title(self, chart_key: str) -> str | None:
        """Visible title for this chart.

        After a courtesy sub-tab click, the service question that belongs to
        that tab wins. A hidden copy of the other question does not.
        """
        titles = self._CHART_TITLES.get(chart_key, ())
        if chart_key == "service_reception":
            preferred = getattr(self, "_selected_satisfaction_question", None)
            if preferred:
                visible = self._visible_exact_title((preferred,))
                if visible is not None:
                    return visible
        return self._first_visible_title(titles)

    def _visible_exact_title(self, titles: tuple[str, ...]) -> str | None:
        """First title with a visible exact text node. Body text does not count."""
        frame = self._report_frame()
        for title in titles:
            locator = frame.get_by_text(title, exact=True).filter(visible=True)
            if self.retry_with_backoff(lambda _retry_step: (locator.count() == 0), description=f"PublicInquiriesPage._visible_exact_title: read for titles={redact_read_error(titles)}", retry_on=(PlaywrightError,)):
                continue
            if self._node_is_paintable(self._first_outside_tooltip(locator)):
                return title
        return None

    def _first_visible_title(self, titles: tuple[str, ...]) -> str | None:
        for title in titles:
            if self.phrase_is_visible(title, timeout_ms=800):
                return title
        return None

    def _read_category_chart(self, chart_key: str, label_field: str) -> list[dict]:
        title = self._chart_title(chart_key)
        if title is None:
            return []
        if chart_key == "platforms_breakdown":
            pointed = self._read_platform_below_title(title, label_field)
            if pointed:
                return pointed
        try:
            container = self._visual_container(title, charts_only=True)
            canvas = self.retry_with_backoff(
                lambda _retry_step: normalize_text(container.inner_text(timeout=2_000), rules=CELL_TEXT),
                description=f"PublicInquiriesPage._read_category_chart: read for title={redact_read_error(title)}",
                retry_on=(PlaywrightError,),
            )
            rows = self._charts.read_rows(container, name=title)
        except (ReadError, LoadTimeoutError):
            raise
        except (Error, PlaywrightTimeoutError, AssertionError) as exc:
            raise ReadError(
                f"PublicInquiriesPage._read_category_chart: read failed for title={redact_read_error(title)}: "
                f"{type(exc).__name__}: {redact_read_error(exc)}"
            ) from exc
        mapped: list[dict] = []
        for row in rows:
            item = self._map_category_row(row, label_field)
            if item.get(label_field):
                mapped.append(item)
        self._fill_percentages_from_canvas(mapped, label_field, canvas)
        return mapped

    def _map_category_row(self, row: dict[str, str], label_field: str) -> dict:
        """Map one Show-as-a-table row onto label, count, and percentage."""
        label_aliases = {
            "platform": ("פלטפורמה", "מדיה", "ערוץ", "Platform"),
            "language": ("שפה", "Language"),
            "type": ("סוג", "Type"),
            "topic": ("נושא", "Topic", "ConversationLabels"),
            "level": ("רמה", "תשובה", "Level"),
            "channel": ("ערוץ", "ערוץ יצירת קשר", "Channel"),
        }
        header_map = {
            label_field: label_aliases.get(label_field, (label_field,)),
            "count": ("כמות", "מספר", "ספירה", "Count", "פניות", "#CountTicketLabelID"),
            "percentage": ("אחוז", "Percentage", "%"),
        }
        item = {label_field: "", "count": "", "percentage": ""}
        for header, value in row.items():
            field = self._field_for_header(header, header_map)
            if field and not item[field]:
                item[field] = normalize_text(value, rules=CELL_TEXT)
        cells = [normalize_text(value, rules=CELL_TEXT) for value in row.values() if normalize_text(value, rules=CELL_TEXT)]
        for cell in cells:
            combined = re.search(
                r"(\d[\d,]*)\s*\(\s*(\d+(?:[.,]\d+)?%)\s*\)",
                cell,
            )
            if combined:
                if not item["count"]:
                    item["count"] = combined.group(1)
                if not item["percentage"]:
                    item["percentage"] = combined.group(2)
            if not item["percentage"] and "%" in cell:
                item["percentage"] = cell.replace(" ", "")
            elif not item["count"] and re.fullmatch(r"-?\d[\d,]*", cell.replace(" ", "")):
                item["count"] = cell
            elif not item[label_field]:
                item[label_field] = cell
        if item["percentage"]:
            item["percentage"] = item["percentage"].replace(" ", "")
        if not item["percentage"]:
            item.pop("percentage")
        if not item["count"]:
            item.pop("count")
        return item

    def _fill_percentages_from_canvas(
        self, items: list[dict], label_field: str, canvas: str
    ) -> None:
        """Copy ``N (P%)`` from the visual when the data table has no percent column."""
        flat = re.sub(r"\s+", " ", canvas or "")
        if not flat:
            return
        pairs = [
            (match.group(1).replace(",", "").replace(" ", ""), match.group(2).replace(" ", ""))
            for match in _CANVAS_COUNT_PERCENT.finditer(flat)
        ]
        for item in items:
            if item.get("percentage"):
                continue
            digits = str(item.get("count", "")).replace(",", "").replace(" ", "")
            if not digits:
                continue
            for count, percentage in pairs:
                if count == digits:
                    item["percentage"] = percentage
                    break

    def _read_hourly_trend(self) -> dict:
        """Series names and hour labels. Point values are not part of the golden file."""
        title = self._first_visible_title(self._CHART_TITLES["requests_by_hour_trend"])
        if title is None:
            return {"series": [], "x_axis_labels": []}
        try:
            rows = self._charts.read_rows(
                self._visual_container(title, charts_only=True), name=title
            )
        except (ReadError, LoadTimeoutError):
            raise
        except (Error, PlaywrightTimeoutError, AssertionError) as exc:
            raise ReadError(
                f"PublicInquiriesPage._read_hourly_trend: read failed for title={redact_read_error(title)}: "
                f"{type(exc).__name__}: {redact_read_error(exc)}"
            ) from exc
        return self._hourly_from_rows(rows)

    def _hourly_from_rows(self, rows: list[dict[str, str]]) -> dict:
        headers: list[str] = []
        for row in rows:
            for key in row:
                if key not in headers:
                    headers.append(key)
        time_header = None
        for header in headers:
            hits = sum(
                1 for row in rows if _HOUR_LABEL.fullmatch(normalize_text(row.get(header, ""), rules=CELL_TEXT))
            )
            if hits and hits >= max(1, len(rows) // 2):
                time_header = header
                break
        labels: list[str] = []
        if time_header is not None:
            for row in rows:
                label = normalize_text(row.get(time_header, ""), rules=CELL_TEXT)
                if _HOUR_LABEL.fullmatch(label):
                    hour, minute = label.split(":", 1)
                    label = f"{int(hour):02d}:{minute}"
                if label and label not in labels and _HOUR_LABEL.fullmatch(label):
                    labels.append(label)
            series = [
                header
                for header in headers
                if header and header != time_header and not _HOUR_LABEL.fullmatch(normalize_text(header, rules=CELL_TEXT))
            ]
        else:
            series = []
        return {
            "series": [{"name": name} for name in series],
            "x_axis_labels": labels,
        }

    def _read_surveys_summary(self) -> dict:
        summary: dict = {}
        for section, titles in self._SURVEY_SECTIONS.items():
            title = self._first_visible_title(titles)
            text = self._survey_section_text(title) if title is not None else ""
            block: dict[str, str] = {}
            for field, labels in self._SURVEY_LABELS.items():
                if section == "quality_control" and field in ("surveys_sent", "surveys_filled"):
                    continue
                if section != "quality_control" and field in (
                    "valid_calls_checked",
                    "validity_percentage",
                ):
                    continue
                value = self._value_after_label(text, labels)
                if value is None and title is not None:
                    value = self._metric_near_label(labels, title)
                if value is not None:
                    block[field] = value
            if block:
                summary[section] = block
        return summary

    def _metric_near_label(self, labels: tuple[str, ...], anchor: str) -> str | None:
        """Value painted under a survey label. The number often sits in a sibling visual."""
        frame = self._report_frame()
        anchor_box = self.retry_with_backoff(
            lambda _retry_step: (self._first_outside_tooltip(
                frame.get_by_role(
                    "heading", name=re.compile(re.escape(anchor))
                ).filter(visible=True)
            ).bounding_box()),
            description=f"PublicInquiriesPage._metric_near_label: read for labels={redact_read_error(labels)}",
            retry_on=(PlaywrightError,),
        )
        if anchor_box is None:
            anchor_box = self.retry_with_backoff(
                lambda _retry_step: (self._first_outside_tooltip(
                    frame.get_by_text(anchor, exact=False).filter(visible=True)
                ).bounding_box()),
                description=f"PublicInquiriesPage._metric_near_label: read for labels={redact_read_error(labels)}",
                retry_on=(PlaywrightError,),
            )
        if anchor_box is None:
            return None
        best_value = None
        best_distance = None
        for label in sorted(labels, key=len, reverse=True):
            nodes = frame.get_by_text(label, exact=True).filter(visible=True)
            count = self.retry_with_backoff(
                lambda _retry_step: (nodes.count()),
                description=f"PublicInquiriesPage._metric_near_label: read for labels={redact_read_error(labels)}",
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                label_node = nodes.nth(index)
                if not self._node_is_paintable(label_node):
                    continue
                box = self.retry_with_backoff(
                    lambda _retry_step: (label_node.bounding_box()),
                    description=f"PublicInquiriesPage._metric_near_label: read for labels={redact_read_error(labels)}",
                    retry_on=(PlaywrightError,),
                )
                if box is None:
                    continue
                # A label above this heading belongs to the previous card.
                dy = box["y"] - anchor_box["y"]
                if dy < -30:
                    continue
                distance = dy + abs(box["x"] - anchor_box["x"])
                if distance > 320:
                    continue
                if best_distance is not None and distance >= best_distance:
                    continue
                value = self._metric_under_box(label_node)
                if not value:
                    continue
                best_distance = distance
                best_value = value
        return best_value

    def _metric_under_box(self, label_node: Locator) -> str | None:
        """Short metric painted just under a label. Both boxes are measured in the iframe."""
        hits = self.retry_with_backoff(
            lambda _retry_step: (label_node.evaluate(
                """(el) => {
                    const label = el.getBoundingClientRect();
                    const labelCenter = label.x + label.width / 2;
                    const labelBottom = label.y + label.height;
                    const hidden = (node) => {
                        if (!node || node.getAttribute("aria-hidden") === "true") return true;
                        if (node.getAttribute("role") === "tooltip" || node.closest("[role='tooltip']")) return true;
                        const style = window.getComputedStyle(node);
                        if (style.display === "none" || style.visibility === "hidden") return true;
                        const rect = node.getBoundingClientRect();
                        return rect.width < 2 || rect.height < 2;
                    };
                    const hits = [];
                    const root = el.ownerDocument.body;
                    for (const node of root.querySelectorAll('*')) {
                        if (hidden(node)) continue;
                        const text = (node.innerText || '').trim();
                        if (!text || text.length > 24 || text.includes('\\n')) continue;
                        if (!/^(\\d[\\d,]*|לא ידוע|אין מידע)$/.test(text)) continue;
                        const rect = node.getBoundingClientRect();
                        if (rect.width < 2 || rect.height < 2) continue;
                        const center = rect.x + rect.width / 2;
                        const dy = rect.y - labelBottom;
                        if (Math.abs(center - labelCenter) > 80) continue;
                        if (dy < -30 || dy > 70) continue;
                        hits.push({text, dy});
                    }
                    return hits;
                }"""
            )),
            description=f"PublicInquiriesPage._metric_under_box: read for label_node={redact_read_error(label_node)}",
            retry_on=(PlaywrightError,),
        )
        if not hits:
            return None
        hits.sort(key=lambda item: item["dy"] if item["dy"] >= 0 else 1_000 + abs(item["dy"]))
        return str(hits[0]["text"])

    def _value_after_label(self, text: str, labels: tuple[str, ...]) -> str | None:
        """Metric on the label's line, the next line, or the previous line."""
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        ordered = tuple(sorted(labels, key=len, reverse=True))
        for index, line in enumerate(lines):
            for label in ordered:
                if label not in line:
                    continue
                rest = line.split(label, 1)[-1].strip(" :|-")
                if _looks_like_metric(rest):
                    return rest
                if index + 1 < len(lines) and _looks_like_metric(lines[index + 1]):
                    return lines[index + 1]
                if index > 0 and _looks_like_metric(lines[index - 1]):
                    return lines[index - 1]
                break
        return None

    def _read_grid(self, header_map: dict[str, tuple[str, ...]]) -> list[dict]:
        """Read the on-canvas grid, or open Show as a table when that grid has no rows.

        Column headers plus data cells are read in place, so the cell context
        menu is never opened on a table that is already visible. Show as a
        table is the fallback. After it opens, Back to report always runs.
        Headers with zero data cells are an empty table. A visual with no
        headers and no table raises.
        """
        name = "feedback grid" if "survey_sent_time" in header_map else "investigation grid"
        host = self._grid_read_host(header_map, name)
        self._settle_grid_host(host)
        self._poll_grid_data(host)
        grid = self._on_canvas_grid(host, header_map)
        state = self._grid_state(grid) if grid is not None else {"headers": 0, "data": False}
        # A body that paints fewer cells than column headers, or that still
        # scrolls sideways, is not the full table. Show as a table is that read.
        if (
            grid is not None
            and state["data"]
            and self._canvas_rows_complete(grid)
            and not self._horizontally_virtualized(grid)
        ):
            rows = self._collect_grid_rows(grid)
        elif int(state["headers"]) > 0:
            rows = self._read_via_show_as_table(host, name)
        else:
            rows = self._read_via_show_as_table(host, name)
        mapped = self._map_table_rows(rows, header_map)
        if not mapped:
            pivot = self._map_table_rows(self._read_pivot_body(host), header_map)
            if pivot:
                mapped = pivot
        self._wait_until_ready(self._current_screen_id)
        return mapped

    def _grid_read_host(self, header_map: dict[str, tuple[str, ...]], name: str) -> Locator:
        """Visual that owns this grid. Screen 4 is the survey-sent tableEx."""
        if "survey_sent_time" in header_map:
            return self._feedback_table_host()
        grid = self._visible_grid()
        if grid is None:
            raise AssertionError(f"{name!r} has no accessible table")
        return self._grid_visual_host(grid)

    def _settle_grid_host(self, host: Locator) -> None:
        """Scroll the visual into view and wait until its spinner is gone."""
        self.retry_with_backoff(
            lambda _retry_step: (host.scroll_into_view_if_needed(timeout=self.timeout)),
            description=f"PublicInquiriesPage._settle_grid_host: read for host={redact_read_error(host)}",
            retry_on=(PlaywrightError,),
        )
        for scope in (host, self._report_frame()):
            spinner = scope.locator("[class*='spinner'], [aria-busy='true']").filter(
                visible=True
            )
            if self.retry_with_backoff(lambda _retry_step: (spinner.count() > 0), description=f"PublicInquiriesPage._settle_grid_host: read for host={redact_read_error(host)}", retry_on=(PlaywrightError, AssertionError,)):
                expect(spinner.first).to_be_hidden(timeout=self.timeout)

    def _poll_grid_data(self, node: Locator, timeout_ms: int = 4000) -> None:
        """Wait until a data cell is painted. A header-only body stays header-only.

        Each pass evaluates the live locator, so a grid Power BI replaces is
        the node inspected next. The wait is the next paint, bounded by a few
        seconds. ``.mid-viewport`` box height is not treated as a row. When
        the budget ends, return and leave a header-only body header-only.
        """
        deadline = time.monotonic() + (timeout_ms / 1000)
        while True:
            if self.retry_with_backoff(lambda _retry_step: (node.evaluate(_GRID_PAINT_JS)), description=f"PublicInquiriesPage._poll_grid_data: read for node={redact_read_error(node)}, timeout_ms={redact_read_error(timeout_ms)}", retry_on=(PlaywrightError,)):
                return
            if time.monotonic() >= deadline:
                return
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return
            time.sleep(min(0.25, remaining))

    def _grid_state(self, node: Locator) -> dict:
        """Header count and whether a non-header cell has text."""
        raw = self.retry_with_backoff(
            lambda _retry_step: (node.evaluate(_GRID_DATA_JS)),
            description=f"PublicInquiriesPage._grid_state: read for node={redact_read_error(node)}",
            retry_on=(PlaywrightError,),
        )
        if not isinstance(raw, dict):
            return {"headers": 0, "data": False}
        return {"headers": int(raw.get("headers") or 0), "data": bool(raw.get("data"))}

    def _on_canvas_grid(
        self, host: Locator, header_map: dict[str, tuple[str, ...]]
    ) -> Locator | None:
        """Visible grid inside this visual whose headers match header_map."""
        best: Locator | None = None
        best_score = 0
        for role in ("grid", "table", "treegrid"):
            nodes = host.get_by_role(role)
            count = self.retry_with_backoff(
                lambda _retry_step: (nodes.count()),
                description=f"PublicInquiriesPage._on_canvas_grid: read for host={redact_read_error(host)}, header_map={redact_read_error(header_map)}",
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                candidate = nodes.nth(index)
                if self.retry_with_backoff(lambda _retry_step: (not candidate.is_visible()), description=f"PublicInquiriesPage._on_canvas_grid: read for host={redact_read_error(host)}, header_map={redact_read_error(header_map)}", retry_on=(PlaywrightError,)):
                    continue
                score = self._header_overlap(candidate, header_map)
                if score > best_score:
                    best = candidate
                    best_score = score
        if best is not None:
            return best
        if self._header_overlap(host, header_map) > 0:
            return host
        return None

    def _header_overlap(
        self, node: Locator, header_map: dict[str, tuple[str, ...]]
    ) -> int:
        """How many column headers map onto header_map."""
        raw = self.retry_with_backoff(
            lambda _retry_step: (node.get_by_role("columnheader").evaluate_all(
                "nodes => nodes.map(node => (node.innerText || '').trim())"
            )),
            description=f"PublicInquiriesPage._header_overlap: read for node={redact_read_error(node)}, header_map={redact_read_error(header_map)}",
            retry_on=(PlaywrightError,),
        )
        count = 0
        for text in raw:
            if self._field_for_header(normalize_text(str(text).split("\n", 1)[0], rules=CELL_TEXT), header_map):
                count += 1
        return count

    def _canvas_rows_complete(self, grid: Locator) -> bool:
        """True when a visible data row has a cell for every column header."""
        return self.retry_with_backoff(
            lambda _retry_step: (bool(
                grid.evaluate(
                    """(el) => {
                      const headers = el.querySelectorAll("[role='columnheader']").length;
                      if (!headers) return false;
                      let maxCells = 0;
                      for (const row of el.querySelectorAll("[role='row']")) {
                        const cells = row.querySelectorAll(
                          "[role='rowheader'], [role='gridcell'], [role='cell'], td"
                        ).length;
                        if (cells > maxCells) maxCells = cells;
                      }
                      return maxCells >= headers;
                    }"""
                )
            )),
            description=f"PublicInquiriesPage._canvas_rows_complete: read for grid={redact_read_error(grid)}",
            retry_on=(PlaywrightError,),
        )

    def _horizontally_virtualized(self, grid: Locator) -> bool:
        """True when a column is outside the painted viewport."""
        return self.retry_with_backoff(
            lambda _retry_step: (bool(
                grid.evaluate(
                    """(el) => {
                      const nodes = [el, ...el.querySelectorAll("*")];
                      return nodes.some((node) => node.scrollWidth - node.clientWidth > 8);
                    }"""
                )
            )),
            description=f"PublicInquiriesPage._horizontally_virtualized: read for grid={redact_read_error(grid)}",
            retry_on=(PlaywrightError,),
        )

    def _collect_grid_rows(self, grid: Locator) -> list[dict[str, str]]:
        """Virtualized rows. Each cell stays on its own row band and column."""
        self._row_key_state = RowKeyState()
        rows = collect_virtualized_rows(
            grid,
            self._visible_grid_rows,
            self._grid_row_id,
            timeout_ms=self.timeout,
        )
        if rows:
            return [project_bound_row(row) for row in rows]
        return self._read_pivot_body(grid)

    def _visible_grid_rows(self, grid: Locator) -> list[dict[str, str]]:
        """One viewport. In-view empty cells are locked so a later pass cannot fill them."""
        raw = self.retry_with_backoff(
            lambda _retry_step: (grid.evaluate(_GRID_CELLS_JS)),
            description=f"PublicInquiriesPage._visible_grid_rows: read for grid={redact_read_error(grid)}",
            retry_on=(PlaywrightError,),
        )
        if not isinstance(raw, dict):
            return []
        return bind_viewport(raw, self._row_key_state)

    def _grid_row_id(self, row: dict[str, str]) -> str:
        """Content-Y band, or aria-rowindex while that index stays on one band.

        A repeated aria-rowindex, chat id, or other cell text is not a row id.
        An empty id is skipped by the collector instead of joining another row.
        """
        return normalize_text(str(row.get("\x00row") or ""), rules=CELL_TEXT)

    def _read_via_show_as_table(self, host: Locator, name: str) -> list[dict[str, str]]:
        """Open Show as a table, read it, and always return to the report."""
        opened = False
        error: Exception | None = None
        rows: list[dict[str, str]] = []
        try:
            self._open_show_as_table(host, name)
            opened = True
            self._wait_for_back_button(name)
            export = self._export_grid() or host
            self._poll_grid_data(export)
            export = self._export_grid() or export
            state = self._grid_state(export)
            if state["data"]:
                rows = self._collect_grid_rows(export)
            elif int(state["headers"]) > 0:
                rows = []
            else:
                raise AssertionError(f"{name!r} has no accessible table")
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as exc:
            error = exc
            if not opened:
                try:
                    self._dismiss_menu()
                except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                    # Cleanup: dismissing the menu must not replace the original read failure.
                    handle_cleanup_error(cleanup_error, f"PublicInquiriesPage._read_via_show_as_table: cleanup for {name!r}")
        finally:
            if opened:
                try:
                    self._back_to_report(name)
                except (PlaywrightError, AssertionError) as leave_exc:
                    # Cleanup: return to the report while preserving any original read error.
                    if error is None:
                        error = ReadError(
                            f"PublicInquiriesPage._read_via_show_as_table: cleanup failed for {name!r}: "
                            f"{type(leave_exc).__name__}: {redact_read_error(leave_exc)}"
                        )
                        error.__cause__ = leave_exc
                    else:
                        error.add_note(
                            f"PublicInquiriesPage._read_via_show_as_table: cleanup failed for {name!r}: "
                            f"{type(leave_exc).__name__}: {redact_read_error(leave_exc)}"
                        )
        if error is not None:
            if isinstance(error, AssertionError):
                raise error
            raise AssertionError(f"{name!r} has no accessible table") from error
        return rows

    def _open_show_as_table(self, visual: Locator, name: str) -> None:
        """Open Show as a table without a single center-cell right-click.

        Order: header strip, 70% height, center, Shift+F10, then the visual
        header More options button. Labels are ``הצג כטבלה``, ``הצג טבלה``,
        and ``Show as a table``.
        """
        self.retry_with_backoff(
            lambda _retry_step: (visual.scroll_into_view_if_needed(timeout=self.timeout)),
            description=f"PublicInquiriesPage._open_show_as_table: read for name={redact_read_error(name)}",
            retry_on=(PlaywrightError,),
        )
        box = self.retry_with_backoff(
            lambda _retry_step: (visual.bounding_box()),
            description=f"PublicInquiriesPage._open_show_as_table: read for name={redact_read_error(name)}",
            retry_on=(PlaywrightError,),
        )
        if box is None:
            raise AssertionError(f"{name!r} has no box to right-click")
        gestures = (
            (box["x"] + box["width"] / 2, box["y"] + min(28, box["height"] * 0.08)),
            (box["x"] + box["width"] / 2, box["y"] + box["height"] * 0.7),
            (box["x"] + box["width"] / 2, box["y"] + box["height"] / 2),
        )
        for x, y in gestures:
            self.page.mouse.click(x, y, button="right")
            if self._click_show_table():
                return
            self._dismiss_menu()
        try:
            visual.click(
                position={
                    "x": max(8, box["width"] / 2),
                    "y": max(8, min(24, box["height"] * 0.08)),
                },
                force=True,
                timeout=3000,
            )
            self.page.keyboard.press("Shift+F10")
            if self._click_show_table():
                return
            self._dismiss_menu()
        except Error as menu_error:
            # Alternative menu gestures open the same table; the caller fails if none succeeds.
            if self.page.is_closed() is True:
                raise ReadError(f'PublicInquiriesPage._open_show_as_table: open failed for {name!r}: browser closed') from menu_error
            pass
        more = visual.get_by_role("button", name=re.compile(r"אפשרויות|More options"))
        for x in (box["x"] + 18, box["x"] + max(18, box["width"] - 18)):
            self.page.mouse.move(x, box["y"] + 14)
            try:
                if more.count() > 0:
                    more.first.click(force=True, timeout=2000)
                    if self._click_show_table():
                        return
            except Error as menu_error:
                # Alternative menu gestures open the same table; the caller fails if none succeeds.
                if self.page.is_closed() is True:
                    raise ReadError(f'PublicInquiriesPage._open_show_as_table: open failed for {name!r}: browser closed') from menu_error
                pass
        try:
            visual.hover(timeout=2000)
            button = visual.locator(
                "[class*='visualHeader'] button, [class*='vcHeader'] button, "
                "[class*='visualTitle'] button"
            ).filter(visible=True)
            if button.count() > 0:
                button.first.click(timeout=2000)
                if self._click_show_table():
                    return
                self._dismiss_menu()
        except Error as menu_error:
            # Alternative menu gestures open the same table; the caller fails if none succeeds.
            if self.page.is_closed() is True:
                raise ReadError(f'PublicInquiriesPage._open_show_as_table: open failed for {name!r}: browser closed') from menu_error
            pass
        raise AssertionError(f"{name!r} has no show-as-table menu item")

    def _click_show_table(self) -> bool:
        """Click whichever frame painted Show as a table."""
        try:
            self._report_frame().get_by_text(_SHOW_TABLE_PATTERN).filter(
                visible=True
            ).first.wait_for(state="visible", timeout=800)
        except PlaywrightTimeoutError as exc:
            # The menu item may be absent in this frame or appear in another frame.
            # The following scan checks every frame and the main page.
            if self.page.is_closed() is True:
                raise ReadError(
                    "PublicInquiriesPage._click_show_table: wait failed for Show as a table: browser closed"
                ) from exc
        except Error as exc:
            raise ReadError(
                f"PublicInquiriesPage._click_show_table: wait failed for Show as a table: "
                f"{type(exc).__name__}: {redact_read_error(exc)}"
            ) from exc
        for root in list(self.page.frames) + [self.page]:
            finders = (
                root.get_by_role("menuitem", name=_SHOW_TABLE_PATTERN),
                root.get_by_role("button", name=_SHOW_TABLE_PATTERN),
                root.get_by_text(_SHOW_TABLE_PATTERN),
            )
            for finder in finders:
                item = finder.filter(visible=True)
                try:
                    if item.count() == 0:
                        continue
                    item.first.click(timeout=2000)
                    return True
                except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                    if isinstance(read_error, (ReadError, LoadTimeoutError)):
                        raise
                    raise ReadError(f"PublicInquiriesPage._click_show_table: read for item: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        return False

    def _dismiss_menu(self) -> None:
        """Close a context menu that did not offer Show as a table."""
        self.dismiss_overlay(
            options=OverlayOptions(
                escape_count=1,
                click_backdrop=False,
                cleanup_errors=True,
                diagnostic="PublicInquiriesPage._dismiss_menu: read for _dismiss_menu",
            )
        )

    def _export_grid(self) -> Locator | None:
        """Visible grid in the Show as a table view. A data grid wins."""
        best: Locator | None = None
        best_headers = 0
        best_data = False
        for root in (self._report_frame(), self.page):
            for role in ("grid", "table", "treegrid"):
                nodes = root.get_by_role(role)
                count = self.retry_with_backoff(
                    lambda _retry_step: (nodes.count()),
                    description='PublicInquiriesPage._export_grid: read for nodes',
                    retry_on=(PlaywrightError,),
                )
                for index in range(count):
                    candidate = nodes.nth(index)
                    if self.retry_with_backoff(lambda _retry_step: (not candidate.is_visible()), description='PublicInquiriesPage._export_grid: read for candidate', retry_on=(PlaywrightError,)):
                        continue
                    state = self._grid_state(candidate)
                    headers = int(state["headers"])
                    if headers <= 0:
                        continue
                    if state["data"] and not best_data:
                        best = candidate
                        best_headers = headers
                        best_data = True
                        continue
                    if best_data:
                        continue
                    if headers > best_headers:
                        best = candidate
                        best_headers = headers
        return best

    def _wait_for_back_button(self, name: str) -> None:
        """Wait until Back to report is visible. That means the data view is open."""
        deadline = time.monotonic() + (self.timeout / 1000)
        while time.monotonic() < deadline:
            if self._find_back_button() is not None:
                return
            self.retry_with_backoff(
                lambda _retry_step: (self._report_frame().locator("body").evaluate(
                    "() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)))"
                )),
                description=f"PublicInquiriesPage._wait_for_back_button: read for name={redact_read_error(name)}",
                retry_on=(PlaywrightError,),
            )
        raise AssertionError(
            f"{name}: 'חזרה לדוח' was not visible after Show as a table"
        )

    def _find_back_button(self) -> Locator | None:
        """Smallest visible Back to report control. A long paragraph is not it."""
        for root in list(self.page.frames) + [self.page]:
            for finder in (
                root.get_by_role("button", name=_BACK_TO_REPORT_PATTERN),
                root.get_by_text(_BACK_TO_REPORT_PATTERN),
            ):
                nodes = finder.filter(visible=True)
                count = self.retry_with_backoff(
                    lambda _retry_step: (min(nodes.count(), 6)),
                    description='PublicInquiriesPage._find_back_button: read for nodes',
                    retry_on=(PlaywrightError,),
                )
                for index in range(count):
                    node = nodes.nth(index)
                    box = self.retry_with_backoff(
                        lambda _retry_step: (node.bounding_box()),
                        description='PublicInquiriesPage._find_back_button: read for node',
                        retry_on=(PlaywrightError,),
                    )
                    if box is None or box["width"] < 8 or box["height"] < 8:
                        continue
                    if box["width"] > 360 or box["height"] > 48:
                        continue
                    return node
        return None

    def _back_to_report(self, name: str) -> None:
        """Click Back to report and wait until that control is gone."""
        button = self._find_back_button()
        if button is None:
            return
        box = self.retry_with_backoff(
            lambda _retry_step: (button.bounding_box()),
            description=f"PublicInquiriesPage._back_to_report: read for name={redact_read_error(name)}",
            retry_on=(PlaywrightError,),
        )
        if box is not None:
            self.page.mouse.click(
                box["x"] + box["width"] / 2,
                box["y"] + box["height"] / 2,
            )
        else:
            button.click(timeout=2000)
        deadline = time.monotonic() + min(self.timeout, 8000) / 1000
        while time.monotonic() < deadline:
            if self._find_back_button() is None:
                return
            self.retry_with_backoff(
                lambda _retry_step: (self._report_frame().locator("body").evaluate(
                    "() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)))"
                )),
                description=f"PublicInquiriesPage._back_to_report: read for name={redact_read_error(name)}",
                retry_on=(PlaywrightError,),
            )
        if self._find_back_button() is not None:
            raise AssertionError(
                f"{name}: 'חזרה לדוח' stayed visible after Show as a table"
            )

    def _grid_visual_host(self, grid: Locator) -> Locator:
        """Smallest visual container around this grid, so the right-click hits it."""
        return find_visual_container(
            None,
            anchor=grid,
            options=VisualContainerOptions(
                selection="smallest",
                ancestor_paths=VISUAL_HOST_ANCESTORS,
                min_width=40,
                min_height=40,
                box_timeout_ms=500,
                accept=self._node_is_paintable,
                retry=True,
                context=lambda: f"PublicInquiriesPage._grid_visual_host: read for grid={redact_read_error(grid)}",
                missing="anchor",
            ),
            retry_page=self,
        )

    def _map_table_rows(
        self,
        rows: list[dict[str, str]],
        header_map: dict[str, tuple[str, ...]],
    ) -> list[dict]:
        """Map headers onto header_map. Identical scroll copies collapse. Distinct rows stay."""
        return map_bound_rows(rows, header_map)

    def _feedback_comments_header(self) -> Locator:
        """Visible survey-sent header. The live grid shows this column, not הערות."""
        frame = self._report_frame()
        by_name = frame.get_by_role("columnheader", name=_FEEDBACK_HEADER)
        by_text = frame.get_by_text("שליחת הסקר", exact=False)
        return by_name.or_(by_text).filter(visible=True).first

    def _comments_header_visible(self) -> bool:
        """True when the screen 4 comments header is on screen."""
        return self.retry_with_backoff(
            lambda _retry_step: (self._feedback_comments_header().is_visible(timeout=2_000)),
            description='PublicInquiriesPage._comments_header_visible: read for self._feedback_comments_header()',
            retry_on=(PlaywrightError,),
        )

    def _feedback_table_host(self) -> Locator:
        """visual-tableEx that contains the survey-sent header."""
        frame = self._report_frame()
        hosts = (
            frame.locator("[class*='visual-tableEx']")
            .filter(has_text="שליחת הסקר")
            .filter(visible=True)
        )
        best: Locator | None = None
        best_area: float | None = None
        count = self.retry_with_backoff(
            lambda _retry_step: (hosts.count()),
            description='PublicInquiriesPage._feedback_table_host: read for hosts',
            retry_on=(PlaywrightError,),
        )
        for index in range(min(count, 6)):
            host = hosts.nth(index)
            box = self._paintable_box(host)
            if box is None or box["width"] < 160 or box["height"] < 80:
                continue
            area = box["width"] * box["height"]
            if best_area is None or area < best_area:
                best = host
                best_area = area
        if best is not None:
            return best
        return self._grid_visual_host(self._feedback_comments_header())

    def _read_pivot_body(self, host: Locator) -> list[dict[str, str]]:
        """Same row and column binding when the body has no role rows for the collector."""
        raw = self.retry_with_backoff(
            lambda _retry_step: (host.evaluate(_GRID_CELLS_JS)),
            description=f"PublicInquiriesPage._read_pivot_body: read for host={redact_read_error(host)}",
            retry_on=(PlaywrightError,),
        )
        if not isinstance(raw, dict):
            return []
        return [
            project_bound_row(row)
            for row in bind_viewport(raw, RowKeyState())
        ]

    def _field_for_header(
        self, header: str, header_map: dict[str, tuple[str, ...]]
    ) -> str | None:
        return _match_header_field(header, header_map)

    def _visible_grid(self) -> Locator | None:
        frame = self._report_frame()
        for role in ("grid", "table"):
            tables = frame.get_by_role(role)
            count = self.retry_with_backoff(
                lambda _retry_step: (tables.count()),
                description='PublicInquiriesPage._visible_grid: read for tables',
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                candidate = tables.nth(index)
                if self.retry_with_backoff(lambda _retry_step: (candidate.is_visible()), description='PublicInquiriesPage._visible_grid: read for candidate', retry_on=(PlaywrightError,)):
                    return candidate
        return None

    def _visual_container(self, title: str, *, charts_only: bool = False) -> Locator:
        """Smallest visual host that contains this title.

        Chart reads pass ``charts_only`` so a title chip under 160×80 and the
        report chrome are skipped. Courtesy tabs, survey-card spinners, and
        duration widgets keep the 40×40 host. Those widgets are smaller than
        a chart, and the duration reader already falls back to the report body
        when the host has no duration text.
        """
        if charts_only:
            return self._chart_visual_container(title)
        frame = self._report_frame()
        return find_visual_container(
            frame,
            title,
            options=VisualContainerOptions(
                selection="smallest",
                max_candidates=12,
                min_width=40,
                min_height=40,
                box_timeout_ms=500,
                accept=self._node_is_paintable,
                retry=True,
                context=lambda: f"PublicInquiriesPage._visual_container: read for title={redact_read_error(title)}",
                fallback=VisualContainerOptions(
                    lookup=("text", "group"),
                    ancestor_paths=VISUAL_HOST_ANCESTORS,
                    filter_anchor=self._first_outside_tooltip,
                    missing="anchor",
                ),
            ),
            retry_page=self,
        )

    def _chart_host_ok(self, host: Locator, title: str, *, geometric: bool) -> bool:
        """True when this host's own title is the requested chart.

        A parent whose body contains another chart title is skipped. A host
        whose text cannot be read is skipped.
        """
        requested: tuple[str, ...] = (title,)
        for aliases in self._CHART_TITLES.values():
            if title in aliases:
                requested = aliases
                break
        others: list[str] = []
        for aliases in self._CHART_TITLES.values():
            for alias in aliases:
                if alias in requested or len(alias) < 8:
                    continue
                others.append(alias)
        own_title = self.retry_with_backoff(
            lambda _retry_step: (displayed_title_text(host, retry_page=self)),
            description=f"PublicInquiriesPage._chart_host_ok: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        body_text, text_known = self.retry_with_backoff(lambda _retry_step: ((host.inner_text(timeout=1_000)), (True)), description=f"PublicInquiriesPage._chart_host_ok: read for title={redact_read_error(title)}", retry_on=(PlaywrightError,))
        return chart_host_matches(
            own_title,
            requested,
            body_text,
            tuple(others),
            text_known=text_known,
            geometric=geometric,
        )

    def _chart_visual_container(self, title: str) -> Locator:
        """Chart body for a title. Skips a title chip and the report chrome.

        A host that already contains measure digits stays, even when it is
        smaller than 160×80, when its own title is this chart. That is the
        message and hourly charts. A parent that also contains another chart
        title is skipped. A title chip with no digits is replaced by the
        smallest 160×80 host that matches this chart, or by the chart just
        under a detached title.
        """
        if title in self._CHART_TITLES["platforms_breakdown"]:
            plot = self._platform_plot(title) or self._plot_near_title(title)
            if plot is not None:
                return plot
        legacy = self._visual_container(title, charts_only=False)
        box = self._paintable_box(legacy)
        chrome = self._report_chrome_box()
        covers = box is not None and self._covers_report(box, chrome)
        enclosed = self._chart_enclosing_title(title, chrome)
        if enclosed is not None:
            return enclosed
        tight = self._tight_title_ancestor(title, chrome)
        if tight is not None:
            return tight
        if (
            box is not None
            and not covers
            and not self._is_title_chip(legacy, title)
            and self._chart_host_ok(legacy, title, geometric=False)
        ):
            return legacy
        sibling = self._chart_below_title(title, chrome)
        if sibling is not None and self._chart_host_ok(sibling, title, geometric=True):
            return sibling
        frame = self._report_frame()
        hosts = (
            frame.locator(TITLED_VISUAL_CONTAINERS)
            .filter(has_text=title)
            .filter(visible=True)
        )
        chart = self._smallest_chart_host(hosts, chrome, title=title, limit=12)
        if chart is not None:
            return chart
        titled = self._smallest_titled_host(hosts, chrome, title=title, limit=12)
        if titled is not None:
            return titled
        # A parent card still receives the click when no tighter host matches.
        # That is the message chart. The platform visual is chosen earlier.
        loose = self._smallest_chart_host(
            hosts, chrome, title=title, limit=12, strict=False
        )
        if loose is not None:
            return loose
        return legacy

    def _hosts_another_chart(self, host: Locator, title: str) -> bool:
        """True when this host also contains a different chart title.

        A parent card that holds the message chart and the platform title is
        not the platform visual. Short aliases that sit inside ``title`` do
        not count.
        """
        text = self.retry_with_backoff(
            lambda _retry_step: (normalize_text(host.inner_text(timeout=1_000), rules=CELL_TEXT)),
            description=f"PublicInquiriesPage._hosts_another_chart: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        for titles in self._CHART_TITLES.values():
            for other in titles:
                if len(other) < 8:
                    continue
                if other == title or other in title or title in other:
                    continue
                if other in text:
                    return True
        return False

    def _is_title_chip(self, host: Locator, title: str) -> bool:
        """True when the host is a title with no measure digits."""
        text = self.retry_with_backoff(
            lambda _retry_step: (normalize_text(host.inner_text(timeout=1_000), rules=CELL_TEXT)),
            description=f"PublicInquiriesPage._is_title_chip: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        collapsed = re.sub(r"\s+", " ", text).strip()
        if any(character.isdigit() for character in collapsed):
            return False
        return len(collapsed) <= len(title) + 80

    def _displayed_title_is(self, host: Locator, title: str) -> bool:
        """True when the host's own title is this chart, after whitespace collapse."""
        requested = (title,)
        for aliases in self._CHART_TITLES.values():
            if title in aliases:
                requested = aliases
                break
        own = self.retry_with_backoff(
            lambda _retry_step: (normalize_text(displayed_title_text(host, retry_page=self), rules=SPACE_TEXT)),
            description=f"PublicInquiriesPage._displayed_title_is: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        if not own:
            return False
        for alias in requested:
            text = normalize_text(alias, rules=SPACE_TEXT)
            if not text:
                continue
            if own == text or (len(text) >= 8 and text in own):
                return True
            if len(own) >= 8 and own in text:
                return True
        return False

    def _smallest_titled_host(
        self, hosts: Locator, chrome: dict | None, *, title: str, limit: int
    ) -> Locator | None:
        """Smallest host whose displayed title is this chart.

        Body text may mention a neighbor. The displayed title is what the
        click target is. A parent whose first heading is a different chart
        does not match.
        """
        best: Locator | None = None
        best_area: float | None = None
        count = self.retry_with_backoff(
            lambda _retry_step: (hosts.count()),
            description=f"PublicInquiriesPage._smallest_titled_host: read for hosts={redact_read_error(hosts)}, chrome={redact_read_error(chrome)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(min(count, limit)):
            host = hosts.nth(index)
            if not self._displayed_title_is(host, title):
                continue
            if self._is_title_chip(host, title):
                continue
            box = self._paintable_box(host)
            if box is None or self._covers_report(box, chrome):
                continue
            if box["width"] < 40 or box["height"] < 40:
                continue
            area = box["width"] * box["height"]
            if best_area is None or area < best_area:
                best = host
                best_area = area
        return best

    def _smallest_chart_host(
        self,
        hosts: Locator,
        chrome: dict | None,
        *,
        title: str,
        limit: int,
        strict: bool = True,
    ) -> Locator | None:
        """Smallest host at least 160×80 whose own title is this chart.

        ``strict`` false keeps the smallest chart-sized host that contains the
        title, including a parent card. That parent is the last resort.
        """
        best: Locator | None = None
        best_area: float | None = None
        count = self.retry_with_backoff(
            lambda _retry_step: (hosts.count()),
            description=f"PublicInquiriesPage._smallest_chart_host: read for hosts={redact_read_error(hosts)}, chrome={redact_read_error(chrome)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(min(count, limit)):
            host = hosts.nth(index)
            if strict and not self._chart_host_ok(host, title, geometric=False):
                continue
            box = self._paintable_box(host)
            if box is None or self._covers_report(box, chrome):
                continue
            if box["width"] < 160 or box["height"] < 80:
                continue
            area = box["width"] * box["height"]
            if best_area is None or area < best_area:
                best = host
                best_area = area
        return best

    def _read_platform_below_title(self, title: str, label_field: str) -> list[dict]:
        """Right-click under the platform title and read that plot's table.

        The parent visual also contains the message chart. A click on the
        parent hits the message chart. The point just under this title is the
        donut.
        """
        box = self._smallest_title_box(title)
        if box is None:
            return []
        x = box["x"] + box["width"] / 2
        opened = False
        rows: list[dict[str, str]] = []
        try:
            for extra in (8, 36, 90):
                self.page.mouse.click(x, box["y"] + box["height"] + extra, button="right")
                if self._click_show_table():
                    opened = True
                    break
                self._dismiss_menu()
            if not opened:
                return []
            self._wait_for_back_button(title)
            export = None
            deadline = time.monotonic() + 8
            while time.monotonic() < deadline:
                export = self._export_grid()
                if export is not None and self._grid_state(export).get("data"):
                    break
                time.sleep(0.25)
            if export is None:
                return []
            self._poll_grid_data(export)
            export = self._export_grid() or export
            if self._grid_state(export)["data"]:
                rows = self._collect_grid_rows(export)
        except (Error, PlaywrightTimeoutError, AssertionError) as exc:
            if not opened:
                try:
                    self._dismiss_menu()
                except (Error, ReadError, LoadTimeoutError) as cleanup_error:
                    # Cleanup: keep the original platform-table error.
                    handle_cleanup_error(cleanup_error, f"PublicInquiriesPage._read_platform_below_title: cleanup for {title!r}")
            if isinstance(exc, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(
                f"PublicInquiriesPage._read_platform_below_title: read failed for {title!r}: "
                f"{type(exc).__name__}: {redact_read_error(exc)}"
            ) from exc
        finally:
            if opened:
                try:
                    self._back_to_report(title)
                except (Error, PlaywrightTimeoutError, AssertionError) as cleanup_error:
                    # Cleanup: return to the report and preserve any original read error.
                    handle_cleanup_error(cleanup_error, f"PublicInquiriesPage._read_platform_below_title: cleanup for {title!r}")
        mapped: list[dict] = []
        for row in rows:
            item = self._map_category_row(row, label_field)
            if item.get(label_field):
                mapped.append(item)
        try:
            canvas = self._report_frame().locator("body").evaluate(
                """el => {
                  const parts = [];
                  const take = (node) => {
                    const text = (node.textContent || "").replace(/\\s+/g, " ").trim();
                    if (text) parts.push(text);
                  };
                  el.querySelectorAll("svg text, svg tspan").forEach(take);
                  return parts.join("\\n");
                }"""
            )
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"PublicInquiriesPage._read_platform_below_title: read for title={redact_read_error(title)}, label_field={redact_read_error(label_field)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        self._fill_percentages_from_canvas(mapped, label_field, normalize_text(str(canvas or ""), rules=CELL_TEXT))
        ratings = {"במידה רבה", "במידה בינונית", "במידה מועטה"}
        labels = {str(item.get(label_field)) for item in mapped}
        if not mapped or labels <= ratings:
            return []
        return mapped

    def _smallest_title_box(self, title: str) -> dict | None:
        """Smallest visible box that contains this title. A page-sized box is not a title."""
        visible = self._report_frame().get_by_text(title, exact=False).filter(visible=True)
        count = self.retry_with_backoff(
            lambda _retry_step: (visible.count()),
            description=f"PublicInquiriesPage._smallest_title_box: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        best = None
        best_area: float | None = None
        for index in range(min(count, 12)):
            box = self._paintable_box(visible.nth(index))
            if box is None or box["width"] < 8 or box["height"] < 8:
                continue
            area = box["width"] * box["height"]
            if area > 400 * 80:
                continue
            if best_area is None or area < best_area:
                best = box
                best_area = area
        return best

    def _platform_plot(self, title: str) -> Locator | None:
        """Donut plot whose text names the platforms and not the message chart.

        The shared parent contains both visuals. The plot is the smallest
        ancestor of an svg that mentions Whatsapp and a platform label.
        """
        frame = self._report_frame()
        plots = frame.locator("svg, canvas").filter(visible=True)
        count = self.retry_with_backoff(
            lambda _retry_step: (plots.count()),
            description=f"PublicInquiriesPage._platform_plot: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        best: Locator | None = None
        best_area: float | None = None
        for index in range(min(count, 30)):
            node = plots.nth(index)
            for _ in range(6):
                parent = node.locator("xpath=..")
                if self.retry_with_backoff(lambda _retry_step: (parent.count() == 0), description=f"PublicInquiriesPage._platform_plot: read for title={redact_read_error(title)}", retry_on=(PlaywrightError,)):
                    break
                box = self._paintable_box(parent)
                if box is None:
                    node = parent
                    continue
                if box["width"] > 900 or box["height"] > 700:
                    break
                text = self.retry_with_backoff(
                    lambda _retry_step: (normalize_text(parent.inner_text(timeout=800), rules=CELL_TEXT)),
                    description=f"PublicInquiriesPage._platform_plot: read for title={redact_read_error(title)}",
                    retry_on=(PlaywrightError,),
                )
                if "האם המידע שהתקבל סייע" in text:
                    break
                if "Whatsapp" in text and ("מוקד טלפוני" in text or "SMS" in text):
                    area = box["width"] * box["height"]
                    if best_area is None or area < best_area:
                        best = parent
                        best_area = area
                node = parent
        return best

    def _plot_near_title(self, title: str) -> Locator | None:
        """Plot just under this title, excluding a card that holds another chart.

        The platform title and the message chart share a parent. The donut
        plot does not. The click target is that plot's parent when the parent
        stays on this chart, otherwise the plot itself.
        """
        frame = self._report_frame()
        visible = frame.get_by_text(title, exact=False).filter(visible=True)
        count = self.retry_with_backoff(
            lambda _retry_step: (visible.count()),
            description=f"PublicInquiriesPage._plot_near_title: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        title_box = None
        title_area: float | None = None
        for index in range(min(count, 12)):
            node = visible.nth(index)
            box = self._paintable_box(node)
            if box is None or box["width"] < 8 or box["height"] < 8:
                continue
            area = box["width"] * box["height"]
            if title_area is None or area < title_area:
                title_box = box
                title_area = area
        if title_box is None or title_area is None or title_area > 400 * 80:
            return None
        plots = frame.locator("svg, canvas").filter(visible=True)
        count = self.retry_with_backoff(
            lambda _retry_step: (plots.count()),
            description=f"PublicInquiriesPage._plot_near_title: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        title_left = title_box["x"]
        title_right = title_left + title_box["width"]
        title_bottom = title_box["y"] + title_box["height"]
        best: Locator | None = None
        best_key: tuple[float, float] | None = None
        for index in range(min(count, 30)):
            plot = plots.nth(index)
            box = self._paintable_box(plot)
            if box is None or box["width"] < 40 or box["height"] < 40:
                continue
            overlap = min(title_right, box["x"] + box["width"]) - max(title_left, box["x"])
            if overlap < min(title_box["width"], box["width"]) * 0.4:
                continue
            gap = box["y"] - title_bottom
            if gap < -title_box["height"] or gap > 160:
                continue
            key = (abs(gap), box["width"] * box["height"])
            if best_key is None or key < best_key:
                best = plot
                best_key = key
        if best is None:
            return None
        parent = best.locator("xpath=..")
        parent_box = self._paintable_box(parent)
        if (
            parent_box is not None
            and parent_box["width"] >= 40
            and parent_box["height"] >= 40
            and parent_box["width"] <= 900
            and parent_box["height"] <= 700
            and not self._hosts_another_chart(parent, title)
        ):
            return parent
        return best

    def _tight_title_ancestor(self, title: str, chrome: dict | None) -> Locator | None:
        """Smallest ancestor of the title that is one chart and not a title chip.

        The visual class is not required. Walking stops at the first ancestor
        whose text also contains a different chart title.
        """
        frame = self._report_frame()
        visible = frame.get_by_text(title, exact=False).filter(visible=True)
        if self.retry_with_backoff(lambda _retry_step: (visible.count() == 0), description=f"PublicInquiriesPage._tight_title_ancestor: read for title={redact_read_error(title)}", retry_on=(PlaywrightError,)):
            return None
        node = self._first_outside_tooltip(visible)
        best: Locator | None = None
        best_area: float | None = None
        for _ in range(10):
            parent = node.locator("xpath=..")
            if self.retry_with_backoff(lambda _retry_step: (parent.count() == 0), description=f"PublicInquiriesPage._tight_title_ancestor: read for title={redact_read_error(title)}", retry_on=(PlaywrightError,)):
                break
            box = self._paintable_box(parent)
            if box is not None and self._covers_report(box, chrome):
                break
            if self._hosts_another_chart(parent, title):
                break
            if (
                box is not None
                and box["width"] >= 160
                and box["height"] >= 80
                and not self._is_title_chip(parent, title)
            ):
                area = box["width"] * box["height"]
                if best_area is None or area < best_area:
                    best = parent
                    best_area = area
            node = parent
        return best

    def _chart_enclosing_title(self, title: str, chrome: dict | None) -> Locator | None:
        """Smallest chart-sized visual whose box contains this title.

        The title sits inside the visual, so a host that starts above the
        title is still the chart. A parent that also contains another chart
        title is skipped. A title chip is smaller than 160×80 and is skipped.
        """
        frame = self._report_frame()
        visible = frame.get_by_text(title, exact=False).filter(visible=True)
        if self.retry_with_backoff(lambda _retry_step: (visible.count() == 0), description=f"PublicInquiriesPage._chart_enclosing_title: read for title={redact_read_error(title)}", retry_on=(PlaywrightError,)):
            return None
        title_node = self._first_outside_tooltip(visible)
        title_box = self.retry_with_backoff(
            lambda _retry_step: (title_node.bounding_box(timeout=500)),
            description=f"PublicInquiriesPage._chart_enclosing_title: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        if title_box is None:
            return None
        hosts = frame.locator(
            "[class*='visualContainer'], [class*='visual-container']"
        ).filter(visible=True)
        count = self.retry_with_backoff(
            lambda _retry_step: (hosts.count()),
            description=f"PublicInquiriesPage._chart_enclosing_title: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        title_left = title_box["x"]
        title_top = title_box["y"]
        title_right = title_left + title_box["width"]
        title_bottom = title_top + title_box["height"]
        best: Locator | None = None
        best_area: float | None = None
        for index in range(min(count, 40)):
            host = hosts.nth(index)
            box = self._paintable_box(host)
            if box is None or self._covers_report(box, chrome):
                continue
            if box["width"] < 160 or box["height"] < 80:
                continue
            if box["x"] > title_left + 4 or box["y"] > title_top + 4:
                continue
            if box["x"] + box["width"] < title_right - 4:
                continue
            if box["y"] + box["height"] < title_bottom - 4:
                continue
            if self._hosts_another_chart(host, title):
                continue
            area = box["width"] * box["height"]
            if best_area is None or area < best_area:
                best = host
                best_area = area
        return best

    def _chart_below_title(self, title: str, chrome: dict | None) -> Locator | None:
        """Chart-sized visual just under a detached title, overlapping it on x."""
        frame = self._report_frame()
        visible = frame.get_by_text(title, exact=False).filter(visible=True)
        if self.retry_with_backoff(lambda _retry_step: (visible.count() == 0), description=f"PublicInquiriesPage._chart_below_title: read for title={redact_read_error(title)}", retry_on=(PlaywrightError,)):
            return None
        title_node = self._first_outside_tooltip(visible)
        title_box = self.retry_with_backoff(
            lambda _retry_step: (title_node.bounding_box(timeout=500)),
            description=f"PublicInquiriesPage._chart_below_title: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        if title_box is None:
            return None
        hosts = frame.locator(
            "[class*='visualContainer'], [class*='visual-container']"
        ).filter(visible=True)
        count = self.retry_with_backoff(
            lambda _retry_step: (hosts.count()),
            description=f"PublicInquiriesPage._chart_below_title: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        title_bottom = title_box["y"] + title_box["height"]
        title_left = title_box["x"]
        title_right = title_left + title_box["width"]
        best: Locator | None = None
        best_key: tuple[float, float] | None = None
        for index in range(min(count, 40)):
            host = hosts.nth(index)
            box = self._paintable_box(host)
            if box is None or self._covers_report(box, chrome):
                continue
            if box["width"] < 160 or box["height"] < 80:
                continue
            if self._hosts_another_chart(host, title):
                continue
            overlap = min(title_right, box["x"] + box["width"]) - max(title_left, box["x"])
            if overlap < min(title_box["width"], box["width"]) * 0.5:
                continue
            gap = box["y"] - title_bottom
            if gap < -8 or gap > 80:
                continue
            key = (abs(gap), box["width"] * box["height"])
            if best_key is None or key < best_key:
                best = host
                best_key = key
        return best

    def _paintable_box(self, host: Locator) -> dict | None:
        """Bounding box of a painted node, or None when it cannot be measured."""
        if not self._node_is_paintable(host):
            return None
        box = self.retry_with_backoff(
            lambda _retry_step: (host.bounding_box(timeout=500)),
            description=f"PublicInquiriesPage._paintable_box: read for host={redact_read_error(host)}",
            retry_on=(PlaywrightError,),
        )
        if box is None or box["width"] < 1 or box["height"] < 1:
            return None
        return box

    def _report_chrome_box(self) -> dict | None:
        """Report iframe body box. Used to reject a host that wraps the page."""
        return self.retry_with_backoff(
            lambda _retry_step: (self._report_frame().locator("body").bounding_box(timeout=500)),
            description="PublicInquiriesPage._report_chrome_box: read for self._report_frame().locator('body')",
            retry_on=(PlaywrightError,),
        )

    def _covers_report(self, box: dict, chrome: dict | None) -> bool:
        """True when this host is the report chrome rather than one visual.

        A scrolled iframe body is taller than the visual, so a width-and-height
        floor is required. Chart bodies on this report stay under 1200px wide.
        """
        if box["width"] >= 1200 and box["height"] >= 600:
            return True
        if chrome and chrome.get("width") and chrome.get("height"):
            return (
                box["width"] >= chrome["width"] * 0.85
                and box["height"] >= chrome["height"] * 0.7
            )
        return False

    def _visible_block_text(self, node: Locator) -> str:
        """Visible text of one node, skipping tooltips and aria-hidden descendants."""
        raw = self.retry_with_backoff(
            lambda _retry_step: (node.evaluate(
                """el => {
                    const hidden = (current) => {
                        if (!current || current.nodeType !== 1) return false;
                        if (current.getAttribute("aria-hidden") === "true") return true;
                        if (current.getAttribute("role") === "tooltip" || current.closest("[role='tooltip']")) return true;
                        const style = window.getComputedStyle(current);
                        return style.display === "none" || style.visibility === "hidden";
                    };
                    const parts = [];
                    const walk = (current) => {
                        if (current.nodeType === 3) {
                            const text = (current.textContent || "").replace(/\\s+/g, " ").trim();
                            if (text) parts.push(text);
                            return;
                        }
                        if (current.nodeType !== 1 || hidden(current)) return;
                        for (const child of current.childNodes) walk(child);
                    };
                    if (hidden(el)) return "";
                    for (const child of el.childNodes) walk(child);
                    return parts.join("\\n");
                }"""
            )),
            description=f"PublicInquiriesPage._visible_block_text: read for node={redact_read_error(node)}",
            retry_on=(PlaywrightError,),
        )
        return normalize_text(str(raw or ""), rules=CELL_TEXT)

    def _survey_section_text(self, title: str) -> str:
        """Card text for one survey block, including both metric lines."""
        frame = self._report_frame()
        node = self._first_outside_tooltip(
            frame.get_by_role(
                "heading", name=re.compile(re.escape(title))
            ).filter(visible=True)
        )
        current = next(
            (aliases for aliases in self._SURVEY_SECTIONS.values() if title in aliases),
            (title,),
        )
        others = [
            alias
            for aliases in self._SURVEY_SECTIONS.values()
            for alias in aliases
            if alias not in current
        ]
        chosen = ""
        scoped = ""
        for _ in range(8):
            chosen = self.retry_with_backoff(
                lambda _retry_step: (self._visible_block_text(node)),
                description=f"PublicInquiriesPage._survey_section_text: read for title={redact_read_error(title)}",
                retry_on=(PlaywrightError,),
            )
            if any(other in chosen for other in others):
                break
            scoped = chosen
            has_pair = ("מולאו" in chosen and "נשלחו" in chosen) or (
                "נבדקו" in chosen and "אחוז" in chosen
            )
            has_value = bool(re.search(r"\d", chosen)) or "לא ידוע" in chosen or "אין מידע" in chosen
            parent = node.locator("xpath=..")
            if self.retry_with_backoff(lambda _retry_step: (parent.count() == 0), description=f"PublicInquiriesPage._survey_section_text: read for title={redact_read_error(title)}", retry_on=(PlaywrightError,)):
                break
            node = parent
            if has_pair and has_value and re.search(r"\d", chosen):
                return chosen
        return scoped

    def _slicer_control(self, slicer_id: str) -> Locator | None:
        aliases = self._SLICER_ALIASES.get(slicer_id)
        if not aliases:
            return None
        frame = self._report_frame()
        for name in aliases:
            locator = frame.get_by_role("combobox", name=name, exact=True)
            if self.retry_with_backoff(lambda _retry_step: (locator.count() > 0 and locator.first.is_visible(timeout=400)), description=f"PublicInquiriesPage._slicer_control: read for slicer_id={redact_read_error(slicer_id)}", retry_on=(PlaywrightError,)):
                return locator.first
        try:
            control = self._slicer.control(slicer_id)
        except KeyError:
            return None
        if self.retry_with_backoff(lambda _retry_step: (control.count() > 0), description=f"PublicInquiriesPage._slicer_control: read for slicer_id={redact_read_error(slicer_id)}", retry_on=(PlaywrightError,)):
            return control.first
        return None

    def _tab_is_visible(self, label: str) -> bool:
        locator = self._tab_locator(label)
        return self.retry_with_backoff(
            lambda _retry_step: (locator.is_visible(timeout=800)),
            description=f"PublicInquiriesPage._tab_is_visible: read for label={redact_read_error(label)}",
            retry_on=(PlaywrightError,),
        )

    def _open_tab(self, labels: tuple[str, ...]) -> None:
        for label in labels:
            if self._tab_is_visible(label):
                self._click_tab(label)
                return
        self._click_tab(labels[0])

    def _wait_for_report_settled(self) -> None:
        """Hide a visible loading spinner, then require this screen's ready locator."""
        frame = self._report_frame()
        spinner = frame.locator("[class*='spinner'], [aria-busy='true']").filter(
            visible=True
        )
        if self.retry_with_backoff(lambda _retry_step: (spinner.count() > 0), description='PublicInquiriesPage._wait_for_report_settled: read for spinner', retry_on=(PlaywrightError, AssertionError,)):
            expect(spinner.first).to_be_hidden(timeout=self.timeout)
        self._wait_until_ready(self._current_screen_id)

    def _date_inputs_ready(self) -> bool:
        """True when both date inputs are visible and enabled."""
        start = self._date_field("תאריך התחלה", "Start date")
        end = self._date_field("תאריך סיום", "End date")
        return self.retry_with_backoff(
            lambda _retry_step: (start.is_visible(timeout=1_000)
                and start.is_enabled(timeout=1_000)
                and end.is_visible(timeout=1_000)
                and end.is_enabled(timeout=1_000)),
            description='PublicInquiriesPage._date_inputs_ready: read for start',
            retry_on=(PlaywrightError,),
        )

    def _expect_date_inputs_ready(self) -> None:
        """Fail when the toggle click does not reveal both date inputs."""
        start = self._date_field("תאריך התחלה", "Start date")
        end = self._date_field("תאריך סיום", "End date")
        expect(start).to_be_visible(timeout=self.timeout)
        expect(start).to_be_enabled(timeout=self.timeout)
        expect(end).to_be_visible(timeout=self.timeout)
        expect(end).to_be_enabled(timeout=self.timeout)

    def _click_period_toggle(self) -> None:
        """Click the filter-bar label כלל התאריכים or יום נוכחי, once."""
        toggle = self._period_toggle()
        expect(toggle).to_be_visible(timeout=self.timeout)
        toggle.click(force=True)

    def _period_toggle(self) -> Locator:
        """Visible action button that unlocks the start and end date inputs."""
        frame = self._report_frame()
        toggle = frame.locator(".visual-actionButton").filter(has_text=self._PERIOD_TOGGLE_LABELS[0])
        for label in self._PERIOD_TOGGLE_LABELS:
            toggle = toggle.or_(frame.locator(".visual-actionButton").filter(has_text=label))
            toggle = toggle.or_(frame.get_by_role("button", name=label, exact=True))
        return toggle.filter(visible=True).first

    def _date_field(self, hebrew: str, english: str) -> Locator:
        """Visible bilingual date input. Enabled state is checked by the caller."""
        frame = self._report_frame()
        return find_input(frame, [hebrew, english], visible_only=True)

    def _click_tab(self, label: str) -> None:
        locator = self._tab_locator(label)
        expect(locator).to_be_visible(timeout=self.timeout)
        locator.click(force=True)

    def _tab_locator(self, label: str) -> Locator:
        """Page-rail name is 'ניווט בין עמודים . {label}', anchored so משובים is not תחקור משובים."""
        frame = self._report_frame()
        pattern = re.compile(rf"ניווט בין עמודים\s*\.\s*{re.escape(label)}$")
        return (
            frame.get_by_role("link", name=pattern)
            .or_(frame.get_by_role("img", name=pattern))
            .or_(frame.get_by_role("button", name=pattern))
            .filter(visible=True)
            .first
        )

    def _fill_date_input(self, hebrew: str, english: str, value: str) -> bool:
        """Fill the live date input and commit it with Tab.

        Enter can leave the typed text on screen while Screen 4 keeps an empty
        grid. Tab commits the value and moves off the input. Power BI can
        replace the node after that commit, so the input is resolved again.
        """
        field = self._date_input(hebrew, english)
        return fill_input(
            self.page,
            field,
            value,
            options=InputOptions(
                click="force",
                commit=("Tab",),
                error_context=lambda: f"PublicInquiriesPage._fill_date_input: read for value={redact_read_error(value)}",
                after=lambda: self._date_input(hebrew, english),
            ),
        )

    def _body_contains(self, phrase: str) -> bool:
        """True when split text runs still contain the phrase once whitespace is collapsed."""
        text = self.retry_with_backoff(
            lambda _retry_step: (self._report_frame().locator("body").inner_text(timeout=2_000)),
            description=f"PublicInquiriesPage._body_contains: read for phrase={redact_read_error(phrase)}",
            retry_on=(PlaywrightError,),
        )
        collapsed = re.sub(r"\s+", " ", normalize_text(text, rules=CELL_TEXT))
        return phrase in collapsed

    def _date_input(self, hebrew: str, english: str) -> Locator | None:
        field = self._date_field(hebrew, english)
        if self.retry_with_backoff(lambda _retry_step: (field.is_visible(timeout=1_000) and field.is_enabled(timeout=1_000)), description=f"PublicInquiriesPage._date_input: read for hebrew={redact_read_error(hebrew)}, english={redact_read_error(english)}", retry_on=(PlaywrightError,)):
            return field
        return None

    def _input_value(self, hebrew: str, english: str) -> str:
        field = self._date_input(hebrew, english)
        if field is None:
            return ""
        return self.retry_with_backoff(
            lambda _retry_step: (normalize_text(field.input_value(timeout=1_000), rules=CELL_TEXT)),
            description=f"PublicInquiriesPage._input_value: read for hebrew={redact_read_error(hebrew)}, english={redact_read_error(english)}",
            retry_on=(PlaywrightError,),
        )

    @staticmethod
    def _normalize_range(date_range: str) -> str:
        match = _DATE_RANGE.search(date_range or "")
        if match is None:
            return normalize_text(date_range, rules=CELL_TEXT)
        return f"{match.group(1)} - {match.group(2)}"
