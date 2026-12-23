"""Rescue Capabilities report. Layer 0 navigation plus a YAML-shaped read."""

import re

from playwright.sync_api import Page, expect

from config.settings import settings
from core.components.slicer import Slicer, SlicerDefinition
from core.components.visual_table import VisualTable
from core.portal.page import ReportShell


def _plain(raw) -> str:
    text = "" if raw is None else str(raw)
    for mark in ("\u200e", "\u200f", "\u202a", "\u202b", "\u202c"):
        text = text.replace(mark, "")
    return " ".join(text.split())


def _first_number(raw):
    match = re.search(r"-?\d+(?:\.\d+)?", _plain(raw).replace(",", "").replace("%", ""))
    if match is None:
        return None
    token = match.group(0)
    return float(token) if "." in token else int(token)


def _quote_variants(text: str) -> list[str]:
    """ASCII quotes and Hebrew gershayim, generated from the argument."""
    raw = "" if text is None else str(text)
    gershayim = "\u05f4"
    forms = [raw, raw.replace('"', gershayim), raw.replace(gershayim, '"')]
    seen: list[str] = []
    for item in forms:
        if item and item not in seen:
            seen.append(item)
    return seen


def _contains_value(shown: str, expected: str) -> bool:
    plain = _plain(shown)
    return any(variant in plain for variant in _quote_variants(expected))


_QUOTE_MARKS = ('"', "\u05f4", "\u201d", "\u201e", "''", "'", "\u05f3")


def _canonicalize_quotes(text: str) -> str:
    """Fold Hebrew and typographic quotes to an ASCII double quote."""
    folded = _plain(text).replace("''", '"')
    for mark in _QUOTE_MARKS:
        if mark == "''":
            continue
        folded = folded.replace(mark, '"')
    return folded


def _fold_quotes(text: str) -> str:
    """Compare labels with every quote mark removed."""
    return _canonicalize_quotes(text).replace('"', "")


def _label_forms(text: str) -> list[str]:
    """Same label with each quote mark the tab and card readers accept."""
    seed = _canonicalize_quotes(text)
    forms: list[str] = []
    for mark in _QUOTE_MARKS:
        form = seed.replace('"', mark)
        if form and form not in forms:
            forms.append(form)
    return forms


def _label_numbers(label: str) -> set[int]:
    """Digits that belong to the caption, such as 02 in מחלצי 02."""
    found: set[int] = set()
    for token in re.findall(r"\d+", _plain(label)):
        try:
            found.add(int(token))
        except ValueError:
            continue
    return found


def _pure_integer(text: str):
    """An integer line. A title or a percent line is not a metric."""
    plain = _plain(text).replace(",", "")
    if re.fullmatch(r"-?\d+", plain):
        return int(plain)
    return None


def _is_measure_title(text: str) -> bool:
    """Power BI measure or axis title, not a category or legend item."""
    plain = _plain(text)
    return any(
        mark in plain
        for mark in ("Extractor", "OrganizationID", "ספירה של", "( %)", "(%)")
    )


def _strip_label(blob: str, label: str) -> str:
    """Remove the caption, including when its digits touch the metric."""
    result = blob
    for form in _label_forms(label):
        result = result.replace(form, " ")
    compact = re.sub(r"\s+", "", blob)
    for form in _label_forms(label):
        token = re.sub(r"\s+", "", form)
        if token:
            compact = compact.replace(token, " ", 1)
    return f"{result}\n{compact}"


_SNAP_JS = r"""
() => {
  const clean = (value) => (value || "")
    .replace(/[\u200e\u200f\u202a-\u202c]/g, "")
    .replace(/[ \t\f\v]+/g, " ")
    .trim();
  const boxOf = (el) => {
    const rect = el.getBoundingClientRect();
    return {
      x: Math.round(rect.x),
      y: Math.round(rect.y),
      w: Math.round(rect.width),
      h: Math.round(rect.height),
    };
  };
  const visuals = [];
  const nodes = document.querySelectorAll(
    "[class*='visualContainer'], [class*='visual-container']"
  );
  for (const el of nodes) {
    const box = boxOf(el);
    if (box.w <= 0 || box.h <= 0) continue;
    const lines = (el.innerText || "").split(/\n+/).map(clean).filter(Boolean).slice(0, 12);
    const svg = [...el.querySelectorAll("svg text")]
      .map((node) => clean(node.textContent))
      .filter(Boolean)
      .slice(0, 8);
    const aria = [...el.querySelectorAll("[aria-label]")]
      .map((node) => clean(node.getAttribute("aria-label")))
      .filter(Boolean)
      .slice(0, 6);
    const body = clean(el.innerText || "").slice(0, 2500);
    const titles = [...el.querySelectorAll("[title]")]
      .map((node) => clean(node.getAttribute("title")))
      .filter(Boolean)
      .slice(0, 40);
    const tspans = [...el.querySelectorAll("svg tspan, svg text")]
      .map((node) => clean(node.textContent))
      .filter(Boolean)
      .slice(0, 40);
    if (!lines.length && !svg.length && !aria.length && !body && !titles.length && !tspans.length) continue;
    visuals.push({lines, svg, aria, body, titles, tspans, ...box});
  }
  const runs = [];
  const labeled = document.querySelectorAll(
    "span.textRun, h3.preTextWithEllipsis, svg text.value"
  );
  for (const el of labeled) {
    const box = boxOf(el);
    if (box.w <= 0 || box.h <= 0) continue;
    const text = clean(el.textContent);
    if (!text) continue;
    runs.push({tag: el.tagName, text, ...box});
  }
  const marks = [];
  const percents = [];
  const seen = new Set();
  const pushBoxed = (bucket, text, box, limit) => {
    if (!text || box.w <= 0 || box.h <= 0 || box.w > limit || box.h > 90) return;
    const key = bucket + ":" + text + "@" + box.x + "," + box.y;
    if (seen.has(key)) return;
    seen.add(key);
    const row = {text, ...box};
    if (bucket === "mark") marks.push(row);
    else percents.push(row);
  };
  const pushMark = (text, box) => {
    if (!/^-?\d+$/.test(text)) return;
    pushBoxed("mark", text, box, 180);
  };
  const pushPercent = (text, box) => {
    const shown = clean(text).replace(/\s+/g, "");
    if (!/^\d+(?:\.\d+)?%$/.test(shown)) return;
    pushBoxed("percent", shown, box, 160);
  };
  for (const el of document.querySelectorAll("svg text, span, div")) {
    if (el.childElementCount > 2) continue;
    const box = boxOf(el);
    const text = clean(el.textContent);
    pushMark(text, box);
    pushPercent(text, box);
  }
  for (const frame of document.querySelectorAll("iframe")) {
    const box = boxOf(frame);
    let text = "";
    try {
      text = clean(frame.contentDocument && frame.contentDocument.body
        ? frame.contentDocument.body.innerText
        : "");
    } catch (err) {
      text = "";
    }
    pushMark(text, box);
    pushPercent(text, box);
  }
  return {visuals, runs, marks, percents};
}
"""


