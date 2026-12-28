"""Offline characterization of generic Power BI actions across dashboards."""

from types import SimpleNamespace

import pytest
from playwright.sync_api import Error as PlaywrightError

from core.base_page import BasePage
from core.components.slicer import Slicer
from core.components.visual_table import VisualTable
from core.errors import ReadError


def _instance(cls, page):
    obj = cls.__new__(cls)
    BasePage.__init__(obj, page)
    return obj


class OverlayBrowser:
    def __init__(self, backdrop=False, fail=None):
        self.calls = []
        self.backdrop = backdrop
        self.fail = fail or set()
        self.keyboard = SimpleNamespace(press=self.press)
        self.first = self

    def press(self, key):
        self.calls.append(("press", key))
        if "escape" in self.fail:
            raise PlaywrightError("escape failed")

    def locator(self, selector):
        assert selector == ".cdk-overlay-backdrop-showing"
        return self

    def count(self):
        return int(self.backdrop)

    def click(self):
        self.calls.append(("backdrop",))
        if "backdrop" in self.fail:
            raise PlaywrightError("backdrop failed")

    def wait_for_timeout(self, ms):
        self.calls.append(("wait", ms))


def _overlay_call(kind, browser):
    from pages.alerts_analysis.population_page import AlertsPopulationPage
    from pages.authorities_status.page import AuthoritiesStatusPage
    from pages.credit_consumption.page import CreditConsumptionPage
    from pages.public_inquiries.page import PublicInquiriesPage
    from pages.alerts_analysis.status_picture_page import StatusPicturePage

    pages = {
        "population": (AlertsPopulationPage, "_dismiss_overlay"),
        "status": (StatusPicturePage, "_dismiss_overlay"),
        "credit": (CreditConsumptionPage, "_dismiss_overlay"),
        "authorities": (AuthoritiesStatusPage, "_dismiss_context_menu"),
        "inquiries": (PublicInquiriesPage, "_dismiss_menu"),
    }
    if kind == "table":
        obj = VisualTable.__new__(VisualTable)
        obj._page = browser
        return obj._dismiss_menu
    if kind == "slicer":
        obj = Slicer.__new__(Slicer)
        obj._page = browser
        return obj.close_open
    cls, method = pages[kind]
    obj = _instance(cls, browser)
    obj._report_frame = lambda: browser
    return getattr(obj, method)


@pytest.mark.parametrize("backdrop", [False, True])
@pytest.mark.parametrize(
    "kind,escape",
    [
        ("population", []),
        ("status", []),
        ("credit", [("press", "Escape")]),
        ("authorities", [("press", "Escape"), ("wait", 150)] * 2),
        ("inquiries", [("press", "Escape")]),
        ("table", [("press", "Escape")]),
        ("slicer", [("press", "Escape")] * 2),
    ],
)
def test_overlay_dismissal(kind, escape, backdrop):
    """Objective: Preserve overlay dismissal for each dashboard and shared component.

    Preconditions / Active Filters: A fake browser with or without an overlay backdrop.

    Test Steps:
    1. Dismiss the overlay through the existing dashboard or component method.

    Expected Result: Escape presses, waits, and backdrop clicks match the previous sequence.
    """
    browser = OverlayBrowser(backdrop)
    _overlay_call(kind, browser)()
    expected = list(escape)
    if backdrop and kind in ("population", "status", "credit"):
        expected.append(("backdrop",))
    assert browser.calls == expected


@pytest.mark.parametrize(
    "kind,fail,expected",
    [
        ("population", "backdrop", [("backdrop",)]),
        ("credit", "escape", [("press", "Escape")]),
        ("credit", "backdrop", [("press", "Escape"), ("backdrop",)]),
        ("authorities", "escape", [("press", "Escape")]),
        ("inquiries", "escape", [("press", "Escape")]),
        ("table", "escape", [("press", "Escape")]),
        ("slicer", "escape", [("press", "Escape")]),
    ],
)
def test_overlay_dismissal_failure(kind, fail, expected):
    """Objective: Preserve errors raised while dismissing overlays.

    Preconditions / Active Filters: A fake browser that fails during dismissal.

    Test Steps:
    1. Dismiss an overlay and capture the resulting error.

    Expected Result: The failure is reported and the remaining actions match previous behavior.
    """
    browser = OverlayBrowser(True, {fail})
    with pytest.raises((PlaywrightError, ReadError)):
        _overlay_call(kind, browser)()
    assert browser.calls == expected


def test_period_menu_dismissal():
    """Objective: Preserve closing a period menu through its own control.

    Preconditions / Active Filters: An expanded fake period control.

    Test Steps:
    1. Close the credit consumption period menu.

    Expected Result: The header is restored, the control is toggled, and Escape is sent to the control.
    """
    from pages.credit_consumption.page import CreditConsumptionPage

    browser = OverlayBrowser()
    obj = _instance(CreditConsumptionPage, browser)
    obj._restore_visual_header = lambda control: browser.calls.append(("restore",))
    obj._period_expanded = lambda control: True
    obj._click_period_control = lambda control: browser.calls.append(("toggle",))
    control = SimpleNamespace(press=lambda key: browser.calls.append(("control", key)))
    obj._close_period_menu(control)
    assert browser.calls == [("restore",), ("toggle",), ("control", "Escape")]


def test_fleet_tooltip_dismissal():
    """Objective: Preserve fleet tooltip dismissal.

    Preconditions / Active Filters: A fake fleet dashboard with a visible tooltip.

    Test Steps:
    1. Dismiss the tooltip.

    Expected Result: Escape is sent before the pointer moves away from the visual.
    """
    from pages.fleet.page import MainDashboardPage

    browser = OverlayBrowser()
    browser.mouse = SimpleNamespace(move=lambda *a, **k: browser.calls.append(("move",)))
    obj = _instance(MainDashboardPage, browser)
    obj.clear_filters_btn = SimpleNamespace(hover=lambda **k: browser.calls.append(("filters",)))
    obj.total_vehicles_kpi = SimpleNamespace(hover=lambda **k: browser.calls.append(("kpi",)))
    obj._tooltip_is_visible = lambda: False
    obj.dismiss_tooltip()
    assert browser.calls == [("press", "Escape"), ("filters",), ("move",), ("kpi",)]


import importlib
import sys


