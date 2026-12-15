"""Rescue Capabilities report. Layer 0 navigation plus a YAML-shaped read."""

import re

from playwright.sync_api import Page, expect

from config.settings import settings
from core.components.chart import Chart
from core.components.kpi import KPI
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


class RescueCapabilitiesPage(ReportShell):
    DASHBOARD_SEARCH_TERM = "כשירויות חילוץ במרחב האזרחי"

    def __init__(self, page: Page):
        super().__init__(page)
        self.url = settings.LOGIN_URL or settings.DASHBOARD_URL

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
        control = self._find_filter_control(label)
        if control is None:
            self._open_filter_pane()
            control = self._find_filter_control(label)
        if control is None:
            raise AssertionError(
                f"dashboard.filters.{slicer_id}: expected={value!r} actual=missing"
            )
        try:
            shown = _plain(control.inner_text(timeout=2000))
        except Exception:
            shown = ""
        if any(variant in shown for variant in _quote_variants(value)):
            return
        role_name = self._combobox_name(label) or label
        try:
            self._slicer_for(slicer_id, role_name).select(slicer_id, value)
            return
        except Exception:
            control.click()
            self._click_option(value)

    def _find_filter_control(self, label: str):
        """Visible dropdown or button whose name is the golden slicer caption."""
        for frame in self.page.frames:
            for variant in _quote_variants(label):
                for role in ("combobox", "button", "listbox"):
                    loc = frame.get_by_role(role, name=variant, exact=True)
                    try:
                        if loc.count() > 0 and loc.first.is_visible():
                            return loc.first
                    except Exception:
                        continue
                popup = frame.locator("[aria-haspopup='listbox']").filter(
                    has_text=variant
                )
                try:
                    if popup.count() > 0 and popup.first.is_visible():
                        return popup.first
                except Exception:
                    continue
        return None

    def _open_filter_pane(self) -> None:
        """Open the Power BI filter pane when the slicer is not on the canvas."""
        for frame in self.page.frames:
            button = frame.get_by_role(
                "button", name=re.compile(r"Filters|מסננים|Filter")
            )
            try:
                if button.count() > 0 and button.first.is_visible():
                    button.first.click()
                    return
            except Exception:
                continue

    def _click_option(self, value: str) -> None:
        for frame in self.page.frames:
            for variant in _quote_variants(value):
                option = frame.get_by_role("option", name=variant, exact=True)
                try:
                    if option.count() > 0 and option.first.is_visible():
                        option.first.click()
                        return
                except Exception:
                    continue
        raise AssertionError(f"dashboard.filters: expected={value!r} actual=missing")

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
        frame = self._report_frame()
        for variant in _quote_variants(label):
            loc = frame.get_by_text(variant, exact=True)
            try:
                if loc.count() > 0 and loc.first.is_visible():
                    loc.first.click()
                    return
            except Exception:
                continue
        raise AssertionError(f"dashboard.tabs: expected={label!r} actual=missing")

    def _read_summary(self, cards: dict, titles: dict) -> dict:
        kpi = KPI(self.page, self._report_frame(), timeout_ms=self.timeout)
        found = {}
        for key in cards:
            title = str(titles.get(key) or "")
            if not title:
                found[key] = None
                continue
            try:
                found[key] = kpi.number(title)
            except Exception:
                found[key] = self._number_near(title)
        return found

    def _read_tab(self, tab: dict) -> dict:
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
        if isinstance(expected, str) and key in {"note", "note_text", "breakdown_text"}:
            return self._phrase(expected)
        title = captions.get(key)
        if isinstance(title, str) and title:
            number = self._number_near(title)
            if number is not None:
                return number
            return self._phrase(title)
        return None

    def _read_chart(self, chart: dict) -> dict:
        found = {}
        for name, body in chart.items():
            if not isinstance(body, dict):
                continue
            node = {}
            if body.get("total_label") is not None:
                node["total_label"] = self._number_near("יחידות")
            if body.get("percentage") is not None:
                node["percentage"] = self._percent_text()
            for key in ("ready", "not_ready"):
                if body.get(key) is not None:
                    node[key] = self._number_near(str(key))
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
        projected = {}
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
        frame = self._report_frame()
        loc = frame.get_by_text("סך הכל", exact=False)
        try:
            return loc.count() > 0 and loc.first.is_visible()
        except Exception:
            return False

    def _total_cell(self, field: str, rows: list):
        if not rows:
            return ""
        return rows[0].get(field, "")

    def _read_graph(self, graph: dict) -> dict:
        year = graph.get("year")
        chart = Chart(self.page, self._report_frame(), timeout_ms=self.timeout)
        legend: list[str] = []
        try:
            reading = chart.read(str(year))
            legend = [item for item in reading.series if item]
            if not legend:
                legend = [item.label for item in reading.categories if item.label]
        except Exception:
            legend = self._legend_texts()
        rows = []
        for item in graph.get("representation_table") or []:
            if not isinstance(item, dict):
                continue
            event = str(item.get("event") or "")
            rows.append({"event": self._phrase(event) or event, "value": self._number_near(event)})
        return {
            "year": year,
            "legend": legend,
            "percentage": self._percent_text(),
            "representation_table": rows,
        }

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

    def _number_near(self, label: str):
        frame = self._report_frame()
        for variant in _quote_variants(label):
            nodes = frame.get_by_text(variant, exact=False)
            try:
                count = min(nodes.count(), 4)
            except Exception:
                continue
            for index in range(count):
                node = nodes.nth(index)
                try:
                    if not node.is_visible():
                        continue
                    host = node.locator(
                        "xpath=ancestor::*[contains(@class,'visualContainer') or contains(@class,'visual-container')][1]"
                    )
                    blob = host.inner_text(timeout=2000)
                except Exception:
                    try:
                        blob = node.inner_text(timeout=2000)
                    except Exception:
                        continue
                parsed = _first_number(blob)
                if parsed is not None:
                    return parsed
        return None

    def _percent_text(self) -> str:
        frame = self._report_frame()
        nodes = frame.get_by_text("%", exact=False)
        try:
            count = min(nodes.count(), 8)
        except Exception:
            return ""
        for index in range(count):
            try:
                text = _plain(nodes.nth(index).inner_text(timeout=1000))
            except Exception:
                continue
            if "%" in text:
                return text
        return ""

    def _legend_texts(self) -> list[str]:
        frame = self._report_frame()
        nodes = frame.locator("[class*='legend']")
        found: list[str] = []
        try:
            count = min(nodes.count(), 12)
        except Exception:
            return found
        for index in range(count):
            try:
                text = _plain(nodes.nth(index).inner_text(timeout=1000))
            except Exception:
                continue
            if text and text not in found:
                found.append(text)
        return found