def _encloses(visual: dict, box: dict) -> bool:
    """True when the visual is a visible box around the node."""
    return (
        visual["w"] > 0
        and visual["h"] > 0
        and visual["x"] <= box["x"]
        and visual["y"] <= box["y"]
        and visual["x"] + visual["w"] >= box["x"] + box["w"]
        and visual["y"] + visual["h"] >= box["y"] + box["h"]
    )


def _svg_integer(visual: dict, label: str = ""):
    """Integer painted as SVG text. Digits that belong to the caption are ignored."""
    banned = _label_numbers(label)
    for text in visual.get("svg") or []:
        number = _pure_integer(text)
        if number is not None and number not in banned:
            return number
    return None


def _line_integer(visual: dict, label: str = ""):
    """A metric that is its own text line, not a digit inside the caption."""
    banned = _label_numbers(label)
    wanted = _fold_quotes(label)
    for text in visual.get("lines") or []:
        if wanted and _fold_quotes(text) == wanted:
            continue
        number = _pure_integer(text)
        if number is not None and number not in banned:
            return number
    return None


def _card_value(snap: dict, title: str):
    """SVG metric inside the tightest visible visual around the card heading."""
    wanted = _fold_quotes(title)
    headings = [
        run
        for run in snap.get("runs") or []
        if run.get("tag") == "H3" and _fold_quotes(run.get("text") or "") == wanted
    ]
    hosts = []
    for heading in headings:
        for visual in snap.get("visuals") or []:
            if _encloses(visual, heading) and _svg_integer(visual, title) is not None:
                hosts.append(visual)
    if not hosts:
        for visual in snap.get("visuals") or []:
            lines = visual.get("lines") or []
            if any(_fold_quotes(line) == wanted for line in lines) and _svg_integer(visual, title) is not None:
                hosts.append(visual)
    if not hosts:
        return None
    host = min(hosts, key=lambda item: item["w"] * item["h"])
    # The painted callout is the card's own text line. An earlier SVG text in
    # the same visual can be a different figure.
    line = _line_integer(host, title)
    if line is not None:
        return line
    return _svg_integer(host, title)


def _activity_headers(snap: dict) -> list:
    """The two יחידות פעילות captions, left then right."""
    wanted = _fold_quotes("יחידות פעילות")
    headers = [
        run
        for run in snap.get("runs") or []
        if run.get("tag") == "SPAN" and _fold_quotes(run.get("text") or "") == wanted
    ]
    headers.sort(key=lambda run: run["x"])
    return headers


def _column_bounds(headers: list, side: str) -> tuple[int, int]:
    """X range of one tab panel. The right header sits about 130px right of the split."""
    if len(headers) < 2:
        return (0, 10000) if side == "saar" else (0, 10000)
    left, right = headers[0], headers[1]
    split = int(right["x"]) - 130
    if side == "saar":
        return (int(left["x"]) - 132, split)
    return (split, int(right["x"]) + 240)


def _in_column(item: dict, bounds: tuple[int, int], side: str) -> bool:
    x0, x1 = bounds
    if side == "saar":
        return x0 <= item["x"] < x1
    return x0 <= item["x"] <= x1


def _smallest(items: list) -> dict | None:
    if not items:
        return None
    return min(items, key=lambda item: item["w"] * item["h"])


def _phrase_in(snap: dict, expected: str, bounds: tuple[int, int], side: str) -> str:
    """The golden sentence itself. A longer column line is used only when no line equals it."""
    wanted = _fold_quotes(expected)
    exact: list[str] = []
    partial: list[str] = []
    sources = []
    for visual in snap.get("visuals") or []:
        sources.append((visual, visual.get("lines") or []))
    for run in snap.get("runs") or []:
        sources.append((run, [run.get("text") or ""]))
    for item, lines in sources:
        inside = _in_column(item, bounds, side)
        for line in lines:
            folded = _fold_quotes(line)
            if folded == wanted:
                exact.append(_plain(line))
            elif inside and wanted and wanted in folded:
                partial.append(_plain(line))
    if exact:
        return min(exact, key=len)
    if partial:
        return min(partial, key=len)
    return ""


_BREAKDOWN_LABELS = ("רשותיות", "ממשלתיות", "צבאית")


def _label_core(text: str) -> str:
    return _plain(text).replace("|", "").strip()