class InputField:
    def __init__(self, calls, name="field"):
        self.calls = calls
        self.name = name
        self.visible = True
        self.current = ""
        self.box = {"x": 10, "y": 20, "width": 30, "height": 40}
        self.press_errors = 0
        self.fill_error = None
        self.value_error = None

    @property
    def first(self):
        return self

    def locator(self, selector):
        self.calls.append(("locate", selector))
        return self

    def or_(self, other):
        return self

    def filter(self, **kwargs):
        return self

    def is_visible(self, **kwargs):
        self.calls.append(("is_visible", tuple(sorted(kwargs.items()))))
        return self.visible

    def click(self, *args, **kwargs):
        self.calls.append((self.name, "click", args, tuple(sorted(kwargs.items()))))

    def fill(self, value, **kwargs):
        self.calls.append((self.name, "fill", value, tuple(sorted(kwargs.items()))))
        if self.fill_error:
            raise self.fill_error

    def press(self, key, **kwargs):
        self.calls.append((self.name, "press", key, tuple(sorted(kwargs.items()))))
        if self.press_errors:
            self.press_errors -= 1
            raise PlaywrightError("press failed")

    def press_sequentially(self, value, **kwargs):
        self.calls.append((self.name, "sequential", value, tuple(sorted(kwargs.items()))))

    def type(self, value):
        self.calls.append((self.name, "type", value))

    def input_value(self, **kwargs):
        return self.current

    def bounding_box(self):
        return self.box

    def count(self):
        return 0


class InputExpect:
    def __init__(self, field):
        self.field = field

    def to_be_visible(self, **kwargs):
        self.field.calls.append((self.field.name, "visible", tuple(sorted(kwargs.items()))))

    def to_have_value(self, value, **kwargs):
        self.field.calls.append((self.field.name, "verify", tuple(sorted(kwargs.items()))))
        if self.field.value_error:
            raise self.field.value_error


def _input_setup(monkeypatch, module, cls):
    calls = []
    field = InputField(calls)
    keyboard = InputField(calls, "keyboard")
    mouse = InputField(calls, "mouse")
    page = SimpleNamespace(keyboard=keyboard, mouse=mouse)
    obj = _instance(getattr(importlib.import_module(module), cls), page)
    obj._report_frame = lambda: field
    obj._dismiss_overlay = lambda: calls.append(("dismiss",))
    obj.retry_with_backoff = lambda fn, **kwargs: fn(1000)
    for name in (module, "core.components.input"):
        if name == "core.components.input":
            try:
                importlib.import_module(name)
            except ModuleNotFoundError:
                continue
        monkeypatch.setattr(sys.modules[name], "expect", InputExpect, raising=False)
    return obj, field, calls


@pytest.mark.parametrize(
    "module,cls,args",
    [
        ("pages.alerts_analysis.population_page", "AlertsPopulationPage", ("Start", "01/01")),
        ("pages.alerts_analysis.status_picture_page", "StatusPicturePage", ("Start", "01/01")),
        ("pages.credit_consumption.page", "CreditConsumptionPage", ("Start", "Begin", "01/01")),
    ],
    ids=[
        "pages.alerts_analysis.population_page-AlertsPopulationPage-args0",
        "pages.status_picture.status_picture_page-StatusPicturePage-args1",
        "pages.credit_consumption.credit_consumption_page-CreditConsumptionPage-args2",
    ],
)
def test_date_input_filling(monkeypatch, module, cls, args):
    """Objective: Preserve filling and submitting date inputs.

    Preconditions / Active Filters: A visible fake input.

    Test Steps:
    1. Fill the input through the dashboard method.

    Expected Result: The overlay is dismissed, the field is filled, and Enter submits it.
    """
    obj, field, calls = _input_setup(monkeypatch, module, cls)
    assert obj._fill_input(*args) is None
    actions = [c for c in calls if c[0] != "locate"]
    expected = [
        ("dismiss",),
        ("field", "visible", (("timeout", obj.timeout),)),
        ("field", "click", (), (("force", True),)),
        ("field", "fill", "01/01", ()),
        ("field", "press", "Enter", ()),
        ("dismiss",),
    ]
    if cls == "CreditConsumptionPage":
        expected.insert(0, ("is_visible", (("timeout", 1000),)))
    assert actions == expected
    assert calls[0] == ("locate", "input[aria-label^='Start']")


def test_optional_and_exact_inputs(monkeypatch):
    """Objective: Preserve hidden optional inputs and exact-label lookup.

    Preconditions / Active Filters: Fake credit consumption and population pages.

    Test Steps:
    1. Fill a hidden credit consumption input.
    2. Fill a population input by its exact label.

    Expected Result: The hidden input is unchanged and the exact label selects the population input.
    """
    obj, field, calls = _input_setup(
        monkeypatch, "pages.credit_consumption.page", "CreditConsumptionPage"
    )
    field.visible = False
    assert obj._fill_input("Start", "Begin", "0") is None
    assert [c[0] for c in calls] == ["locate", "locate", "is_visible"]

    obj, field, calls = _input_setup(
        monkeypatch, "pages.alerts_analysis.population_page", "AlertsPopulationPage"
    )
    obj._fill_exact("Exact", "0")
    assert calls[0] == ("locate", "input[aria-label='Exact']")
    assert ("field", "fill", "0", ()) in calls


@pytest.mark.parametrize("scenario", ["success", "missing", "failure", "read_error"])
def test_tab_input_filling(monkeypatch, scenario):
    """Objective: Preserve Tab submission and resolution of replaced inputs.

    Preconditions / Active Filters: A fake public inquiries date input.

    Test Steps:
    1. Fill an available, missing, or failing input.

    Expected Result: Success resolves the field again; failures raise ReadError.
    """
    obj, field, calls = _input_setup(monkeypatch, "pages.public_inquiries.page", "PublicInquiriesPage")

    def resolve(*args):
        calls.append(("resolve",))
        return None if scenario == "missing" else field

    obj._date_input = resolve
    if scenario == "failure":
        field.fill_error = PlaywrightError("fill failed")
    elif scenario == "read_error":
        field.fill_error = ReadError("read failed")
    if scenario in ("failure", "read_error"):
        with pytest.raises(ReadError):
            obj._fill_date_input("Start", "Begin", "0")
        assert calls.count(("resolve",)) == 1
        return
    result = obj._fill_date_input("Start", "Begin", "0")
    if scenario == "missing":
        assert result is False
        assert calls == [("resolve",)]
    else:
        assert result is True
        assert calls == [
            ("resolve",),
            ("field", "click", (), (("force", True),)),
            ("field", "fill", "0", ()),
            ("field", "press", "Tab", ()),
            ("resolve",),
        ]


@pytest.mark.parametrize(
    "scenario", ["success", "recover", "page_enter", "missing", "mismatch", "displayed", "read_error"]
)
def test_recovering_input_filling(monkeypatch, scenario):
    """Objective: Preserve recovery when a date input is replaced.

    Preconditions / Active Filters: A fake Hosen date textbox.

    Test Steps:
    1. Fill the textbox under successful and failing submission conditions.

    Expected Result: Recovery uses a fresh field and stops after two unsuccessful attempts.
    """
    obj, field, calls = _input_setup(monkeypatch, "pages.hosen_status.page", "HosenStatusPage")
    obj._date_textbox = lambda label: None if scenario == "missing" else field
    obj._screen_3_settle = lambda stage: calls.append(("settle", stage))
    obj._read_textbox_date = lambda label: "01/01" if scenario == "displayed" else "other"
    field.current = "01/01"
    if scenario == "recover":
        field.press_errors = 1
    elif scenario == "page_enter":
        field.press_errors = 2
    elif scenario in ("mismatch", "displayed"):
        field.value_error = AssertionError("wrong value")
    elif scenario == "read_error":
        field.value_error = ReadError("read failed")

    if scenario == "missing":
        with pytest.raises(KeyError):
            obj._fill_date_textbox("Start", "01/01")
        assert calls == []
        return
    if scenario == "mismatch":
        with pytest.raises(AssertionError, match="expected"):
            obj._fill_date_textbox("Start", "01/01")
    elif scenario == "read_error":
        with pytest.raises(ReadError):
            obj._fill_date_textbox("Start", "01/01")
    else:
        assert obj._fill_date_textbox("Start", "01/01") is None

    fills = [c for c in calls if c[:2] == ("field", "fill")]
    assert len(fills) == (2 if scenario == "mismatch" else 1)
    presses = [c for c in calls if c[:2] == ("field", "press")]
    count = 2 if scenario in ("recover", "page_enter", "mismatch") else 1
    assert presses == [("field", "press", "Enter", (("timeout", 3000),))] * count
    assert (("keyboard", "press", "Enter", ()) in calls) == (scenario == "page_enter")


@pytest.mark.parametrize("kind", ["marsal", "authorities"])
@pytest.mark.parametrize("scenario", ["success", "missing", "current"])
def test_keyboard_input_filling(monkeypatch, kind, scenario):
    """Objective: Preserve keyboard replacement of input values.

    Preconditions / Active Filters: A fake field or a point within a report frame.

    Test Steps:
    1. Enter a value using the dashboard's keyboard input method.

    Expected Result: The field is triple-clicked, selected, typed, and submitted in order.
    """
    if kind == "marsal":
        obj, field, calls = _input_setup(monkeypatch, "pages.marsal.page", "MarsalPage")
    else:
        obj, field, calls = _input_setup(monkeypatch, "pages.authorities_status.page", "AuthoritiesStatusPage")
        monkeypatch.setattr(importlib.import_module("pages.authorities_status.common"), "expect", InputExpect, raising=False)
    if scenario == "missing":
        field.box = None
    obj._displayed = lambda f: "01/01" if scenario == "current" else ""
    obj.wait_for_dashboard_idle = lambda: calls.append(("idle",))
    obj._block_settle = lambda stage: calls.append(("idle",))
    obj._report_content_frame = lambda: SimpleNamespace(frame_element=lambda: field)

    def run():
        if kind == "marsal":
            return obj._write_input(field, "01/01")
        return obj._type_into_date({"x": 2, "y": 3}, "01/01")

    if scenario == "missing":
        with pytest.raises(Exception):
            run()
        assert calls == []
        return
    run()
    if kind == "marsal" and scenario == "current":
        assert calls == []
        return
    point = (25.0, 40.0) if kind == "marsal" else (12.0, 23.0)
    assert calls == [
        ("mouse", "click", point, (("click_count", 3),)),
        ("keyboard", "press", "Control+A", ()),
        ("keyboard", "type", "01/01"),
        ("keyboard", "press", "Enter", ()),
        ("keyboard", "press", "Escape" if kind == "marsal" else "Tab", ()),
        ("idle",),
    ]


def test_sequential_period_input(monkeypatch):
    """Objective: Preserve sequential typing in the credit period search.

    Preconditions / Active Filters: A fake period popup whose search stops after typing.

    Test Steps:
    1. Select a period and interrupt the search after the value is typed.

    Expected Result: The search field is clicked, cleared, and typed with a 40 ms delay.
    """
    obj, field, calls = _input_setup(
        monkeypatch, "pages.credit_consumption.page", "CreditConsumptionPage"
    )
    obj._period_dropdown = lambda: field
    obj._visible_period_control = lambda: field
    obj._period_shows = lambda *args: False
    obj._slicer_settle = lambda *args: None
    obj._clear_period_visual = lambda *args: None
    obj._open_period_menu = lambda *args: field
    obj._uncheck_other_periods = lambda *args: None
    obj._period_expanded = lambda *args: True

    def stop(*args):
        raise RuntimeError("stop after typing")

    obj._period_row = stop
    with pytest.raises(RuntimeError, match="stop after typing"):
        obj._select_period("May")
    assert [c for c in calls if c[0] != "locate"] == [
        ("field", "visible", (("timeout", obj.timeout),)),
        ("field", "visible", (("timeout", obj.timeout),)),
        ("field", "click", (), ()),
        ("field", "fill", "", ()),
        ("field", "sequential", "May", (("delay", 40),)),
    ]


@pytest.mark.parametrize("kind", ["hosen", "rescue"])
def test_inline_filter_input(monkeypatch, kind):
    """Objective: Preserve forced filling of inline filter inputs.

    Preconditions / Active Filters: A fake filter token input.

    Test Steps:
    1. Enter a filter value and stop after submission.

    Expected Result: The input is force-clicked, force-filled, and submitted with Enter.
    """
    module, cls = (
        ("pages.hosen_status.page", "HosenStatusPage")
        if kind == "hosen"
        else ("pages.rescue_capabilities.page", "RescueCapabilitiesPage")
    )
    obj, field, calls = _input_setup(monkeypatch, module, cls)
    field.box = {"x": 0, "y": 0, "width": 100, "height": 30}
    field.count = lambda: 1
    field.url = "Sandbox"
    obj.page.frames = [field]
    obj.page.viewport_size = {"width": 1600, "height": 900}
    field.nth = lambda index: field

    def stop(*args):
        raise RuntimeError("stop after input")

    if kind == "hosen":
        obj._smart_filter_label = stop
    else:
        obj._pin_token_shell = lambda *args: (field, 0)
        obj._field_box = lambda *args: field.box
        obj._shell_has_value = stop

    with pytest.raises(RuntimeError, match="stop after input"):
        if kind == "hosen":
            obj._select_smart_filter(("Filter",), "0")
        else:
            obj._select_filter("filter", "Filter", "0")
    click_options = (("force", True),) if kind == "hosen" else (("force", True), ("timeout", 5000))
    assert [c for c in calls if c[0] == "field"] == [
        ("field", "click", (), (("timeout", 5000),)),
        ("field", "click", (), click_options),
        ("field", "fill", "0", (("force", True),)),
        ("field", "press", "Enter", ()),
    ]