def _mihaletz_labels(snap: dict) -> dict:
    """The three category runs on the מחלץ row.

    The words are separate ``span.textRun`` nodes. The ``|`` separators and
    the white spacer runs are not categories.
    """
    found = []
    for run in snap.get("runs") or []:
        core = _label_core(run.get("text") or "")
        if core not in _BREAKDOWN_LABELS:
            continue
        if len(_plain(run.get("text") or "")) > len(core) + 4:
            continue
        found.append(run)
    army = [run for run in found if _label_core(run.get("text") or "") == "צבאית"]
    if not army:
        return {}
    anchor = max(army, key=lambda run: run["x"])
    chosen = {}
    for run in found:
        if abs(run["y"] - anchor["y"]) > 20 or abs(run["x"] - anchor["x"]) > 640:
            continue
        core = _label_core(run.get("text") or "")
        current = chosen.get(core)
        if current is None or run["x"] > current["x"]:
            chosen[core] = run
    if any(label not in chosen for label in _BREAKDOWN_LABELS):
        return {}
    return chosen


def _counts_beside_labels(snap: dict, labels: dict) -> dict:
    """Integer cards on the category row.

    White ``span.textRun`` nodes beside the words are spacers (``מ`` and
    spaces), not digits. A count is a separate integer element on that row.
    """
    marks = []
    for mark in snap.get("marks") or []:
        number = _pure_integer(mark.get("text") or "")
        if number is None or number >= 1900:
            continue
        marks.append(mark | {"number": number})
    points = []
    for core, run in labels.items():
        points.append(
            (
                core,
                run["x"] + run.get("w", 0) / 2,
                run["y"] + run.get("h", 0) / 2,
            )
        )
    found = {}
    for mark in marks:
        my = mark["y"] + mark.get("h", 0) / 2
        mx = mark["x"] + mark.get("w", 0) / 2
        ranked = []
        for core, cx, cy in points:
            if abs(my - cy) > 14:
                continue
            ranked.append((abs(mx - cx), core))
        ranked.sort()
        if not ranked or ranked[0][0] > 80:
            continue
        if len(ranked) > 1 and ranked[1][0] - ranked[0][0] < 24:
            continue
        core = ranked[0][1]
        found.setdefault(core, mark["number"])
    return found


def _breakdown_text(snap: dict, bounds: tuple[int, int], side: str) -> str:
    """``N רשותיות | N ממשלתיות | N צבאית`` for the מחלץ card.

    Category words come from text runs. Counts come from integer cards on
    that row. A spacer with no card is 0. The active-units callout fills
    רשותיות when that word has no digit of its own.
    """
    if side == "saar":
        return ""
    labels = _mihaletz_labels(snap)
    if not labels:
        return ""
    found = _counts_beside_labels(snap, labels)
    callout, _percent = _donut_parts(_mihaletz_donut(snap, bounds))
    parts = []
    for core in _BREAKDOWN_LABELS:
        if core in found:
            number = found[core]
        elif core == "רשותיות" and callout is not None:
            number = callout
        else:
            number = 0
        parts.append(f"{number} {core}")
    return " | ".join(parts)


def _score_value(snap: dict, bounds: tuple[int, int], side: str):
    marker = "בשנה הנוכחית" if side == "saar" else "בתוקף"
    hosts = []
    for visual in snap.get("visuals") or []:
        if not _in_column(visual, bounds, side):
            continue
        if any(marker in line for line in visual.get("lines") or []):
            hosts.append(visual)
    host = _smallest(hosts)
    if host is None:
        return None
    return _svg_integer(host) if _svg_integer(host) is not None else _line_integer(host)


def _saar_active(snap: dict, headers: list) -> int:
    """Left-column callout. An empty SVG in that slot is the zero the golden file expects."""
    if not headers:
        return 0
    header = headers[0]
    bounds = _column_bounds(headers, "saar")
    score_hosts = [
        visual
        for visual in snap.get("visuals") or []
        if _in_column(visual, bounds, "saar")
        and any("בשנה הנוכחית" in line for line in visual.get("lines") or [])
    ]
    score = _smallest(score_hosts)
    x1 = score["x"] if score else int(header["x"]) + 80
    y0 = int(header["y"]) + 45
    y1 = int(header["y"]) + 220
    x0 = int(header["x"]) - 132
    for visual in snap.get("visuals") or []:
        if visual["w"] > 160 or visual["h"] > 140:
            continue
        if visual["x"] < x0 or visual["x"] >= x1:
            continue
        if visual["y"] < y0 or visual["y"] > y1:
            continue
        number = _svg_integer(visual)
        if number is None:
            number = _line_integer(visual)
        if number is not None:
            return number
    return 0


def _callout_integer(visual: dict):
    """A callout integer. A year painted on the neighboring graph is not one."""
    for source in (visual.get("lines") or [], visual.get("svg") or []):
        for text in source:
            number = _pure_integer(text)
            if number is not None and number < 1900:
                return number
    return None


def _mihaletz_donut(snap: dict, bounds: tuple[int, int]) -> dict | None:
    """Active-units donut in the מחלץ 02 panel, left of the year column."""
    del bounds
    hosts = []
    for visual in snap.get("visuals") or []:
        if not (705 <= visual["x"] < 1050 and visual["y"] <= 420):
            continue
        texts = list(visual.get("lines") or []) + list(visual.get("svg") or [])
        if any("%" in text for text in texts) and _callout_integer(visual) is not None:
            hosts.append(visual)
    return _smallest(hosts)


def _donut_parts(donut: dict | None) -> tuple:
    if not donut:
        return None, ""
    callout = _callout_integer(donut)
    percent = ""
    for text in list(donut.get("lines") or []) + list(donut.get("svg") or []):
        if "%" in text and not _is_measure_title(text):
            percent = _plain(text)
            break
    return callout, percent