@pytest.mark.parametrize("scenario", ["search", "clear", "button", "empty"])
def test_slicer_search_input(monkeypatch, scenario):
    """Objective: Preserve slicer search and clearing.

    Preconditions / Active Filters: A fake slicer with search, submit, and clear controls.

    Test Steps:
    1. Search or clear the slicer.

    Expected Result: Input actions and settle callbacks retain their original order.
    """
    calls = []
    field = InputField(calls)
    submit = InputField(calls, "submit")
    clear = InputField(calls, "clear")
    clear.count = lambda: int(scenario == "button")
    field.current = "" if scenario == "empty" else "old"
    slicer = Slicer.__new__(Slicer)
    slicer._page = SimpleNamespace()
    slicer._timeout = 1000
    slicer._search_parts = lambda sid: (field, submit, clear)
    slicer._call_settle = lambda stage, **kwargs: calls.append(("settle", stage))
    slicer.retry_owner = lambda: SimpleNamespace(retry_with_backoff=lambda fn, **kwargs: fn(1000))
    monkeypatch.setattr(importlib.import_module("core.components.slicer"), "expect", InputExpect)
    try:
        shared = importlib.import_module("core.components.input")
    except ModuleNotFoundError:
        shared = None
    if shared is not None:
        monkeypatch.setattr(shared, "expect", InputExpect)

    if scenario == "search":
        slicer.search("s", 0)
        assert calls == [
            ("settle", "before_search"),
            ("field", "visible", (("timeout", 1000),)),
            ("field", "click", (), (("force", True),)),
            ("field", "fill", "0", ()),
            ("submit", "click", (), (("force", True),)),
            ("settle", "after_search"),
        ]
    else:
        slicer.clear_search("s")
        if scenario == "empty":
            assert calls == []
        elif scenario == "button":
            assert calls == [
                ("settle", "before_search"),
                ("clear", "click", (), (("force", True),)),
                ("settle", "after_search"),
            ]
        else:
            assert calls == [
                ("settle", "before_search"),
                ("field", "click", (), (("force", True),)),
                ("field", "fill", "", ()),
                ("field", "press", "Enter", ()),
                ("settle", "after_search"),
            ]


import re


class VisualNode:
    def __init__(self, name, text="", box=(100, 100), exists=True):
        self.name = name
        self.text = text
        self.box = None if box is None else {"x": 0, "y": 0, "width": box[0], "height": box[1]}
        self.exists = exists
        self.items = [self]
        self.ancestors = {}
        self.texts = {}
        self.roles = {}
        self.containers = []
        self.markers = {}
        self.error = None
        self.marked = False
        self.evaluations = []

    def __repr__(self):
        return f"VisualNode({self.name})"

    @property
    def first(self):
        return self.items[0] if self.items else self

    def nth(self, index):
        return self.items[index]

    def count(self):
        if self.error:
            raise self.error
        return len(self.items) if self.exists else 0

    def filter(self, **kwargs):
        return self

    def inner_text(self, **kwargs):
        if self.error:
            raise self.error
        return self.text

    def bounding_box(self, **kwargs):
        if self.error:
            raise self.error
        return self.box

    def get_by_text(self, text, **kwargs):
        if isinstance(text, re.Pattern):
            kind = "regex"
        elif kwargs.get("exact") is True:
            kind = "exact"
        else:
            kind = "text"
        return self.texts.get(kind, VisualNode("missing", exists=False))

    def get_by_role(self, role, **kwargs):
        return self.roles.get(role, VisualNode("missing", exists=False))

    def locator(self, selector):
        if "ancestor" in selector or selector == "xpath=..":
            if selector == "xpath=..":
                key = "parent"
            else:
                match = re.search(r"\[(\d+)\]$", selector)
                key = match.group(1) if match else "1"
            if key in self.ancestors:
                return self.ancestors[key]
            if selector in self.ancestors:
                return self.ancestors[selector]
            for candidate, node in self.ancestors.items():
                if candidate.startswith("match:") and candidate[6:] in selector:
                    return node
            return VisualNode("missing", exists=False)
        if selector.startswith("[") and selector.endswith("='active']"):
            return self.markers.get(selector, VisualNode("missing", exists=False))
        return visual_collection(self.containers)

    def evaluate(self, script, *args):
        self.evaluations.append((script, args))
        if self.error:
            raise self.error
        return self.marked


def visual_collection(nodes):
    if not nodes:
        return VisualNode("empty", exists=False)
    collection = VisualNode("collection")
    collection.items = list(nodes)
    return collection


def _visual_page(module, cls):
    obj = _instance(getattr(importlib.import_module(module), cls), SimpleNamespace())
    root = VisualNode("root")
    obj._report_frame = lambda: root
    obj.retry_with_backoff = lambda fn, **kwargs: fn(1000)
    return obj, root


@pytest.mark.parametrize("scenario", ["self", "ancestor", "excluded", "missing"])
def test_population_visual_container(scenario):
    """Objective: Preserve population chart container selection.

    Preconditions / Active Filters: A fake title and its visual ancestors.

    Test Steps:
    1. Find the container for a population chart.

    Expected Result: The nearest container with a number and no other chart title is selected.
    """
    obj, root = _visual_page("pages.alerts_analysis.population_page", "AlertsPopulationPage")
    obj.district_chart_title = lambda: "Other chart"
    obj.DATES_CHART = "Dates"
    obj.HOUR_CHART = "Hours"
    obj.SETTLEMENT_CHART = "Settlements"
    title = VisualNode("title", "Chart 0" if scenario == "self" else "Chart")
    ancestor = VisualNode("ancestor", "Chart 0 Other chart" if scenario == "excluded" else "Chart 0")
    if scenario != "missing":
        title.ancestors["1"] = ancestor
    obj._title_anchor = lambda name: title
    if scenario in ("excluded", "missing"):
        with pytest.raises(AssertionError, match="no visual container"):
            obj._visual_container("Chart")
    else:
        assert obj._visual_container("Chart") is (title if scenario == "self" else ancestor)


@pytest.mark.parametrize("scenario", ["text", "group", "no_ancestor", "missing"])
def test_credit_visual_container(scenario):
    """Objective: Preserve credit consumption visual lookup.

    Preconditions / Active Filters: Fake visible text and named groups.

    Test Steps:
    1. Find a visual by text or by its group name.

    Expected Result: Text takes priority, followed by the group, with the title as fallback.
    """
    obj, root = _visual_page("pages.credit_consumption.page", "CreditConsumptionPage")
    text = VisualNode("text")
    group = VisualNode("group")
    host = VisualNode("host")
    if scenario in ("text", "no_ancestor"):
        root.texts["text"] = text
    if scenario != "missing":
        root.roles["group"] = group
    if scenario != "no_ancestor":
        text.ancestors["1"] = host
        group.ancestors["1"] = host
    if scenario == "missing":
        with pytest.raises(AssertionError, match="no visual container"):
            obj._visual_container("Chart")
    else:
        assert obj._visual_container("Chart") is (text if scenario == "no_ancestor" else host)