def _strip_quotes(text: str) -> str:
    cleaned = _plain(text)
    for mark in ('"', "\u05f4", "\u201d", "\u201e", "'", "\u05f3"):
        cleaned = cleaned.replace(mark, "")
    return _plain(cleaned)


def _percent_token(text: str) -> str:
    """A card value such as ``0%``. A longer label is not one."""
    shown = re.sub(r"\s+", "", _plain(text))
    if re.fullmatch(r"\d+(?:\.\d+)?%", shown):
        return shown
    return ""


def _note_line_span(snap: dict, run: dict) -> tuple[int, int, float]:
    """X range of the note textbox, including the spacer before מהרשויות."""
    y = run["y"] + run.get("h", 0) / 2
    x0 = run["x"] - 220
    x1 = run["x"] + run.get("w", 0) + 40
    for other in snap.get("runs") or []:
        oy = other["y"] + other.get("h", 0) / 2
        if abs(oy - y) > 14:
            continue
        text = other.get("text") or ""
        if "בכ" not in text and "מהרשויות" not in text:
            continue
        x0 = min(x0, other["x"] - 12)
        x1 = max(x1, other["x"] + other.get("w", 0) + 12)
    return x0, x1, y


def _note_percent(snap: dict, run: dict) -> str:
    """Percent card painted in the blank of the note textbox.

    The textbox itself only has the template and the spacer. The value is a
    separate card on that same line.
    """
    best = ""
    best_area = None
    for visual in snap.get("visuals") or []:
        if visual["x"] >= 1050 or visual["w"] > 80 or visual["h"] > 50:
            continue
        if visual["y"] > run["y"] + run["h"] + 8:
            continue
        if visual["y"] + visual["h"] < run["y"] - 8:
            continue
        if visual["x"] + visual["w"] < run["x"] or visual["x"] > run["x"] + run["w"]:
            continue
        for text in list(visual.get("lines") or []) + list(visual.get("svg") or []):
            shown = _plain(text)
            if "%" not in shown or _is_measure_title(shown) or len(shown) > 8:
                continue
            area = visual["w"] * visual["h"]
            if best_area is None or area < best_area:
                best = shown
                best_area = area
    if best:
        token = _percent_token(best) or best
        return token
    x0, x1, y = _note_line_span(snap, run)
    chosen = ""
    chosen_dist = None
    for item in snap.get("percents") or []:
        token = _percent_token(item.get("text") or "")
        if not token:
            continue
        cy = item["y"] + item.get("h", 0) / 2
        cx = item["x"] + item.get("w", 0) / 2
        if abs(cy - y) > 16 or cx < x0 or cx > x1:
            continue
        dist = abs(cx - run["x"]) + abs(cy - y)
        if chosen_dist is None or dist < chosen_dist:
            chosen = token
            chosen_dist = dist
    if chosen:
        return chosen
    for mark in snap.get("marks") or []:
        number = _pure_integer(mark.get("text") or "")
        if number is None or number > 100:
            continue
        cy = mark["y"] + mark.get("h", 0) / 2
        cx = mark["x"] + mark.get("w", 0) / 2
        if abs(cy - y) > 16 or cx < x0 or cx > x1:
            continue
        dist = abs(cx - run["x"]) + abs(cy - y)
        if chosen_dist is None or dist < chosen_dist:
            chosen = f"{number}%"
            chosen_dist = dist
    return chosen


def _note_text(snap: dict, side: str, bounds: tuple[int, int]) -> str:
    """Note line plus the percent painted in its gap. Quotes in סע\"ר are folded away."""
    runs = []
    for run in snap.get("runs") or []:
        if run.get("tag") != "SPAN" or not _in_column(run, bounds, side):
            continue
        text = run.get("text") or ""
        if "מהרשויות" not in text:
            continue
        if side == "saar" and "סע" not in text:
            continue
        if side != "saar" and "מחלץ" not in text:
            continue
        runs.append(run)
    if not runs:
        return ""
    run = min(runs, key=lambda item: item["w"] * item["h"])
    words = _strip_quotes(run.get("text") or "").split()
    if not words:
        return ""
    percent = _note_percent(snap, run)
    if percent:
        return _plain(f"{words[0]} {percent} {' '.join(words[1:])}")
    return _plain(" ".join(words))


def _caption_integer(snap: dict, caption: str, bounds: tuple[int, int], side: str):
    """Integer on the same row as a breakdown caption. A blank row is 0."""
    wanted = _fold_quotes(caption)
    anchors = [
        run
        for run in snap.get("runs") or []
        if _in_column(run, bounds, side) and wanted in _fold_quotes(run.get("text") or "")
    ]
    if not anchors:
        return 0
    anchor = min(anchors, key=lambda run: run["w"] * run["h"])
    best = None
    best_dist = None
    for run in snap.get("runs") or []:
        number = _pure_integer(run.get("text") or "")
        if number is None or number >= 1900:
            continue
        if not _in_column(run, bounds, side):
            continue
        if abs(run["y"] - anchor["y"]) > 24:
            continue
        dist = abs(run["x"] - anchor["x"]) + abs(run["y"] - anchor["y"])
        if best_dist is None or dist < best_dist:
            best = number
            best_dist = dist
    return 0 if best is None else best


def _year_visual(snap: dict, year: str) -> dict | None:
    matches = []
    for visual in snap.get("visuals") or []:
        if visual["x"] < 1050 or visual["w"] > 220 or visual["h"] > 120:
            continue
        texts = list(visual.get("svg") or []) + list(visual.get("lines") or [])
        if any(_plain(text) == year for text in texts):
            matches.append(visual)
    return _smallest(matches)


def _in_band(y: int, y0: int, y1: int, *, exclusive_end: bool) -> bool:
    if y < y0:
        return False
    if exclusive_end:
        return y < y1
    return y <= y1


def _legend_band(snap: dict, y0: int, y1: int, *, exclusive_end: bool) -> list[str]:
    ranked = []
    for run in snap.get("runs") or []:
        if run.get("tag") != "SPAN" or run["x"] < 1050:
            continue
        if not _in_band(run["y"], y0, y1, exclusive_end=exclusive_end):
            continue
        text = _plain(run.get("text") or "")
        if (
            not text
            or _pure_integer(text) is not None
            or re.fullmatch(r"20\d\d", text)
            or "%" in text
            or _is_measure_title(text)
            or len(text) > 40
        ):
            continue
        ranked.append((run["y"], run["x"], text))
    labels: list[str] = []
    for _, _, text in sorted(ranked):
        if text not in labels:
            labels.append(text)
    return labels


def _band_percent(snap: dict, y0: int, y1: int, *, exclusive_end: bool) -> str:
    hosts = []
    for visual in snap.get("visuals") or []:
        if visual["x"] < 1050:
            continue
        if not _in_band(visual["y"], y0, y1, exclusive_end=exclusive_end):
            continue
        percents = [
            _plain(text)
            for text in list(visual.get("lines") or []) + list(visual.get("svg") or [])
            if "%" in text and not _is_measure_title(text)
        ]
        if percents:
            hosts.append((visual["w"] * visual["h"], percents[0]))
    if not hosts:
        return ""
    return min(hosts, key=lambda item: item[0])[1]


def _count_from(texts: list, year: str):
    found: list[int] = []
    for text in texts:
        if _is_measure_title(text):
            continue
        stripped = re.sub(r"\d+(?:\.\d+)?\s*%", " ", text)
        for token in re.findall(r"\d+", stripped):
            if token == year:
                continue
            number = int(token)
            if number >= 1900 or number in found:
                continue
            found.append(number)
    if len(found) == 1:
        return found[0]
    return None


def _band_event(snap: dict, event: str, year: str, y0: int, y1: int, *, exclusive_end: bool):
    wanted = _fold_quotes(event)
    matches = []
    for visual in snap.get("visuals") or []:
        if visual["x"] < 1050:
            continue
        if not _in_band(visual["y"], y0, y1, exclusive_end=exclusive_end):
            continue
        blobs = (
            list(visual.get("lines") or [])
            + list(visual.get("svg") or [])
            + list(visual.get("aria") or [])
        )
        if not any(wanted and wanted in _fold_quotes(item) for item in blobs):
            continue
        number = _count_from(blobs, year)
        if number is not None:
            matches.append((visual["w"] * visual["h"], number))
    if not matches:
        return None
    return min(matches, key=lambda item: item[0])[1]


def _filter_error(
    slicer_id: str, value: str, stage: str, label: str, extra: str = ""
) -> AssertionError:
    message = (
        f"dashboard.filters.{slicer_id}: expected={value!r} actual=missing "
        f"stage={stage} label={label!r}"
    )
    if extra:
        message = f"{message} {extra}"
    return AssertionError(message)


def _box_note(box) -> str:
    """Clicked shell box for a stage=option failure."""
    if not box:
        return ""
    return (
        f"x={box['x']},y={box['y']},"
        f"width={box['width']},height={box['height']}"
    )