@pytest.mark.parametrize("scenario", ["button", "parent", "fallback", "missing"])
def test_credit_kpi_container(scenario):
    """Objective: Preserve climbing from a KPI caption to its card.

    Preconditions / Active Filters: A fake KPI caption and parent elements.

    Test Steps:
    1. Locate the KPI host.

    Expected Result: The first node containing a button is returned, or the visual fallback is used.
    """
    obj, root = _visual_page("pages.credit_consumption.page", "CreditConsumptionPage")
    title = VisualNode("title")
    parent = VisualNode("parent")
    fallback = VisualNode("fallback")
    if scenario != "missing":
        root.texts["text"] = title
    if scenario == "button":
        title.roles["button"] = VisualNode("button")
    elif scenario == "parent":
        title.ancestors["parent"] = parent
        parent.roles["button"] = VisualNode("button")
    obj._visual_container = lambda name: fallback
    expected = {"button": title, "parent": parent, "fallback": fallback, "missing": None}
    assert obj._kpi_host("Caption") is expected[scenario]


@pytest.mark.parametrize("scenario", ["ancestor", "anchor", "button", "group", "missing"])
def test_marsal_visual_container(scenario):
    """Objective: Preserve Marsal title and named KPI container lookup.

    Preconditions / Active Filters: Fake title nodes and named KPI variants.

    Test Steps:
    1. Find the visual container.

    Expected Result: The ordered ancestor is preferred and named buttons precede named groups.
    """
    obj, root = _visual_page("pages.marsal.page", "MarsalPage")
    title = VisualNode("title")
    host = VisualNode("host")
    button = VisualNode("button")
    group = VisualNode("group")
    obj._title_node = lambda name: title if scenario in ("ancestor", "anchor") else None
    obj._named_kpi_variant = lambda name: None if scenario == "missing" else "Variant"
    if scenario == "ancestor":
        title.ancestors["match:data-testid"] = host
    if scenario == "button":
        root.roles["button"] = button
    if scenario in ("button", "group"):
        root.roles["group"] = group
    expected = {"ancestor": host, "anchor": title, "button": button, "group": group, "missing": None}
    assert obj._visual_container("Chart") is expected[scenario]


@pytest.mark.parametrize("scenario", ["exact", "substring", "blocked", "missing", "failure"])
def test_status_picture_visual_container(scenario):
    """Objective: Preserve status picture container text requirements.

    Preconditions / Active Filters: Fake exact and substring title matches.

    Test Steps:
    1. Find a container requiring a phrase and excluding blocked phrases.

    Expected Result: Only a container satisfying all text requirements is returned.
    """
    obj, root = _visual_page("pages.alerts_analysis.status_picture_page", "StatusPicturePage")
    exact = VisualNode("exact", "Chart required 0")
    substring = VisualNode("substring", "Chart")
    ancestor = VisualNode("ancestor", "Chart required 0")
    substring.ancestors["1"] = ancestor
    if scenario == "exact":
        root.texts["exact"] = exact
    if scenario != "missing":
        root.texts["text"] = substring
    if scenario == "blocked":
        ancestor.text += " blocked"
    if scenario == "failure":
        ancestor.error = ReadError("read failed")
        with pytest.raises(ReadError):
            obj._titled_container("Chart", "blocked", required="required")
        return
    expected = {"exact": exact, "substring": ancestor, "blocked": None, "missing": None}
    assert obj._titled_container("Chart", "blocked", required="required") is expected[scenario]


@pytest.mark.parametrize("scenario", ["smallest", "fallback", "anchor", "missing"])
def test_inquiries_visual_container(scenario):
    """Objective: Preserve smallest-container selection and tooltip filtering.

    Preconditions / Active Filters: Fake public inquiries visual containers.

    Test Steps:
    1. Find a container among differently sized candidates or through fallback text.

    Expected Result: The smallest eligible container wins and the first candidate wins a tie.
    """
    obj, root = _visual_page("pages.public_inquiries.page", "PublicInquiriesPage")
    small = VisualNode("too small", box=(20, 20))
    first = VisualNode("first", box=(80, 80))
    tie = VisualNode("tie", box=(80, 80))
    hidden = VisualNode("hidden", box=(50, 50))
    hidden.paintable = False
    large = VisualNode("large", box=(200, 200))
    obj._node_is_paintable = lambda node: getattr(node, "paintable", True)
    title = VisualNode("title")
    host = VisualNode("host")
    filtered = []

    def outside(locator):
        filtered.append(locator)
        return title

    obj._first_outside_tooltip = outside
    if scenario == "smallest":
        root.containers = [small, large, hidden, first, tie]
    elif scenario in ("fallback", "anchor"):
        root.texts["text"] = title
        if scenario == "fallback":
            title.ancestors["1"] = host
    if scenario == "missing":
        with pytest.raises(AssertionError, match="no visual container"):
            obj._visual_container("Chart")
        return
    result = obj._visual_container("Chart")
    assert result is {"smallest": first, "fallback": host, "anchor": title}[scenario]
    assert bool(filtered) == (scenario != "smallest")


@pytest.mark.parametrize("kind", ["ancestor", "grid"])
@pytest.mark.parametrize("present", [False, True])
def test_inquiries_ancestor_containers(kind, present):
    """Objective: Preserve public inquiries ancestor and grid host lookup.

    Preconditions / Active Filters: A fake node with optional visual ancestors.

    Test Steps:
    1. Find the visual surrounding the node.

    Expected Result: The visual ancestor or the original node is returned.
    """
    obj, root = _visual_page("pages.public_inquiries.page", "PublicInquiriesPage")
    node = VisualNode("node")
    host = VisualNode("host", box=(100, 100))
    if present:
        node.ancestors["1"] = host
    obj._node_is_paintable = lambda candidate: True
    method = obj._ancestor_visual_host if kind == "ancestor" else obj._grid_visual_host
    assert method(node) is (host if present else node)


@pytest.mark.parametrize("scenario", ["exclusive", "shared", "tiny", "missing"])
def test_fleet_visual_container(scenario):
    """Objective: Preserve fleet preference for exclusive chart containers.

    Preconditions / Active Filters: Fake fleet chart containers.

    Test Steps:
    1. Find the chart host.

    Expected Result: An exclusive host is preferred over a smaller shared host.
    """
    obj, root = _visual_page("pages.fleet.page", "MainDashboardPage")
    title = VisualNode("title")
    shared = VisualNode("shared", box=(90, 90))
    exclusive = VisualNode("exclusive", box=(150, 150))
    tiny = VisualNode("tiny", box=(20, 20))
    section = VisualNode("section")
    obj.dashboard = root
    obj._chart_title_locator = lambda key: title
    obj._other_chart_titles = lambda key: ("Other",)
    obj._node_contains_any_title = lambda node, titles: node is shared
    obj.chart_section = lambda key: section
    root.containers = {
        "exclusive": [shared, exclusive],
        "shared": [shared],
        "tiny": [tiny],
        "missing": [],
    }[scenario]
    expected = {"exclusive": exclusive, "shared": shared, "tiny": tiny, "missing": section}
    assert obj._chart_visual_host("chart") is expected[scenario]


@pytest.mark.parametrize("kind", ["host", "plot"])
@pytest.mark.parametrize("scenario", ["marked", "unmarked", "absent"])
def test_hosen_marked_visual_container(kind, scenario):
    """Objective: Preserve Hosen browser-side marking of visual containers.

    Preconditions / Active Filters: A fake title node in a Hosen report.

    Test Steps:
    1. Mark and retrieve the surrounding visual.

    Expected Result: The marked visual is returned only when the marker exists.
    """
    obj, root = _visual_page("pages.hosen_status.page", "HosenStatusPage")
    node = VisualNode("node")
    host = VisualNode("host")
    attr = "data-test-host" if kind == "host" else "data-hosen-chart"
    node.marked = scenario != "unmarked"
    if scenario != "absent":
        root.markers[f"[{attr}='active']"] = host
    result = obj._mark_visual_host(node, attr) if kind == "host" else obj._title_visual(node)
    assert result is (host if scenario == "marked" else None)
    assert len(node.evaluations) == 1


@pytest.mark.parametrize("scenario", ["host", "node", "section", "missing"])
def test_authorities_visual_container(scenario):
    """Objective: Preserve authorities phrase and visual text lookup.

    Preconditions / Active Filters: Fake authorities text nodes and named sections.

    Test Steps:
    1. Find a visual for a phrase and read its text.

    Expected Result: Visual ancestors precede original nodes and section fallbacks.
    """
    obj, root = _visual_page("pages.authorities_status.page", "AuthoritiesStatusPage")
    node = VisualNode("node", "node text")
    host = VisualNode("host", "0")
    host.scroll_into_view_if_needed = lambda **kwargs: None
    node.scroll_into_view_if_needed = lambda **kwargs: None
    section = VisualNode("section", "section text")
    section.scroll_into_view_if_needed = lambda **kwargs: None
    if scenario == "host":
        node.ancestors["1"] = host
    obj._first_visible_phrase = lambda labels: node if scenario in ("host", "node") else None
    obj._visible_text = lambda title: node if scenario in ("host", "node") else None
    obj._section = lambda label: section if scenario == "section" else None
    root.locator = lambda selector: root
    expected = {"host": host, "node": node, "section": section, "missing": None}[scenario]
    assert obj._visual_for_phrase(["Chart"]) is expected
    if scenario == "missing":
        with pytest.raises(AssertionError, match="was not visible"):
            obj._visual_blob("Chart")
    else:
        assert obj._visual_blob("Chart") == expected.text


@pytest.mark.parametrize("scenario", ["ancestor", "group", "title"])
def test_chart_visual_container(scenario):
    """Objective: Preserve shared chart container lookup.

    Preconditions / Active Filters: A fake chart frame.

    Test Steps:
    1. Find the chart container without a scope.

    Expected Result: The ancestor, named group, and title node are tried in that order.
    """
    from core.components.chart import Chart

    root = VisualNode("root")
    title = VisualNode("title")
    host = VisualNode("host")
    group = VisualNode("group")
    root.texts["regex"] = title
    if scenario == "ancestor":
        title.ancestors["1"] = host
    if scenario in ("ancestor", "group"):
        root.roles["group"] = group
    chart = Chart.__new__(Chart)
    chart._frame = root
    chart.retry_owner = lambda: SimpleNamespace(retry_with_backoff=lambda fn, **kwargs: fn(1000))
    assert chart._container("Chart", None) is {"ancestor": host, "group": group, "title": title}[scenario]


@pytest.mark.parametrize("scenario", ["visual", "parent", "missing"])
def test_credit_button_visual_membership(scenario):
    """Objective: Preserve checking whether a credit card button belongs to a visual.

    Preconditions / Active Filters: A fake button and its ancestors.

    Test Steps:
    1. Check the button against a visual title.

    Expected Result: Matching visual or fallback text ancestors establish membership.
    """
    obj, root = _visual_page("pages.credit_consumption.page", "CreditConsumptionPage")
    button = VisualNode("button")
    if scenario == "visual":
        button.ancestors["1"] = VisualNode("host", "Caption 0")
    elif scenario == "parent":
        button.ancestors["match:.//text()"] = VisualNode("parent")
    assert bool(obj._button_in_visual(button, "Caption")) == (scenario != "missing")


@pytest.mark.parametrize("present", [False, True])
def test_fleet_chart_section_candidates(present):
    """Objective: Preserve fleet chart section candidate collection.

    Preconditions / Active Filters: Fake fleet visuals and title ancestors.

    Test Steps:
    1. Select a chart section.

    Expected Result: The visual containing interactive bars is selected when available.
    """
    obj, root = _visual_page("pages.fleet.page", "MainDashboardPage")
    title = VisualNode("title")
    host = VisualNode("host")
    group = VisualNode("group")
    obj.dashboard = root
    obj._chart_title_locator = lambda key: title
    obj._other_chart_titles = lambda key: ()
    obj._count_interactive_bars = lambda node: 2
    title.ancestors["match:@role"] = group
    if present:
        root.containers = [host]
    result = obj.chart_section("chart")
    assert result is (host if present else group)


class KpiNode:
    def __init__(self, text="", label="", exists=True, parent=None):
        self.text = text
        self.label = label
        self.exists = exists
        self.parent = parent
        self.children = {}
        self.buttons = []
        self.items = None
        self.error = None
        self.snapshot = ""
        self.signals = []
        self.cleared = False
        self.visible = True

    @property
    def first(self):
        return self.items[0] if self.items else self

    @property
    def last(self):
        return self.items[-1] if self.items else self

    def nth(self, index):
        return self.items[index]

    def count(self):
        if self.error:
            raise self.error
        if self.items is not None:
            return len(self.items)
        return int(self.exists)

    def filter(self, **kwargs):
        return self

    def is_visible(self, **kwargs):
        return self.visible

    def get_by_text(self, *args, **kwargs):
        return self.children.get("text", self)

    def get_by_role(self, role, **kwargs):
        if role == "button" and self.buttons:
            return kpi_collection(self.buttons)
        return self.children.get(role, KpiNode(exists=False))

    def locator(self, selector):
        if selector == "xpath=..":
            return self.parent if self.parent is not None else KpiNode(exists=False)
        return self.children.get(selector, KpiNode(exists=False))

    def inner_text(self, **kwargs):
        if self.error:
            raise self.error
        return self.text

    def text_content(self, **kwargs):
        if self.error:
            raise self.error
        return self.text

    def get_attribute(self, name, **kwargs):
        return self.label if name == "aria-label" else None

    def evaluate(self, script, *args):
        if "removeAttribute" in script:
            self.cleared = True
            return None
        if self.error:
            raise self.error
        if ".visual-card" in script:
            return self.text
        return self.signals

    def aria_snapshot(self):
        return self.snapshot