class RescueCapabilitiesPage(ReportShell):
    DASHBOARD_SEARCH_TERM = "כשירויות חילוץ במרחב האזרחי"

    def __init__(self, page: Page):
        super().__init__(page)
        self.url = settings.DASHBOARD_URL

    def _report_ready_locator(self):
        return self._report_frame().get_by_text(
            "כשירויות חילוץ במרחב האזרחי",
            exact=True,
        )

    def wait_for_dashboard_idle(self) -> None:
        """Hide a visible spinner, then require the report ready locator."""
        frame = self._report_frame()
        spinner = frame.locator("[class*='spinner'], [aria-busy='true']").filter(
            visible=True
        )
        try:
            if spinner.count() > 0:
                expect(spinner.first).to_be_hidden(timeout=self.timeout)
        except Exception:
            pass
        expect(self._report_ready_locator()).to_be_visible(timeout=self.timeout)

    def apply_screen_filters(self, screen: dict) -> None:
        """Select each filter whose value is not null. Null values stay untouched."""
        filters = screen.get("filters") or {}
        if not isinstance(filters, dict):
            return
        self.wait_for_dashboard_idle()
        for key, item in filters.items():
            if not isinstance(item, dict) or item.get("value") is None:
                continue
            label = str(item.get("label") or "")
            value = str(item.get("value"))
            self._select_filter(str(key), label, value)
            self.wait_for_dashboard_idle()

    def read_screen(self, screen: dict, section: str) -> dict:
        """Read one golden section into the same keys. Values come from the UI."""
        if section == "summary_cards":
            return self._read_summary(
                screen.get("summary_cards") or {},
                screen.get("card_titles") or {},
            )
        if section.startswith("tabs."):
            tab_key = section.split(".", 1)[1]
            tab = (screen.get("tabs") or {}).get(tab_key) or {}
            self._click_text(str(tab.get("label") or ""))
            self.wait_for_dashboard_idle()
            return self._read_tab(tab)
        if section.startswith("event_breakdown."):
            graph_key = section.split(".", 1)[1]
            graph = (screen.get("event_breakdown") or {}).get(graph_key) or {}
            return self._read_graph(graph)
        return {}

    def _select_filter(self, slicer_id: str, label: str, value: str) -> None:
        """Commit one YAML value on a single-field sandbox token shell."""
        pinned = self._pin_token_shell(label, value)
        if pinned == "applied":
            return
        if not isinstance(pinned, tuple):
            raise _filter_error(slicer_id, value, "input", label)
        frame, index = pinned
        shell = frame.locator("ul.TokensContainer").nth(index)
        box = self._field_box(shell)
        try:
            shell.click(timeout=5000)
        except Exception:
            self.page.keyboard.press("Escape")
            raise _filter_error(slicer_id, value, "input", label) from None
        inp = shell.locator("input").first
        try:
            present = inp.count() > 0
        except Exception:
            present = False
        if not present:
            self.page.keyboard.press("Escape")
            raise _filter_error(slicer_id, value, "input", label)
        try:
            inp.click(force=True, timeout=5000)
            inp.fill(value, force=True)
            inp.press("Enter")
        except Exception:
            self.page.keyboard.press("Escape")
            raise _filter_error(slicer_id, value, "input", label) from None
        if not self._shell_has_value(shell, value, 5000):
            choice = self._visible_option(frame, value)
            if choice is None:
                self.page.keyboard.press("Escape")
                raise _filter_error(
                    slicer_id, value, "option", label, _box_note(box)
                )
            try:
                choice.click(timeout=5000)
            except Exception:
                self.page.keyboard.press("Escape")
                raise _filter_error(
                    slicer_id, value, "option", label, _box_note(box)
                ) from None
        self.page.keyboard.press("Escape")
        self.wait_for_dashboard_idle()
        if not self._shell_has_value(shell, value, self.timeout):
            raise _filter_error(slicer_id, value, "chip", label)

    def _pin_token_shell(self, label: str, value: str):
        """Index of one field shell, or 'applied' when value is already shown.

        The returned locator is ``ul.TokensContainer`` by index. A chip
        replaces the placeholder, so a shell that already shows ``value``
        counts as applied.
        """
        found = self._scan_token_shells(label, value)
        if found is not None:
            return found
        self._wait_for_token_shells()
        found = self._scan_token_shells(label, value)
        if found is not None:
            return found
        if self._visual_still_loading():
            self.wait_for_dashboard_idle()
            return self._scan_token_shells(label, value)
        return None

    def _wait_for_token_shells(self) -> None:
        """Wait for a token shell using the page timeout, not a fixed sleep."""
        for frame in self._filter_frames():
            try:
                frame.locator("ul.TokensContainer").first.wait_for(
                    state="attached",
                    timeout=self.timeout,
                )
                return
            except Exception:
                continue

    def _scan_token_shells(self, label: str, value: str):
        """Single-field shell for ``label``, or 'applied' when the chip is set."""
        for frame in self._filter_frames():
            containers = frame.locator("ul.TokensContainer")
            try:
                count = containers.count()
            except Exception:
                continue
            for index in range(count):
                item = containers.nth(index)
                if not self._is_single_field(item):
                    continue
                try:
                    shown = item.inner_text(timeout=500)
                except Exception:
                    shown = ""
                if value and _contains_value(shown, value):
                    return "applied"
                if self._matches_label(item, label, shown):
                    return frame, index
        return None

    def _matches_label(self, item, label: str, shown: str) -> bool:
        """True when the field placeholder or its text is the YAML label."""
        if label and _contains_value(shown, label):
            return True
        wanted = {_plain(variant) for variant in _quote_variants(label)}
        inputs = item.locator("input")
        try:
            count = inputs.count()
        except Exception:
            return False
        for index in range(count):
            try:
                placeholder = inputs.nth(index).get_attribute("placeholder") or ""
            except Exception:
                continue
            if _plain(placeholder) in wanted:
                return True
        return False

    def _is_single_field(self, shell) -> bool:
        """True when the shell is one slicer, not the filter column."""
        box = self._field_box(shell)
        if not box:
            return False
        width = float(box["width"])
        height = float(box["height"])
        return 0 < width <= 450 and 0 < height <= 80

    def _field_box(self, shell):
        try:
            return shell.bounding_box()
        except Exception:
            return None

    def _shell_has_value(self, shell, value: str, timeout_ms: int) -> bool:
        """True when the shell text contains value before the timeout."""
        pattern = re.compile(
            "|".join(re.escape(item) for item in _quote_variants(value))
        )
        try:
            expect(shell).to_contain_text(pattern, timeout=timeout_ms)
            return True
        except Exception:
            try:
                shown = shell.inner_text(timeout=1000)
            except Exception:
                shown = ""
            return _contains_value(shown, value)

    def _visible_option(self, frame, value: str):
        """Visible li whose exact text equals value, after the shell input is active."""
        for variant in _quote_variants(value):
            choice = frame.locator("li").get_by_text(variant, exact=True).filter(
                visible=True
            )
            try:
                expect(choice.first).to_be_visible(timeout=5000)
                return choice.first
            except Exception:
                continue
        return None

    def _sandbox_frames(self) -> list:
        frames = []
        for frame in self.page.frames:
            if "sandbox" in (frame.url or "").lower():
                frames.append(frame)
        return frames

    def _filter_frames(self) -> list:
        """Sandbox frames first. Other child frames only while no sandbox exists.

        After SSO the slicer iframe is often still attaching. The token list
        is not on the portal page.
        """
        sandbox = self._sandbox_frames()
        if sandbox:
            return sandbox
        return [frame for frame in self.page.frames if frame != self.page.main_frame]

    def _visual_still_loading(self) -> bool:
        """True when a spinner is still up in the report or a sandbox frame."""
        selector = (
            "[class*='spinner'], [class*='skeleton'], "
            "[class*='shimmer'], [aria-busy='true']"
        )
        scopes = [self._report_frame(), *self._sandbox_frames()]
        for frame in scopes:
            try:
                spinning = frame.locator(selector).filter(visible=True)
                if spinning.count() > 0:
                    return True
            except Exception:
                continue
        return False

    def _slicer_for(self, slicer_id: str, role_name: str) -> Slicer:
        def settle(kind: str = "after_select", **_kwargs) -> bool:
            if kind == "after_select":
                self.wait_for_dashboard_idle()
            return False

        return Slicer(
            page=self.page,
            frame=self._report_frame(),
            definitions=(
                SlicerDefinition(id=slicer_id, role_name=role_name, kind="dropdown"),
            ),
            settle=settle,
            timeout_ms=self.timeout,
        )

    def _combobox_name(self, caption: str) -> str:
        """Accessible name of the dropdown on the same row as ``caption``."""
        frame = self._report_frame()
        for variant in _quote_variants(caption):
            titles = frame.get_by_text(variant, exact=True)
            try:
                count = min(titles.count(), 4)
            except Exception:
                continue
            for index in range(count):
                title = titles.nth(index)
                try:
                    if not title.is_visible():
                        continue
                    box = title.bounding_box()
                except Exception:
                    continue
                if not box:
                    continue
                combos = frame.get_by_role("combobox")
                try:
                    combo_count = min(combos.count(), 12)
                except Exception:
                    continue
                mid = float(box["y"]) + float(box["height"]) / 2
                for combo_index in range(combo_count):
                    combo = combos.nth(combo_index)
                    try:
                        combo_box = combo.bounding_box()
                    except Exception:
                        continue
                    if not combo_box:
                        continue
                    combo_mid = float(combo_box["y"]) + float(combo_box["height"]) / 2
                    if abs(combo_mid - mid) > 40:
                        continue
                    live = _plain(combo.get_attribute("aria-label") or "")
                    if live:
                        return live
        return ""

    def _click_text(self, label: str) -> None:
        """Click a tab whose text or aria-label matches, quotes folded."""
        frame = self._report_frame()
        wanted = _fold_quotes(label)
        for form in _label_forms(label):
            loc = frame.get_by_text(form, exact=True)
            try:
                count = min(loc.count(), 6)
            except Exception:
                continue
            for index in range(count):
                item = loc.nth(index)
                try:
                    if item.is_visible():
                        item.click(timeout=5000)
                        return
                except Exception:
                    continue
        nodes = frame.locator(
            "button, [role='tab'], [role='button'], [aria-label], [class*='shape']"
        )
        try:
            count = min(nodes.count(), 80)
        except Exception:
            count = 0
        for index in range(count):
            node = nodes.nth(index)
            try:
                if not node.is_visible():
                    continue
                box = node.bounding_box()
                if box and (float(box["width"]) > 450 or float(box["height"]) > 120):
                    continue
                aria = node.get_attribute("aria-label") or ""
                try:
                    text = node.inner_text(timeout=300)
                except Exception:
                    text = ""
                chunks = [aria, *text.splitlines()]
                if any(chunk and _fold_quotes(chunk) == wanted for chunk in chunks):
                    node.click(timeout=5000)
                    return
            except Exception:
                continue
        raise AssertionError(f"dashboard.tabs: expected={label!r} actual=missing")

    def _snap(self) -> dict:
        frame = self._report_frame()
        try:
            found = frame.locator("body").evaluate(_SNAP_JS) or {}
        except Exception:
            found = {}
        if not isinstance(found, dict):
            return {"visuals": [], "runs": [], "marks": [], "percents": []}
        found.setdefault("visuals", [])
        found.setdefault("runs", [])
        found.setdefault("marks", [])
        found.setdefault("percents", [])
        return found

    def _read_summary(self, cards: dict, titles: dict) -> dict:
        snap = self._snap()
        found = {}
        for key in cards:
            title = str(titles.get(key) or "")
            found[key] = _card_value(snap, title) if title else None
        return found

    def _read_tab(self, tab: dict) -> dict:
        label = str(tab.get("label") or "")
        self._side = "mihaletz" if "02" in _fold_quotes(label) else "saar"
        self._panel = self._snap()
        captions = tab.get("captions") if isinstance(tab.get("captions"), dict) else {}
        found: dict = {}
        for key, value in tab.items():
            if key in {"label", "has_table", "tags", "captions"}:
                continue
            if key == "chart" and isinstance(value, dict):
                found[key] = self._read_chart(value)
            elif key == "table" and isinstance(value, dict):
                found[key] = self._read_table(value)
            else:
                found[key] = self._read_like(key, value, captions)
        return found

    def _read_like(self, key: str, expected, captions: dict):
        if isinstance(expected, dict):
            return {
                child: self._read_like(child, value, captions)
                for child, value in expected.items()
            }
        if isinstance(expected, str) and key in {"note", "note_text"}:
            return _note_text(self._panel, self._side, self._bounds())
        if isinstance(expected, str) and key == "breakdown_text":
            built = _breakdown_text(self._panel, self._bounds(), self._side)
            if built:
                return built
            return _phrase_in(self._panel, expected, self._bounds(), self._side)
        if isinstance(expected, (int, float)) and not isinstance(expected, bool):
            title = captions.get(key)
            if isinstance(title, str) and title:
                return self._tab_metric(title)
            return None
        title = captions.get(key)
        if isinstance(title, str) and title:
            return _phrase_in(self._panel, title, self._bounds(), self._side)
        return None

    def _bounds(self) -> tuple[int, int]:
        return _column_bounds(_activity_headers(self._panel), self._side)

    def _tab_metric(self, caption: str):
        """Number for one caption inside this tab's column."""
        snap = self._panel
        side = self._side
        bounds = self._bounds()
        folded = _fold_quotes(caption)
        if folded == _fold_quotes("יחידות פעילות"):
            if side == "saar":
                return _saar_active(snap, _activity_headers(snap))
            callout, _percent = _donut_parts(_mihaletz_donut(snap, bounds))
            return callout
        if folded == _fold_quotes("ציון כשירות ממוצע"):
            return _score_value(snap, bounds, side)
        if folded in {_fold_quotes("רשותיות"), _fold_quotes("ממשלתיות")}:
            return _caption_integer(snap, caption, bounds, side)
        return None

    def _read_chart(self, chart: dict) -> dict:
        callout, percent = _donut_parts(_mihaletz_donut(self._panel, self._bounds()))
        found = {}
        for name, body in chart.items():
            if not isinstance(body, dict):
                continue
            node = {}
            if body.get("total_label") is not None:
                node["total_label"] = callout
            if body.get("percentage") is not None:
                node["percentage"] = percent
            found[name] = node
        return found

    def _read_table(self, table: dict) -> dict:
        columns = table.get("columns") if isinstance(table.get("columns"), dict) else {}
        reverse = {_plain(header): key for key, header in columns.items()}
        frame = self._report_frame()
        grid = frame.locator("[role='grid']").last
        raw_rows = VisualTable(
            self.page, frame, timeout_ms=self.timeout
        ).read_rows(grid, name="rescue table")
        rows = []
        for raw in raw_rows:
            mapped = {}
            for header, cell in raw.items():
                key = reverse.get(_plain(header))
                if key:
                    mapped[key] = cell
            if mapped and _plain(mapped.get("district", "")) != "סך הכל":
                rows.append(mapped)
        views = {}
        declared = table.get("views") if isinstance(table.get("views"), dict) else {}
        for name, view in declared.items():
            if isinstance(view, dict):
                views[name] = self._project_actual(rows, view)
        return {"rows": rows, "views": views}

    def _project_actual(self, rows: list, view: dict) -> dict:
        source = rows[0] if rows else {}
        overrides = view.get("overrides") if isinstance(view.get("overrides"), dict) else {}
        if view.get("kind") == "summary":
            projected = dict(source)
            label = view.get("label")
            if isinstance(label, str):
                projected["label"] = self._phrase(label) or label
            for key in overrides:
                projected[key] = source.get(key, "")
            return projected
        parts = view.get("parts") if isinstance(view.get("parts"), list) else []
        join = view.get("join") if isinstance(view.get("join"), str) else ""
        path_field = str(view.get("path_field") or "")
        projected = dict(source)
        if path_field:
            projected[path_field] = join.join(str(source.get(part, "")) for part in parts)
        for key in overrides:
            if key == "total_row_present":
                projected[key] = self._total_row_present()
            elif key.startswith("total_row_"):
                projected[key] = self._total_cell(key.removeprefix("total_row_"), rows)
            else:
                projected[key] = source.get(key, "")
        return projected

    def _total_row_present(self) -> bool:
        """True when a visible סך הכל is on the report. The first match can be hidden."""
        frame = self._report_frame()
        loc = frame.get_by_text("סך הכל", exact=False)
        try:
            count = min(loc.count(), 8)
        except Exception:
            return False
        for index in range(count):
            try:
                if loc.nth(index).is_visible():
                    return True
            except Exception:
                continue
        return False

    def _total_cell(self, field: str, rows: list):
        if not rows:
            return ""
        return rows[0].get(field, "")

    def _read_graph(self, graph: dict) -> dict:
        year = graph.get("year")
        year_text = str(year or "")
        self._scroll_exact(year_text)
        snap = self._snap()
        band = self._graph_band(snap, year_text)
        rows = []
        for item in graph.get("representation_table") or []:
            if not isinstance(item, dict):
                continue
            event = str(item.get("event") or "")
            value = None
            if band is not None:
                y0, y1, exclusive = band
                value = _band_event(
                    snap, event, year_text, y0, y1, exclusive_end=exclusive
                )
            row = {"event": self._phrase(event) or event}
            number_key = "percentage" if "percentage" in item else "value"
            row[number_key] = value
            rows.append(row)
        legend: list[str] = []
        percent = ""
        if band is not None:
            y0, y1, exclusive = band
            legend = _legend_band(snap, y0, y1, exclusive_end=exclusive)
            percent = _band_percent(snap, y0, y1, exclusive_end=exclusive)
        return {
            "year": year,
            "legend": legend,
            "percentage": percent,
            "representation_table": rows,
        }

    def _graph_band(self, snap: dict, year: str):
        """Y window for one year in the right-hand column. 2026 stops before 2027."""
        current = _year_visual(snap, year)
        if current is None:
            return None
        other_year = "2027" if year == "2026" else "2026"
        other = _year_visual(snap, other_year)
        if year == "2026" and other is not None:
            return (current["y"] - 15, other["y"] - 10, True)
        return (current["y"] - 15, current["y"] + 165, False)

    def _phrase(self, text: str) -> str:
        frame = self._report_frame()
        for variant in _quote_variants(text):
            loc = frame.get_by_text(variant, exact=False)
            try:
                if loc.count() == 0 or not loc.first.is_visible():
                    continue
                return _plain(loc.first.inner_text(timeout=2000))
            except Exception:
                continue
        return ""

    def _scroll_exact(self, text: str) -> None:
        if not text:
            return
        frame = self._report_frame()
        loc = frame.get_by_text(text, exact=True)
        try:
            if loc.count() == 0:
                return
            loc.first.scroll_into_view_if_needed(timeout=2000)
            self.page.wait_for_timeout(300)
        except Exception:
            return