def kpi_collection(nodes):
    collection = KpiNode()
    collection.items = list(nodes)
    return collection


@pytest.mark.parametrize("text,expected", [("0", 0), ("1,234", 1234), ("", None), ("1.5", None)])
def test_base_and_fleet_kpi_reading(text, expected):
    """Objective: Preserve strict integer reading for fleet KPI cards.

    Preconditions / Active Filters: A fake KPI card whose last paragraph contains the value.

    Test Steps:
    1. Read the card through the base page and the fleet dashboard.

    Expected Result: Integers including zero are returned and invalid values raise ValueError.
    """
    from pages.fleet.page import MainDashboardPage

    card = KpiNode()
    card.children["p"] = KpiNode(text)
    fleet = _instance(MainDashboardPage, SimpleNamespace())
    metric = next(iter(fleet._KPI_TITLES))
    fleet._kpi_card = lambda title: card
    if expected is None:
        with pytest.raises(ValueError):
            BasePage._read_kpi_value(card)
        with pytest.raises(ValueError):
            fleet.get_kpi_value(metric, record=False)
    else:
        assert BasePage._read_kpi_value(card) == expected
        assert fleet.get_kpi_value(metric, record=False) == expected


@pytest.mark.parametrize("text,expected", [("0", 0), ("1,250", 1250), ("", None)])
def test_standard_kpi_reading(monkeypatch, text, expected):
    """Objective: Preserve standard KPI card reading.

    Preconditions / Active Filters: A fake standard button card.

    Test Steps:
    1. Read the card text and numeric value.

    Expected Result: Existing numeric values are preserved and an empty value raises.
    """
    import core.components.kpi as kpi_module

    card = KpiNode()
    card.children["p"] = KpiNode(text)
    root = KpiNode()
    root.buttons = [card]
    monkeypatch.setattr(kpi_module, "expect", lambda node: SimpleNamespace(to_be_visible=lambda **kw: None))
    kpi = kpi_module.KPI(SimpleNamespace(), root, timeout_ms=1000)
    assert kpi.read_text("Total") == text
    if expected is None:
        with pytest.raises(ValueError):
            kpi.number("Total")
    else:
        assert kpi.number("Total") == expected


@pytest.mark.parametrize(
    "scenario,kind,expected",
    [
        ("zero", "number", 0),
        ("percent", "percent", "12.5%"),
        ("button", "number", 1234),
        ("missing", "number", None),
        ("nested_missing", "number", None),
    ],
)
def test_credit_kpi_reading(scenario, kind, expected):
    """Objective: Preserve credit consumption KPI extraction and button fallback.

    Preconditions / Active Filters: Fake credit KPI visuals and buttons.

    Test Steps:
    1. Read numeric, percentage, fallback, and missing cards.

    Expected Result: The displayed value is returned with its original type, or None when absent.
    """
    obj, _ = _visual_page("pages.credit_consumption.page", "CreditConsumptionPage")
    root = KpiNode()
    obj._report_frame = lambda: root
    obj._KPI_SPECS = [("a", "Total", "Total", "number"), ("b", "Other", "Other", "number")]
    if scenario == "zero":
        root.children["text"] = KpiNode("Total ₪0")
    elif scenario == "percent":
        root.children["text"] = KpiNode("Total 12.5%")
    elif scenario == "nested_missing":
        root.children["text"] = KpiNode("Total 8")
    elif scenario == "button":
        parent = KpiNode("Total")
        root.children["text"] = KpiNode(exists=False)
        root.buttons = [KpiNode("1,234", label="Total", parent=parent)]
    else:
        root.children["text"] = KpiNode(exists=False)
    card = "Nested" if scenario == "nested_missing" else "Total"
    result = obj._read_kpi_card(card, kind, "Total")
    assert result == expected
    assert type(result) is type(expected)


@pytest.mark.parametrize(
    "visible,image,expected",
    [("0", "5", "0"), ("3", "3", "3"), (None, "7", "7"), (None, None, None)],
)
def test_inquiries_kpi_reading(visible, image, expected):
    """Objective: Preserve public inquiries visible-text priority.

    Preconditions / Active Filters: Fake visible card text and a measure image.

    Test Steps:
    1. Read the inquiry card.

    Expected Result: Visible text wins over the image, and absent values remain None.
    """
    obj, _ = _visual_page("pages.public_inquiries.page", "PublicInquiriesPage")
    calls = []
    obj._visible_card_count = lambda *args: calls.append("text") or visible
    obj._visible_measure_text = lambda *args: calls.append("image") or image
    assert obj._read_kpi_value(KpiNode(), "measure", ("Total",)) == expected
    assert calls == ["text", "image"]


@pytest.mark.parametrize(
    "scenario,expected",
    [
        ("svg", "0%"),
        ("text", "25%"),
        ("snapshot", "40%"),
        ("missing", None),
        ("failure", None),
    ],
)
def test_hosen_kpi_reading(scenario, expected):
    """Objective: Preserve Hosen card reading and marker cleanup.

    Preconditions / Active Filters: Fake Hosen cards with SVG, text, or snapshot values.

    Test Steps:
    1. Read the assessment card.

    Expected Result: The preferred value is returned and fallback markers are cleared.
    """
    obj, _ = _visual_page("pages.hosen_status.page", "HosenStatusPage")
    card = KpiNode(exists=scenario in ("svg", "text"))
    host = KpiNode()
    host.snapshot = '- img "40%"'
    if scenario == "svg":
        card.children[".value tspan"] = KpiNode("0%")
    if scenario == "failure":
        host.error = ReadError("read failed")
    obj._kpi = lambda: SimpleNamespace(card=lambda title: card, read_text=lambda title: "25%")
    obj._mark_card = lambda title: None if scenario == "missing" else host
    if scenario == "failure":
        with pytest.raises(ReadError):
            obj._read_card("Grade")
        assert host.cleared
        return
    result = obj._read_card("Grade")
    if expected is None:
        assert result is None
    else:
        assert result["title"] == "Grade"
        assert result["percentage"] == expected
    assert host.cleared == (scenario == "snapshot")


@pytest.mark.parametrize(
    "scenario,expected",
    [
        ("named", 0),
        ("text", 12),
        ("row", 4),
        ("image", 8),
        ("group", 6),
        ("empty", ""),
        ("omitted", "omit"),
    ],
)
def test_marsal_kpi_reading(scenario, expected):
    """Objective: Preserve Marsal KPI fallback order.

    Preconditions / Active Filters: Fake Marsal metric visuals.

    Test Steps:
    1. Read named and unnamed metric cards.

    Expected Result: The first available value is returned and absent metrics use the omission sentinel.
    """
    import pages.marsal.page as marsal

    obj, _ = _visual_page("pages.marsal.page", "MarsalPage")
    container = KpiNode("Metric 12" if scenario == "text" else "")
    if scenario == "image":
        container.children["img"] = kpi_collection([KpiNode(label="Metric 8")])
    obj._matching_text = lambda title: None if scenario == "omitted" else "Metric"
    obj._named_kpi_variant = lambda title: "Metric" if scenario == "named" else None
    from core.components.kpi import KPI

    named_kpi = KPI(obj.page, None, timeout_ms=1000)
    named_kpi.number = lambda title, scope=None: 0
    obj._kpi = lambda: named_kpi
    obj._visual_container = lambda title: container
    obj._row_text = lambda title, node: "Metric 4" if scenario == "row" else ""
    obj._title_node = lambda title: KpiNode("Metric 6") if scenario == "group" else None
    result = obj._kpi_value("Metric")
    if scenario == "omitted":
        assert result is marsal.OMIT
    else:
        assert result == expected
        assert type(result) is type(expected)


@pytest.mark.parametrize(
    "kind,text,expected",
    [
        ("percent", "Heading 0%", "0%"),
        ("text", "Heading\nשלום", "שלום"),
        ("digit", "Heading 1,200", "1,200"),
        ("digit", "Heading", ""),
        ("missing", "", ""),
    ],
)
def test_authorities_kpi_reading(monkeypatch, kind, text, expected):
    """Objective: Preserve authorities metric extraction from visual text.

    Preconditions / Active Filters: A fake authorities visual.

    Test Steps:
    1. Read percentage, text, and numeric metrics.

    Expected Result: The requested metric string is returned, or an empty string when absent.
    """
    obj, _ = _visual_page("pages.authorities_status.page", "AuthoritiesStatusPage")
    section = KpiNode(text)
    obj._visual_for_phrase = lambda labels: None if kind == "missing" else section
    for name in ("pages.authorities_status.screen2", "core.components.kpi"):
        monkeypatch.setattr(
            importlib.import_module(name),
            "expect",
            lambda node: SimpleNamespace(to_be_visible=lambda **kw: None),
            raising=False,
        )
    assert obj._metric_from_visual(["Heading"], kind) == expected


@pytest.mark.parametrize(
    "label,expected",
    [
        ("Minimum value 0 Maximum value 100 25", 25),
        ("Minimum value 0 Maximum value 100 0", 0),
        ("", None),
        (None, None),
    ],
)
def test_status_picture_gauge_reading(label, expected):
    """Objective: Preserve status picture gauge reading.

    Preconditions / Active Filters: A fake gauge image.

    Test Steps:
    1. Read the gauge scale and current value.

    Expected Result: The current value, including zero, is distinguished from an absent gauge.
    """
    obj, _ = _visual_page("pages.alerts_analysis.status_picture_page", "StatusPicturePage")
    root = KpiNode()
    root.children["[aria-label^='distinct_alerted_areas']"] = (
        KpiNode(exists=False) if label is None else KpiNode(label=label)
    )
    obj._report_frame = lambda: root
    assert obj._gauge_current(obj.UNDER_FIRE_CARD) == expected
    assert obj._gauge_scale("Unknown gauge") is None


@pytest.mark.parametrize(
    "visuals,expected",
    [
        ([{"x": 0, "y": 0, "w": 100, "h": 100, "lines": ["Total", "0"], "svg": ["9"]}], 0),
        ([{"x": 0, "y": 0, "w": 100, "h": 100, "lines": ["Total"], "svg": ["9"]}], 9),
        ([], None),
    ],
)
def test_rescue_snapshot_kpi_reading(visuals, expected):
    """Objective: Preserve rescue capabilities snapshot card reading.

    Preconditions / Active Filters: A captured snapshot with or without a card.

    Test Steps:
    1. Extract the card value from the snapshot.

    Expected Result: The card's own line takes priority over SVG text, including zero.
    """
    from pages.rescue_capabilities.page import card_value

    snap = {
        "runs": [{"tag": "H3", "text": "Total", "x": 1, "y": 1, "w": 10, "h": 10}],
        "visuals": visuals,
    }
    assert card_value(snap, "Total") == expected


def test_required_kpi_read_failure():
    """Objective: Ensure a failed required KPI read is reported.

    Preconditions / Active Filters: A fake credit KPI whose text read fails.

    Test Steps:
    1. Read the failing KPI.

    Expected Result: ReadError is raised.
    """
    obj, _ = _visual_page("pages.credit_consumption.page", "CreditConsumptionPage")
    root = KpiNode()
    node = KpiNode()
    node.error = ReadError("read failed")
    root.children["text"] = node
    obj._report_frame = lambda: root
    with pytest.raises(ReadError):
        obj._read_kpi_card("Total", "number", "Total")


@pytest.mark.parametrize(
    "module,cls,gated",
    [
        ("pages.mass_events.page", "MassEventsPage", True),
        ("pages.life_saving_guidelines.page", "LifeSavingGuidelinesPage", True),
        ("pages.maya_system.page", "MayaSystemPage", True),
        ("pages.public_shelters.page", "PublicSheltersPage", True),
        ("pages.public_inquiries.page", "PublicInquiriesPage", False),
        ("pages.fleet.page", "MainDashboardPage", False),
    ],
    ids=[
        "pages.mass_events.page-MassEventsPage-True",
        "pages.life_saving_guidelines.page-LifeSavingGuidelinesPage-True",
        "pages.maya_system.page-MayaSystemPage-True",
        "pages.public_shelters.page-PublicSheltersPage-True",
        "pages.public_inquiries.page-PublicInquiriesPage-False",
        "pages.fleet_dashboard.main_dashboard_page-MainDashboardPage-False",
    ],
)
@pytest.mark.parametrize("failure", [False, True])
def test_secondary_authentication_dispatch(monkeypatch, module, cls, gated, failure):
    """Objective: Preserve secondary authentication dispatch for each dashboard.

    Preconditions / Active Filters: A fake dashboard and a stubbed existing authentication flow.

    Test Steps:
    1. Invoke the dashboard's secondary authentication hook.

    Expected Result: Only gated dashboards run the existing flow, and its failures propagate.
    """
    import pages.secondary_auth as auth

    browser = SimpleNamespace(context=SimpleNamespace())
    obj = _instance(getattr(importlib.import_module(module), cls), browser)
    calls = []

    def owner(page, retry_page=None):
        calls.append((page, retry_page))
        if failure:
            raise ReadError("authentication failed")
        return retry_page

    monkeypatch.setattr(auth, "retry_owner", owner)
    monkeypatch.setattr(auth, "arcgis_root", lambda page, retry_page=None: None)
    if failure and gated:
        with pytest.raises(ReadError, match="authentication failed"):
            obj._bypass_secondary_auth()
    else:
        assert obj._bypass_secondary_auth() is None
    assert calls == ([(browser, obj)] if gated else [])
