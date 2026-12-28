"""Offline checks for explicit page-reader failures."""

from types import SimpleNamespace

import pytest
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from core.base_page import BasePage
from core.components.virtual_grid import collect_virtualized_rows
from core.errors import LoadTimeoutError, ReadError


class FakePage:
    def __init__(self, closed=False):
        self.closed = closed

    def is_closed(self):
        return self.closed


@pytest.fixture
def base():
    return BasePage(FakePage())


@pytest.mark.parametrize("value", [None, False, 0, "", [], {}])
def test_retry_preserves_successful_values(base, value):
    """Objective: Successful retryable reads preserve false and empty values.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or retry operation with the configured fake.

Expected Result: The operation returns the successful value or raises the expected contextual failure.
"""
    calls = []

    def attempt(step_ms):
        calls.append(step_ms)
        return value

    result = base.retry_with_backoff(attempt, description="read value", retry_on=(PlaywrightError,))
    assert result is value or result == value
    assert len(calls) == 1


def test_retry_recovers_from_transient_timeout(base):
    """Objective: A transient browser timeout is retried until the read succeeds.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or retry operation with the configured fake.

Expected Result: The operation returns the successful value or raises the expected contextual failure.
"""
    calls = []

    def attempt(step_ms):
        calls.append(step_ms)
        if len(calls) == 1:
            raise PlaywrightTimeoutError("temporary timeout")
        return ["row"]

    assert base.retry_with_backoff(attempt, description="read rows", retry_on=(PlaywrightError,)) == ["row"]
    assert len(calls) == 2


def test_retry_exhaustion_fails_with_context(base):
    """Objective: Exhausted browser retries fail with context and the original cause.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or retry operation with the configured fake.

Expected Result: The operation returns the successful value or raises the expected contextual failure.
"""
    error = PlaywrightError("element detached")

    def attempt(step_ms):
        raise error

    with pytest.raises(LoadTimeoutError) as caught:
        base.retry_with_backoff(attempt, description="Page.read: read rows for table", retry_on=(PlaywrightError,))
    assert caught.value.__cause__ is error
    assert "Page.read" in str(caught.value)
    assert "element detached" in str(caught.value)


def test_retry_does_not_repeat_parsing_errors(base):
    """Objective: Parsing errors fail immediately with context.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or retry operation with the configured fake.

Expected Result: The operation returns the successful value or raises the expected contextual failure.
"""
    calls = []

    def attempt(step_ms):
        calls.append(step_ms)
        raise ValueError("invalid number")

    with pytest.raises(AssertionError, match="invalid number") as caught:
        base.retry_with_backoff(attempt, description="Page.read: parse score", retry_on=(PlaywrightError,))
    assert isinstance(caught.value.__cause__, ValueError)
    assert len(calls) == 1


def test_retry_propagates_programming_errors(base):
    """Objective: Unexpected programming errors propagate without retrying.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or retry operation with the configured fake.

Expected Result: The operation returns the successful value or raises the expected contextual failure.
"""
    calls = []

    def attempt(step_ms):
        calls.append(step_ms)
        raise AttributeError("bad attribute")

    with pytest.raises(AttributeError, match="bad attribute"):
        base.retry_with_backoff(attempt, description="read", retry_on=(PlaywrightError,))
    assert len(calls) == 1


def test_retry_stops_when_browser_is_closed():
    """Objective: A closed browser fails immediately.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or retry operation with the configured fake.

Expected Result: The operation returns the successful value or raises the expected contextual failure.
"""
    base = BasePage(FakePage(closed=True))
    calls = []

    def attempt(step_ms):
        calls.append(step_ms)
        raise PlaywrightError("Target page, context or browser has been closed")

    with pytest.raises(AssertionError, match="closed"):
        base.retry_with_backoff(attempt, description="Page.read: read title", retry_on=(PlaywrightError,))
    assert len(calls) == 1


def test_retry_records_recovery_failure(base):
    """Objective: Recovery errors are retained when retries are exhausted.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or retry operation with the configured fake.

Expected Result: The operation returns the successful value or raises the expected contextual failure.
"""
    def attempt(step_ms):
        raise PlaywrightTimeoutError("not ready")

    def recover():
        raise PlaywrightError("recovery failed")

    with pytest.raises(LoadTimeoutError) as caught:
        base.retry_with_backoff(
            attempt, description="read", recover=recover, retry_on=(PlaywrightError,)
        )
    assert "recovery failed" in "\n".join(getattr(caught.value, "__notes__", []))


def test_legacy_retry_behavior(base):
    """Objective: Existing retry callers retain their previous behavior.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or retry operation with the configured fake.

Expected Result: The operation returns the successful value or raises the expected contextual failure.
"""
    calls = []

    def attempt(step_ms):
        calls.append(step_ms)
        if len(calls) == 1:
            raise ValueError("legacy retry")
        return "ok"

    def recover():
        raise RuntimeError("ignored by legacy caller")

    assert base.retry_with_backoff(attempt, description="legacy", recover=recover) == "ok"
    assert len(calls) == 2


def test_virtual_grid_propagates_row_read_failure():
    """Objective: A virtual grid does not discard a viewport whose rows could not be read.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or retry operation with the configured fake.

Expected Result: The operation returns the successful value or raises the expected contextual failure.
"""
    grid = SimpleNamespace(evaluate=lambda *args, **kwargs: False)

    def read_visible(_grid):
        raise PlaywrightError("row unreadable")

    with pytest.raises(AssertionError, match="row unreadable"):
        collect_virtualized_rows(grid, read_visible, lambda row: row["id"], timeout_ms=100)


from unittest.mock import Mock
from pages.authorities_status.page import AuthoritiesStatusPage

def sequence(*values):
    return Mock(side_effect=list(values))

def authorities_with_filter(control):
    page = AuthoritiesStatusPage(FakePage())
    page._chips = lambda role: []
    page._slicer = lambda *args: SimpleNamespace(control=lambda key: control)
    control.count = Mock(return_value=1)
    control.nth = lambda index: control
    control.is_visible = Mock(return_value=True)
    return page

@pytest.mark.parametrize('scenario', ['success', 'empty', 'transient', 'exhausted', 'closed'])
def test_authorities_filter_labels(scenario):
    """Objective: Verify authorities filter labels.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    control = SimpleNamespace()
    page = authorities_with_filter(control)
    error = PlaywrightError('filter unreadable')
    if scenario == 'success':
        control.inner_text = Mock(return_value='מחוז צפון')
        assert page._current_filter_labels('district') == ['מחוז צפון']
    elif scenario == 'empty':
        control.inner_text = Mock(return_value='')
        assert page._current_filter_labels('district') == []
    elif scenario == 'transient':
        control.inner_text = sequence(error, 'מחוז צפון')
        assert page._current_filter_labels('district') == ['מחוז צפון']
        assert control.inner_text.call_count == 2
    else:
        control.inner_text = Mock(side_effect=error)
        page.page.closed = scenario == 'closed'
        with pytest.raises(AssertionError, match='filter unreadable') as caught:
            page._current_filter_labels('district')
        assert caught.value.__cause__ is error
        assert '_current_filter_labels' in str(caught.value)
        if scenario == 'closed':
            assert control.inner_text.call_count == 1

@pytest.mark.parametrize('scenario', ['success', 'absent', 'transient', 'exhausted'])
def test_authorities_section_visibility(scenario):
    """Objective: Verify authorities section visibility.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = AuthoritiesStatusPage(FakePage())
    node = SimpleNamespace()
    node.first = node
    node.count = Mock(return_value=0 if scenario == 'absent' else 1)
    error = PlaywrightError('section unreadable')
    node.is_visible = Mock(return_value=True)
    if scenario == 'transient':
        node.is_visible = sequence(error, True)
    elif scenario == 'exhausted':
        node.is_visible = Mock(side_effect=error)
    page._report_frame = lambda: SimpleNamespace(get_by_role=lambda *a, **k: node)
    if scenario == 'exhausted':
        with pytest.raises(AssertionError, match='section unreadable'):
            page.section_anchor_visible('facilities')
    else:
        assert page.section_anchor_visible('facilities') is (scenario != 'absent')

@pytest.mark.parametrize('fail', [False, True])
def test_authorities_screen1_caller_propagates_section_failure(monkeypatch, fail):
    """Objective: Verify authorities screen1 caller propagates section failure.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    from contextlib import nullcontext
    from tests.sanity.authorities_status_dashboard import test_screen1_sanity as screen
    page = AuthoritiesStatusPage(FakePage())
    node = SimpleNamespace()
    node.first = node
    node.count = Mock(side_effect=PlaywrightError('section unreadable')) if fail else Mock(return_value=0)
    node.is_visible = Mock(return_value=False)
    page._report_frame = lambda: SimpleNamespace(get_by_role=lambda *a, **k: node)
    page.wait_for_screen_1_idle = lambda: None
    page.wait_for_screen_1_filter_labels = lambda: None
    page.read_screen_1_metrics = lambda: {}
    monkeypatch.setattr(screen, 'load_sanity_data', lambda: {screen.BLOCK: {'facilities': {'count': '1'}}})
    monkeypatch.setattr(screen, 'validation_step', lambda *a, **k: nullcontext())
    if fail:
        with pytest.raises(AssertionError, match='section unreadable'):
            screen.test_authorities_screen1_matches_golden(page)
    else:
        with pytest.raises(pytest.skip.Exception):
            screen.test_authorities_screen1_matches_golden(page)

@pytest.mark.parametrize('scenario', ['success', 'transient', 'exhausted'])
def test_authorities_status_rows_do_not_return_partial_data(monkeypatch, scenario):
    """Objective: Verify authorities status rows do not return partial data.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    from pages.authorities_status import screen1 as module
    page = AuthoritiesStatusPage(FakePage())
    page._header_index = lambda grid, name: 0 if name == 'רשות' else 1
    page._row_trend = lambda row: ''
    error = PlaywrightError('row unreadable')

    def make_row(name, score):
        cells = [SimpleNamespace(inner_text=Mock(return_value=name)), SimpleNamespace(inner_text=Mock(return_value=score))]
        cell_list = SimpleNamespace(count=lambda: 2, nth=lambda i: cells[i])
        row = SimpleNamespace(get_by_role=lambda role: SimpleNamespace(count=lambda: 0) if role == 'columnheader' else cell_list)
        return (row, cells)
    first, _ = make_row('חיפה', '0')
    second, cells = make_row('עכו', '5')
    if scenario == 'transient':
        cells[1].inner_text = sequence(error, '5')
    elif scenario == 'exhausted':
        cells[1].inner_text = Mock(side_effect=error)
    rows = SimpleNamespace(count=lambda: 2, nth=lambda i: [first, second][i])
    grid = SimpleNamespace(get_by_role=lambda role: rows)
    monkeypatch.setattr(module, 'collect_virtualized_rows', lambda grid, read, *a, **k: read(grid))
    if scenario == 'exhausted':
        with pytest.raises(AssertionError, match='row unreadable'):
            page._status_rows(grid)
    else:
        assert page._status_rows(grid) == [{'name': 'חיפה', 'score': '0'}, {'name': 'עכו', 'score': '5'}]

@pytest.mark.parametrize('scenario', ['absent', 'stuck', 'closed'])
def test_authorities_optional_spinner(monkeypatch, scenario):
    """Objective: Verify authorities optional spinner.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    from pages.authorities_status import screen1 as module
    page = AuthoritiesStatusPage(FakePage(closed=scenario == 'closed'))
    spinner = SimpleNamespace()
    spinner.first = spinner
    spinner.filter = lambda **k: spinner
    spinner.count = Mock(return_value=0 if scenario == 'absent' else 1)
    if scenario == 'closed':
        spinner.count = Mock(side_effect=PlaywrightError('browser closed'))
    ready = object()
    page._report_frame = lambda: SimpleNamespace(locator=lambda *a: spinner)
    page._report_ready_locator = lambda: ready
    expectations = SimpleNamespace(to_be_hidden=Mock(side_effect=AssertionError('spinner stuck')), to_be_visible=Mock())
    monkeypatch.setattr(module, 'expect', lambda node: expectations)
    if scenario == 'absent':
        page.wait_for_screen_1_idle()
        expectations.to_be_hidden.assert_not_called()
        expectations.to_be_visible.assert_called_once()
    else:
        with pytest.raises(AssertionError):
            page.wait_for_screen_1_idle()

@pytest.mark.parametrize('primary', [False, True])
def test_authorities_marker_cleanup(primary):
    """Objective: Verify authorities marker cleanup.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = AuthoritiesStatusPage(FakePage())
    heading = SimpleNamespace()
    heading.first = heading
    heading.count = lambda: 1
    heading.evaluate = lambda *a: True
    svg = SimpleNamespace()
    svg.first = svg
    svg.evaluate = Mock(side_effect=PlaywrightError('marker cleanup failed'))
    page._report_frame = lambda: SimpleNamespace(get_by_role=lambda *a, **k: heading, locator=lambda *a: svg)
    original = AssertionError('primary read failed')
    page._digit_text = Mock(side_effect=original) if primary else Mock(return_value='0')
    with pytest.raises(AssertionError) as caught:
        page._count_for_heading('heading', exact=True)
    if primary:
        assert caught.value is original
        assert 'marker cleanup failed' in '\n'.join(getattr(caught.value, '__notes__', []))
    else:
        assert 'marker cleanup failed' in str(caught.value)

def test_authorities_dropdown_cleanup_failure():
    """Objective: Verify authorities dropdown cleanup failure.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = AuthoritiesStatusPage(FakePage())
    page.page.keyboard = SimpleNamespace(press=Mock(side_effect=PlaywrightError('cannot close dropdown')))
    page._open_dropdown_away_from_clear = lambda control: None
    page._pick_open_filter_choice = lambda value: False
    page._sandbox_input = Mock(return_value=(None, None))
    from unittest.mock import patch
    with patch('pages.authorities_status.screen1.expect'):
        with pytest.raises(AssertionError, match='cannot close dropdown'):
            page._select_dropdown_label(object(), 'role', 'value')
    page._sandbox_input.assert_not_called()


@pytest.mark.parametrize('scenario', ['success', 'empty', 'failure'])
def test_authorities_screen2_visual_table_failure(monkeypatch, scenario):
    """Objective: Verify authorities screen2 visual table failure.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    from pages.authorities_status import screen2 as module
    page = AuthoritiesStatusPage(FakePage())
    host = object()
    page._report_frame = lambda: object()
    page._mark_table_host = lambda node, attr: host
    page._clear_marked = Mock()
    error = LoadTimeoutError('table unreadable', steps_ms=[1], cause=PlaywrightError('table unreadable'))
    rows = [] if scenario == 'empty' else [{'name': 'חיפה', 'score': '0'}]
    table = SimpleNamespace(read_rows=Mock(side_effect=error) if scenario == 'failure' else Mock(return_value=rows))
    monkeypatch.setattr(module, 'VisualTable', lambda *a, **k: table)
    node = SimpleNamespace(scroll_into_view_if_needed=Mock())
    if scenario == 'failure':
        with pytest.raises(AssertionError, match='table unreadable'):
            page._read_marked_table(node, 'data-test', 'table')
    else:
        assert page._read_marked_table(node, 'data-test', 'table') == rows
    page._clear_marked.assert_called_once_with('data-test')

@pytest.mark.parametrize('scenario', ['success', 'transient', 'exhausted'])
def test_authorities_screen2_district_grid(monkeypatch, scenario):
    """Objective: Verify authorities screen2 district grid.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    from pages.authorities_status import screen2 as module
    page = AuthoritiesStatusPage(FakePage())
    snapshot = {'headers': ['מחוז', 'ציון'], 'body': [{'head': ['מחוז צפון'], 'cells': ['0']}]}
    error = PlaywrightError('district grid unreadable')
    effects = {'success': [snapshot], 'transient': [error, snapshot], 'exhausted': error}
    grid = SimpleNamespace(evaluate=Mock(side_effect=effects[scenario]), bounding_box=lambda: None)
    monkeypatch.setattr(module, 'collect_virtualized_rows', lambda grid, read, *a, **k: read(grid))
    if scenario == 'exhausted':
        with pytest.raises(AssertionError, match='district grid unreadable'):
            page._read_district_grid(grid)
    else:
        result = page._read_district_grid(grid)
        assert len(result) == 1
        assert result[0]['מחוז'] == 'מחוז צפון'
        assert '0' in result[0].values()

@pytest.mark.parametrize('failure', ['read', 'timeout'])
def test_authorities_final_grade_does_not_fallback_after_read_failure(failure):
    """Objective: Verify authorities final grade does not fallback after read failure.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    from core.errors import ReadError
    page = AuthoritiesStatusPage(FakePage())
    page.select_sub_tab = Mock()
    host = object()
    page._mark_screen2_visual = Mock(return_value=host)
    page._selected_point_date = Mock(return_value='01/01/2026')
    page._clear_marked = Mock()
    error = ReadError('trend unreadable') if failure == 'read' else LoadTimeoutError('trend unreadable', steps_ms=[1])
    page._final_grade_plot_rows = Mock(side_effect=error)
    page.extract_visual_as_table = Mock(return_value=[])
    page._final_grade_grid_rows = Mock(return_value=[])
    with pytest.raises(AssertionError, match='trend unreadable'):
        page._read_final_grade_trend()
    page.extract_visual_as_table.assert_not_called()
    page._final_grade_grid_rows.assert_not_called()

@pytest.mark.parametrize('primary', [False, True])
def test_authorities_extract_table_cleanup(primary):
    """Objective: Verify authorities extract table cleanup.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = AuthoritiesStatusPage(FakePage())
    page.page.keyboard = SimpleNamespace(press=Mock())
    visual = object()
    error = PlaywrightError('opening table failed')
    page._open_show_as_table = Mock(side_effect=error) if primary else Mock()
    cells = SimpleNamespace()
    cells.first = cells
    cells.filter = lambda **k: cells
    cells.wait_for = Mock()
    page._report_frame = lambda: SimpleNamespace(locator=lambda *a: cells)
    page._visible_export_grid = lambda: object()
    page._read_plain_grid = lambda grid: [{'score': '0'}]
    page._back_to_report = Mock(side_effect=PlaywrightError('restore failed'))
    page._leave_show_as_table = Mock()
    if primary:
        page.page.keyboard.press.side_effect = PlaywrightError('escape failed')
        with pytest.raises(AssertionError, match='opening table failed') as caught:
            page.extract_visual_as_table(visual, prefer_native=False)
        assert caught.value.__cause__ is error or caught.value is error
    else:
        with pytest.raises(AssertionError, match='restore failed'):
            page.extract_visual_as_table(visual, prefer_native=False)


def check_reader_scenarios(operation, invoke, success, expected, reader):
    error = PlaywrightTimeoutError('simulated unreadable value')
    operation.side_effect = [success]
    assert invoke() == expected
    operation.reset_mock()
    operation.side_effect = [error, success]
    assert invoke() == expected
    assert operation.call_count == 2
    operation.reset_mock()
    operation.side_effect = error
    with pytest.raises(AssertionError, match='simulated unreadable value') as caught:
        invoke()
    assert caught.value.__cause__ is error
    assert reader in str(caught.value)

def check_cleanup_scenarios(cleanup):
    error = PlaywrightError('simulated cleanup failure')
    with pytest.raises(AssertionError, match='simulated cleanup failure'):
        cleanup()
    primary = RuntimeError('primary failure')
    with pytest.raises(RuntimeError) as caught:
        try:
            raise primary
        finally:
            cleanup()
    assert caught.value is primary
    assert 'simulated cleanup failure' in '\n'.join(getattr(primary, '__notes__', []))

@pytest.mark.parametrize('reader', ['_cell_text', '_checked_slicer_labels'])
def test_authorities_screen3_cells_and_filters(reader):
    """Objective: Verify authorities screen3 cells and filters.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = AuthoritiesStatusPage(FakePage())
    if reader == '_cell_text':
        operation = Mock()
        cell = SimpleNamespace(inner_text=operation)
        check_reader_scenarios(operation, lambda: page._cell_text(cell), '0', '0', reader)
    else:
        operation = Mock()
        page._filter_host = lambda role: SimpleNamespace(locator=lambda selector: SimpleNamespace(evaluate_all=operation))
        check_reader_scenarios(operation, lambda: page._checked_slicer_labels('filter'), [], [], reader)
        check_reader_scenarios(operation, lambda: page._checked_slicer_labels('filter'), ['צפון'], ['צפון'], reader)

def test_authorities_screen3_cleanup():
    """Objective: Verify authorities screen3 cleanup.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = AuthoritiesStatusPage(FakePage())
    page._report_frame = lambda: SimpleNamespace(evaluate=Mock(side_effect=PlaywrightError('simulated cleanup failure')))
    check_cleanup_scenarios(page._clear_screen3_summary_hosts)


@pytest.mark.parametrize('reader', ['_column_header_labels', '_visible_data_grids'])
def test_authorities_remaining_grid_readers(reader):
    """Objective: Verify authorities remaining grid readers.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = AuthoritiesStatusPage(FakePage())
    operation = Mock()
    node = SimpleNamespace(is_visible=operation, inner_text=lambda **k: 'רשות')
    nodes = SimpleNamespace(count=lambda: 1, nth=lambda i: node)
    root = SimpleNamespace(get_by_role=lambda *a, **k: nodes, locator=lambda *a, **k: nodes)
    expected = ['רשות'] if reader == '_column_header_labels' else [node]
    check_reader_scenarios(operation, lambda: getattr(page, reader)(root), True, expected, reader)
    operation.side_effect = None
    operation.return_value = False
    assert getattr(page, reader)(root) == []

def test_authorities_remaining_cleanup():
    """Objective: Verify authorities remaining cleanup.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = AuthoritiesStatusPage(FakePage())
    page._report_frame = lambda: SimpleNamespace(evaluate=Mock(side_effect=PlaywrightError('simulated cleanup failure')))
    check_cleanup_scenarios(page._clear_role_card)


def test_hosen_initial_visibility():
    """Objective: Verify hosen initial visibility.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    from pages.hosen_status.page import HosenStatusPage
    page = HosenStatusPage(FakePage())
    operation = Mock()
    locator = SimpleNamespace(count=lambda: 1, nth=lambda i: SimpleNamespace(is_visible=operation))
    check_reader_scenarios(operation, lambda: page._node_visible(locator), True, True, '_node_visible')
    operation.side_effect = None
    operation.return_value = False
    assert page._node_visible(locator) is False

@pytest.mark.parametrize('present', [False, True])
def test_hosen_optional_spinner(monkeypatch, present):
    """Objective: Verify hosen optional spinner.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    from pages.hosen_status import page as module
    page = module.HosenStatusPage(FakePage())
    spinner = SimpleNamespace(count=lambda: int(present))
    spinner.first = spinner
    spinner.filter = lambda **k: spinner
    page._report_frame = lambda: SimpleNamespace(locator=lambda *a: spinner)
    monkeypatch.setattr(module, 'expect', lambda node: SimpleNamespace(to_be_hidden=Mock(side_effect=AssertionError('spinner stuck'))))
    if present:
        with pytest.raises(AssertionError, match='spinner stuck'):
            page._hide_visible_spinner()
    else:
        page._hide_visible_spinner()

def test_hosen_card_cleanup():
    """Objective: Verify hosen card cleanup.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    from pages.hosen_status.page import HosenStatusPage
    page = HosenStatusPage(FakePage())
    host = SimpleNamespace(evaluate=Mock(side_effect=PlaywrightError('simulated cleanup failure')))
    check_cleanup_scenarios(lambda: page._clear_card_mark(host))


def test_hosen_chart_date_reader():
    """Objective: Verify hosen chart date reader.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    from pages.hosen_status.page import HosenStatusPage
    page = HosenStatusPage(FakePage())
    operation = Mock()
    page._date_textbox = lambda label: SimpleNamespace(input_value=operation)
    check_reader_scenarios(operation, lambda: page._read_textbox_date('date'), '01/01/2026', '01/01/2026', '_read_textbox_date')

@pytest.mark.parametrize('scenario', ['success', 'transient', 'exhausted'])
def test_hosen_sandbox_text_skips_main_frame(scenario):
    """Objective: Verify hosen sandbox text skips main frame.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    from pages.hosen_status.page import HosenStatusPage
    page = HosenStatusPage(FakePage())
    main = SimpleNamespace(frame_element=Mock(side_effect=PlaywrightError('main frame has no element')))
    error = PlaywrightError('nested frame unreadable')
    effects = {'success': [object()], 'transient': [error, object()], 'exhausted': error}
    nested = SimpleNamespace(frame_element=Mock(side_effect=effects[scenario]), locator=lambda selector: SimpleNamespace(inner_text=lambda **k: 'legend'))
    page.page.main_frame = main
    page.page.frames = [main, nested]
    host = SimpleNamespace(evaluate=lambda *a: True)
    if scenario == 'exhausted':
        with pytest.raises(AssertionError, match='nested frame unreadable'):
            page._sandbox_text(host)
    else:
        assert page._sandbox_text(host) == 'legend'
    main.frame_element.assert_not_called()

@pytest.mark.parametrize(
    "scenario",
    ["different_document", "same_document", "unknown_owner", "unreadable", "closed", "unreadable_content"],
)
def test_hosen_sandbox_text_checks_frame_document(scenario):
    """Objective: Verify sandbox searches across frames in different documents.

    Preconditions / Active Filters: Offline fake frames and a chart host.
    Test Steps:
    1. Read sandbox text when the first frame cannot be compared with the chart host.
    Expected Result: Only a frame confirmed to belong to another document is skipped; other read errors fail.
    """
    from pages.hosen_status.page import HosenStatusPage

    page = HosenStatusPage(FakePage(closed=scenario == "closed"))
    page._timeout_steps = lambda total_ms=None: [1, 1]
    main, owner, other = object(), object(), object()
    first_element, second_element = object(), object()
    message = (
        "frame unreadable"
        if scenario == "unreadable"
        else "Unable to adopt element handle from a different document"
    )
    error = PlaywrightError(message)

    def evaluate(script, element):
        if element is first_element:
            raise error
        return True

    def unreadable(**kwargs):
        raise PlaywrightError("sandbox content unreadable")

    first = SimpleNamespace(
        parent_frame=owner if scenario == "same_document" else other,
        frame_element=lambda: first_element,
        locator=Mock(side_effect=AssertionError("outside frame must not be read")),
    )
    second = SimpleNamespace(
        parent_frame=owner,
        frame_element=lambda: second_element,
        locator=lambda selector: SimpleNamespace(
            inner_text=unreadable if scenario == "unreadable_content" else lambda **k: "legend"
        ),
    )
    page.page.main_frame = main
    page.page.frames = [main, first, second]
    host = SimpleNamespace(
        evaluate=evaluate,
        element_handle=lambda: SimpleNamespace(
            owner_frame=lambda: None if scenario == "unknown_owner" else owner
        ),
    )
    if scenario == "different_document":
        assert page._sandbox_text(host) == "legend"
        first.locator.assert_not_called()
    elif scenario == "unreadable_content":
        with pytest.raises(AssertionError, match="sandbox content unreadable"):
            page._sandbox_text(host)
    else:
        with pytest.raises(AssertionError, match=message):
            page._sandbox_text(host)


@pytest.mark.parametrize("operation", ["count", "visible"])
@pytest.mark.parametrize(
    "mode",
    ["success", "detached", "detaches_during_read", "unconfirmed_detachment", "unreadable", "closed"],
)
def test_hosen_named_option_detached_frame(operation, mode):
    """Objective: Verify date option searches across detached and active frames.

    Preconditions / Active Filters: Offline fake frames and browser objects.
    Test Steps:
    1. Search for a date option while counting options or checking their visibility.
    Expected Result: Only a confirmed detached frame on an open page is skipped; other read errors fail.
    """
    from pages.hosen_status.page import HosenStatusPage

    page = HosenStatusPage(FakePage(closed=mode == "closed"))
    page._timeout_steps = lambda total_ms=None: [1, 1]
    frame = Mock()
    frame.is_detached.return_value = mode == "detached"
    options = frame.get_by_role.return_value
    options.count.return_value = 1
    item = options.nth.return_value
    item.is_visible.return_value = True

    def fail_read():
        if mode in ("detaches_during_read", "closed"):
            frame.is_detached.return_value = True
            raise PlaywrightError("Frame was detached")
        if mode == "unconfirmed_detachment":
            raise PlaywrightError("Frame was detached")
        raise PlaywrightError("option unreadable")

    if mode != "success":
        target = options.count if operation == "count" else item.is_visible
        target.side_effect = fail_read

    if mode == "success":
        assert page._visible_named_option(frame, "08/06/2026") is item
    elif mode in ("detached", "detaches_during_read"):
        assert page._visible_named_option(frame, "08/06/2026") is None
    else:
        with pytest.raises(AssertionError):
            page._visible_named_option(frame, "08/06/2026")


def test_hosen_chart_cleanup():
    """Objective: Verify hosen chart cleanup.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    from pages.hosen_status.page import HosenStatusPage
    page = HosenStatusPage(FakePage())
    host = SimpleNamespace(evaluate=Mock(side_effect=PlaywrightError('simulated cleanup failure')))
    check_cleanup_scenarios(lambda: page._clear_mark(host, 'data-hosen-plot'))


def fleet_page():
    from pages.fleet_dashboard.main_dashboard_page import MainDashboardPage
    page = MainDashboardPage.__new__(MainDashboardPage)
    BasePage.__init__(page, FakePage())
    return page

def test_fleet_tooltip_visibility():
    """Objective: Verify fleet tooltip visibility.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = fleet_page()
    operation = Mock()
    tip = SimpleNamespace(is_visible=operation, get_attribute=lambda name: '', inner_text=lambda: 'chart tooltip')
    tips = SimpleNamespace(count=lambda: 1, nth=lambda i: tip)
    page.dashboard = SimpleNamespace(locator=lambda selector: tips)
    check_reader_scenarios(operation, page._tooltip_is_visible, True, True, '_is_chart_tooltip')
    operation.side_effect = None
    operation.return_value = False
    page.assert_tooltip_hidden()
    operation.side_effect = PlaywrightError('tooltip unreadable')
    with pytest.raises(AssertionError, match='tooltip unreadable'):
        page.assert_tooltip_hidden()

def test_fleet_reset_cleanup():
    """Objective: Verify fleet reset cleanup.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = fleet_page()
    page.clear_vehicle_search = Mock(side_effect=PlaywrightError('simulated cleanup failure'))
    page.clear_filters_btn = SimpleNamespace(is_visible=lambda **k: False)
    check_cleanup_scenarios(page.reset_dashboard_filters)

@pytest.mark.parametrize('failure', ['title', 'tooltip'])
def test_fleet_tooltip_validation_propagates_failures(monkeypatch, failure):
    """Objective: Verify fleet tooltip validation propagates failures.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    from tests.ui.fleet_dashboard import dashboard_validation as validation
    error = PlaywrightError('title unreadable') if failure == 'title' else LoadTimeoutError('tooltip unreadable', steps_ms=[1])
    titles = SimpleNamespace(count=Mock(side_effect=error) if failure == 'title' else Mock(return_value=0))
    section = SimpleNamespace(locator=lambda *a: titles, get_by_text=lambda *a, **k: SimpleNamespace(count=lambda: 1))
    dashboard = SimpleNamespace(chart_section=lambda key: section, dismiss_tooltip=Mock())
    monkeypatch.setattr(validation, 'get_chart_breakdown', lambda *a, **k: {'segment': 1})
    monkeypatch.setattr(validation, 'top_segments', lambda *a: [('segment', 1)])
    monkeypatch.setattr(validation, 'assert_chart_tooltip_segment_matches_db', Mock(side_effect=error))
    monkeypatch.setattr(validation.time, 'sleep', lambda seconds: None)
    with pytest.raises(AssertionError, match='unreadable'):
        validation.assert_chart_tooltips_match_db_sample(dashboard, object(), 'unit')


def test_fleet_hierarchy_control_label():
    """Objective: Verify fleet hierarchy control label.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = fleet_page()
    operation = Mock()
    node = SimpleNamespace(get_attribute=lambda name: '', inner_text=operation)
    check_reader_scenarios(operation, lambda: page._control_label(node), 'expand', 'expand', '_control_label')

@pytest.mark.parametrize('failure', ['read', 'timeout'])
def test_fleet_drilldown_failure_does_not_skip(failure):
    """Objective: Verify fleet drilldown failure does not skip.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    from core.errors import ReadError
    from tests.e2e import test_chart_drilldown as drilldown
    page = fleet_page()
    page.probe_expand_hierarchy = Mock(return_value='absent')
    page.get_chart_segment_labels = Mock(return_value=[])
    error = ReadError('drilldown unreadable') if failure == 'read' else LoadTimeoutError('drilldown unreadable', steps_ms=[1])
    page.expand_via_tooltip_drilldown = Mock(side_effect=error)
    page.hover_chart_segment = Mock()
    page.dismiss_tooltip = Mock()
    page._segment_label_target = Mock(return_value=SimpleNamespace(click=Mock()))
    with pytest.raises(AssertionError, match='drilldown unreadable'):
        drilldown.expand_or_skip(page, segment_label='segment', expected_value=1, expected_children={})

def test_fleet_dismiss_tooltip_cleanup():
    """Objective: Verify fleet dismiss tooltip cleanup.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = fleet_page()
    error = PlaywrightError('simulated cleanup failure')
    page.page.keyboard = SimpleNamespace(press=Mock(side_effect=error))
    page.page.mouse = SimpleNamespace(move=Mock())
    page.page.wait_for_timeout = Mock()
    page.clear_filters_btn = SimpleNamespace(hover=Mock())
    page.total_vehicles_kpi = SimpleNamespace(hover=Mock())
    page._tooltip_is_visible = Mock(return_value=True)
    page.timeout = 1
    check_cleanup_scenarios(page.dismiss_tooltip)


def credit_page():
    from pages.credit_consumption.credit_consumption_page import CreditConsumptionPage
    page = CreditConsumptionPage.__new__(CreditConsumptionPage)
    BasePage.__init__(page, FakePage())
    return page

def test_credit_period_reader():
    """Objective: Verify credit period reader.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = credit_page()
    operation = Mock()
    control = SimpleNamespace(get_attribute=operation)
    check_reader_scenarios(operation, lambda: page._period_expanded(control), 'true', True, '_period_expanded')
    operation.side_effect = None
    operation.return_value = 'false'
    assert page._period_expanded(control) is False

@pytest.mark.parametrize('scenario', ['absent', 'closed', 'stuck', 'unreadable'])
def test_credit_optional_info_overlay(scenario):
    """Objective: Verify credit optional info overlay.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = credit_page()
    error = PlaywrightError('overlay unreadable')
    loc = SimpleNamespace(is_visible=Mock(return_value=scenario != 'absent'))
    if scenario == 'unreadable':
        loc.is_visible.side_effect = error
    close = SimpleNamespace(count=lambda: 1, click=Mock())
    close.first = close
    close.is_visible = lambda **k: True
    if scenario == 'closed':
        close.click.side_effect = None
        states = iter([True, False])
        loc.is_visible.side_effect = lambda **k: next(states, False)
    page._iframe_phrase_locator = lambda phrase: loc
    page.page.get_by_text = lambda *a, **k: SimpleNamespace(first=loc)
    page._info_popup_close_locator = Mock(return_value=close)
    page._sandbox_close_locator = Mock(return_value=close)
    page._click_overlay_close_visual = Mock(return_value=False)
    page._click_info_overlay_close_shape = Mock()
    if scenario in ('stuck', 'unreadable'):
        with pytest.raises(AssertionError):
            page._close_info_popup()
    else:
        page._close_info_popup()
        if scenario == 'absent':
            page._info_popup_close_locator.assert_not_called()

def test_credit_table_cleanup():
    """Objective: Verify credit table cleanup.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = credit_page()
    page._dismiss_overlay = Mock()
    page._open_visual_table = Mock()
    page._visible_table_rows = Mock(return_value=[{'value': '0'}])
    page._leave_visual_table = Mock(side_effect=PlaywrightError('simulated cleanup failure'))
    with pytest.raises(AssertionError, match='simulated cleanup failure'):
        page._show_as_table_rows('chart')


def marsal_page():
    from pages.marsal.page import MarsalPage
    page = MarsalPage.__new__(MarsalPage)
    BasePage.__init__(page, FakePage())
    return page

def test_marsal_logo_reader():
    """Objective: Verify marsal logo reader.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = marsal_page()
    operation = Mock()
    logo = SimpleNamespace(evaluate=operation)
    check_reader_scenarios(operation, lambda: page._logo_width(logo), 120, 120, '_logo_width')
    operation.side_effect = [0]
    assert page._logo_width(logo) == 0

def test_marsal_date_and_filter_failures():
    """Objective: Verify marsal date and filter failures.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = marsal_page()
    page._date_fields = Mock(side_effect=AssertionError('date fields missing'))
    with pytest.raises(AssertionError, match='date fields missing'):
        page._read_date_values({'label': 'date', 'start_date': '01/01/2026'})
    error = PlaywrightError('filter unreadable')
    control = SimpleNamespace(inner_text=Mock(side_effect=error))
    control.first = control
    page._slicer_for = lambda *a: SimpleNamespace(control=lambda key: control)
    page._echo = lambda item: dict(item)
    with pytest.raises(AssertionError, match='filter unreadable'):
        page._read_filter_values([{'id': 'f', 'label': 'filter', 'selected_value': 'x'}])

@pytest.mark.parametrize("present", [False, True])
def test_marsal_optional_spinner(monkeypatch, present):
    """Objective: Verify Marsal tolerates only an absent spinner.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Wait for Marsal with an absent spinner or a spinner that remains visible.

Expected Result: An absent spinner is allowed and a stuck spinner fails.
"""
    from pages.marsal import page as module

    page = marsal_page()
    spinner = SimpleNamespace(count=lambda: int(present))
    spinner.first = spinner
    spinner.filter = lambda **k: spinner
    page._report_frame = lambda: SimpleNamespace(locator=lambda *a: spinner)
    page._report_ready_locator = lambda: object()
    monkeypatch.setattr(module, "expect", lambda node: SimpleNamespace(
        to_be_hidden=Mock(side_effect=AssertionError("spinner stuck")),
        to_be_visible=Mock(),
    ))
    if present:
        with pytest.raises(AssertionError, match="spinner stuck"):
            page.wait_for_dashboard_idle()
    else:
        page.wait_for_dashboard_idle()


def portal_page():
    from pages.portal.portal_page import PortalPage
    page = PortalPage.__new__(PortalPage)
    BasePage.__init__(page, FakePage())
    return page

def test_portal_landing_control_reader():
    """Objective: Verify portal landing control reader.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = portal_page()
    operation = Mock()
    page._all_products_control = lambda: SimpleNamespace(is_visible=operation)
    check_reader_scenarios(operation, page._landing_control_visible, True, True, '_landing_control_visible')

def test_portal_popup_cleanup():
    """Objective: Verify portal popup cleanup.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = portal_page()
    popup = SimpleNamespace(is_closed=lambda: False, url='https://example.invalid/oauth')
    page._is_arcgis_oauth_url = lambda url: True
    page._oauth_dismissed_at = None
    cancel = SimpleNamespace(is_visible=lambda **k: True, click=Mock())
    popup.get_by_role = lambda *a, **k: SimpleNamespace(first=cancel)
    page.page.bring_to_front = Mock(side_effect=PlaywrightError('simulated cleanup failure'))
    check_cleanup_scenarios(lambda: page._dismiss_oauth_popup(popup))


def test_portal_environment_options(monkeypatch):
    """Objective: Verify portal environment options.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    import pages.portal.portal_page as module
    page = portal_page()
    control = SimpleNamespace(get_attribute=Mock(return_value='listbox'))
    page._filter_locator = lambda: control
    page._exposes_option_list = lambda c: True
    page.page.keyboard = SimpleNamespace(press=Mock())
    operation = Mock()
    node = SimpleNamespace(is_visible=lambda: True, inner_text=operation)
    page.page.get_by_role = lambda role: SimpleNamespace(count=lambda: 1, nth=lambda i: node)
    monkeypatch.setattr(module, 'expect', lambda c: SimpleNamespace(to_be_visible=lambda **k: None))
    check_reader_scenarios(operation, page.operational_environment_options, 'Production', ['Production'], '_visible_option_labels')
    operation.side_effect = None
    operation.return_value = ''
    assert page.operational_environment_options() == []

def test_portal_dashboard_loading(monkeypatch):
    """Objective: Verify portal dashboard loading.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    import pages.portal.portal_page as module
    page = PortalPage = module.PortalPage(FakePage())
    page.page.url = 'https://example.invalid/'
    page._wait_for_dashboard_iframe = lambda: True
    page.assert_no_error_banner = lambda title: None
    target = Mock()
    target.filter.return_value = target
    page._report_frame = lambda: SimpleNamespace(locator=lambda s: target)
    page.record_dashboard_status = Mock()
    visual = Mock()
    monkeypatch.setattr(module, 'expect', lambda c: SimpleNamespace(to_have_count=lambda *a, **k: None, to_be_visible=visual))
    assert page.assert_dashboard_loaded('Product') == 'report rendered'
    visual.side_effect = AssertionError('visual missing')
    with pytest.raises(AssertionError, match='report visuals did not render'):
        page.assert_dashboard_loaded('Product')
    error = LoadTimeoutError('catalog', steps_ms=[1])
    page._open_catalog_card = Mock(side_effect=error)
    with pytest.raises(LoadTimeoutError) as caught:
        page.open_dashboard('Product', secondary_auth=False)
    assert caught.value is error
    assert page._open_catalog_card.call_count == 1

def test_portal_archive_navigation():
    """Objective: Verify portal archive navigation.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = portal_page()
    error = LoadTimeoutError('catalog', steps_ms=[1])
    page._open_dashboard_via_portal_search = Mock(side_effect=[error, None])
    page._select_archive_segment = Mock(return_value=True)
    page._open_catalog_card()
    assert page._open_dashboard_via_portal_search.call_count == 2
    from core.errors import ReadError
    page._select_archive_segment.reset_mock()
    page._open_dashboard_via_portal_search = Mock(side_effect=ReadError('unreadable catalog'))
    with pytest.raises(ReadError, match='unreadable catalog'):
        page._open_catalog_card()
    page._select_archive_segment.assert_not_called()


def inquiries_page():
    from pages.public_inquiries.page import PublicInquiriesPage
    page = PublicInquiriesPage.__new__(PublicInquiriesPage)
    BasePage.__init__(page, FakePage())
    page._current_screen_id = 'screen'
    return page

def test_public_inquiries_chart_titles(monkeypatch):
    """Objective: Verify public inquiries chart titles.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    import pages.public_inquiries.page as module
    page = inquiries_page()
    operation = Mock()
    monkeypatch.setattr(module, 'displayed_title_text', operation)
    host = SimpleNamespace(inner_text=lambda **k: 'Chart title')
    check_reader_scenarios(operation, lambda: page._displayed_title_is(host, 'Chart title'), 'Chart title', True, '_displayed_title_is')
    check_reader_scenarios(operation, lambda: page._displayed_title_is(host, 'Chart title'), '', False, '_displayed_title_is')
    monkeypatch.setattr(module, 'chart_host_matches', lambda own, *a, **k: bool(own))
    check_reader_scenarios(operation, lambda: page._chart_host_ok(host, 'Chart title', geometric=False), 'Chart title', True, '_chart_host_ok')

def test_public_inquiries_grid_propagates_table_failure():
    """Objective: Verify public inquiries grid propagates table failure.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = inquiries_page()
    host = object()
    page._grid_read_host = lambda *a: host
    page._settle_grid_host = lambda *a: None
    page._poll_grid_data = lambda *a: None
    page._on_canvas_grid = lambda *a: host
    page._grid_state = lambda *a: {'headers': 1, 'data': False}
    page._map_table_rows = lambda rows, mapping: rows
    page._read_pivot_body = Mock(return_value=[])
    page._wait_until_ready = lambda *a: None
    page._read_via_show_as_table = Mock(return_value=[{'value': '0'}])
    assert page._read_grid({}) == [{'value': '0'}]
    error = AssertionError('table unreadable')
    page._read_via_show_as_table.side_effect = error
    with pytest.raises(AssertionError, match='table unreadable') as caught:
        page._read_grid({})
    assert caught.value is error

@pytest.mark.parametrize('primary_failure', [False, True])
def test_public_inquiries_table_cleanup(primary_failure):
    """Objective: Verify public inquiries table cleanup.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = inquiries_page()
    host = object()
    page._open_show_as_table = Mock()
    page._wait_for_back_button = Mock()
    page._export_grid = lambda: host
    page._poll_grid_data = Mock()
    page._grid_state = lambda *a: {'headers': 1, 'data': True}
    page._collect_grid_rows = Mock(return_value=[{'value': '0'}])
    page._back_to_report = Mock()
    assert page._read_via_show_as_table(host, 'Table') == [{'value': '0'}]
    page._back_to_report.side_effect = PlaywrightError('simulated cleanup failure')
    primary = AssertionError('primary table failure')
    if primary_failure:
        page._collect_grid_rows.side_effect = primary
    with pytest.raises(AssertionError) as caught:
        page._read_via_show_as_table(host, 'Table')
    if primary_failure:
        assert caught.value is primary
        assert 'simulated cleanup failure' in '\n'.join(getattr(primary, '__notes__', []))
    else:
        assert 'simulated cleanup failure' in str(caught.value) or 'simulated cleanup failure' in str(caught.value.__cause__)


def rescue_page():
    from pages.rescue_capabilities.page import RescueCapabilitiesPage
    return RescueCapabilitiesPage(FakePage())

def test_rescue_filter_and_graph_readers():
    """Objective: Verify rescue filter and graph readers.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = rescue_page()
    operation = Mock()
    shell = SimpleNamespace(bounding_box=operation)
    box = {'x': 0, 'y': 0, 'width': 100, 'height': 30}
    check_reader_scenarios(operation, lambda: page._field_box(shell), box, box, '_field_box')
    page._scroll_exact = Mock()
    page._snap = Mock(return_value={})
    page._graph_band = Mock(return_value=None)
    phrase = Mock(return_value='Event')
    page._phrase = phrase
    graph = {'year': 2026, 'representation_table': [{'event': 'Event', 'value': 1}]}
    assert page._read_graph(graph)['representation_table'][0]['event'] == 'Event'
    phrase.return_value = ''
    with pytest.raises(AssertionError, match='Event'):
        page._read_graph(graph)
    error = LoadTimeoutError('label unreadable', steps_ms=[1])
    phrase.side_effect = error
    with pytest.raises(LoadTimeoutError) as caught:
        page._read_graph(graph)
    assert caught.value is error

def test_rescue_filter_preserves_cause():
    """Objective: Verify rescue filter preserves cause.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = rescue_page()
    error = PlaywrightError('filter click failed')
    shell = SimpleNamespace(click=Mock(side_effect=error), bounding_box=lambda: None)
    frame = SimpleNamespace(locator=lambda s: SimpleNamespace(nth=lambda i: shell))
    page._pin_token_shell = lambda *a: (frame, 0)
    page.page.keyboard = SimpleNamespace(press=Mock())
    with pytest.raises(AssertionError) as caught:
        page._select_filter('district', 'District', 'North')
    assert caught.value.__cause__ is error
    assert shell.click.call_count == 1

@pytest.mark.parametrize('state', ['absent', 'hidden', 'stuck', 'closed'])
def test_rescue_optional_spinners(monkeypatch, state):
    """Objective: Verify rescue optional spinners.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    import pages.rescue_capabilities.page as module
    page = rescue_page()
    spinner = Mock()
    spinner.filter.return_value = spinner
    spinner.count.return_value = 0 if state == 'absent' else 1
    if state == 'closed':
        page.page.closed = True
        spinner.count.side_effect = PlaywrightError('browser closed')
    page._report_frame = lambda: SimpleNamespace(locator=lambda s: spinner)
    page._sandbox_frames = lambda: []
    page._report_ready_locator = lambda: 'ready'
    hidden = Mock()
    if state == 'stuck':
        hidden.side_effect = AssertionError('spinner stuck')
    monkeypatch.setattr(module, 'expect', lambda c: SimpleNamespace(to_be_hidden=hidden, to_be_visible=Mock()))
    if state in ('stuck', 'closed'):
        with pytest.raises(AssertionError):
            page.wait_for_dashboard_idle()
    else:
        page.wait_for_dashboard_idle()
        assert page._visual_still_loading() is (state == 'hidden')
    if state == 'closed':
        with pytest.raises(AssertionError):
            page._visual_still_loading()


def test_secondary_auth_gate_reader():
    """Objective: Verify secondary auth gate reader.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    from pages import secondary_auth as module
    page = FakePage()
    operation = Mock()
    frame = SimpleNamespace(page=page, is_detached=lambda: False, get_by_text=lambda *a: SimpleNamespace(first=SimpleNamespace(is_visible=operation)))
    page.frames = [frame]
    owner = BasePage(page)
    check_reader_scenarios(operation, lambda: module.arcgis_gate_visible(page, retry_page=owner), True, True, 'arcgis_gate_visible')
    check_reader_scenarios(operation, lambda: module.arcgis_gate_visible(page), False, False, 'arcgis_gate_visible')

def test_secondary_auth_optional_screens():
    """Objective: Verify secondary auth optional screens.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    from pages import secondary_auth as module
    page = FakePage()
    locator = SimpleNamespace(page=page)
    locator.first = locator
    locator.wait_for = Mock(side_effect=PlaywrightTimeoutError('absent'))
    assert module.visible(locator, 10) is False
    locator.wait_for = Mock()
    assert module.visible(locator, 10) is True
    locator.wait_for = Mock(side_effect=PlaywrightError('dialog unreadable'))
    with pytest.raises(AssertionError, match='dialog unreadable'):
        module.visible(locator, 10)
    locator.wait_for = Mock(side_effect=PlaywrightTimeoutError('closed'))
    page.closed = True
    with pytest.raises(AssertionError):
        module.visible(locator, 10)
    page.closed = False
    detached = SimpleNamespace(is_detached=lambda: True)
    page.frames = [detached]
    assert module.arcgis_prompt_visible(page) is False
    assert module.arcgis_gate_visible(page) is False

def test_secondary_auth_confirmation_failure(monkeypatch):
    """Objective: Verify secondary auth confirmation failure.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    from contextlib import contextmanager
    from pages import secondary_auth as module
    page = FakePage()

    @contextmanager
    def expect_page(**kwargs):
        yield SimpleNamespace(value=None)
        raise PlaywrightTimeoutError('no popup')
    page.context = SimpleNamespace(expect_page=expect_page)
    confirm = Mock()
    confirm.or_.return_value = confirm
    confirm.first = confirm
    root = Mock()
    root.get_by_role.return_value = root
    root.get_by_role.side_effect = lambda role, **k: root if role == 'dialog' else confirm
    monkeypatch.setattr(module, 'visible', lambda *a, **k: True)
    assert module.confirm_arcgis_dialog(page, root) is None
    assert confirm.click.call_count == 1
    confirm.click.reset_mock()
    confirm.click.side_effect = PlaywrightError('confirmation unreadable')
    with pytest.raises(AssertionError, match='confirmation unreadable'):
        module.confirm_arcgis_dialog(page, root)
    assert confirm.click.call_count == 1

def test_secondary_auth_cleanup(monkeypatch):
    """Objective: Verify secondary auth cleanup.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    from pages import secondary_auth as module
    page = FakePage()
    page.context = SimpleNamespace(pages=[])
    monkeypatch.setattr(module, 'arcgis_root', lambda *a, **k: page)
    monkeypatch.setattr(module, 'confirm_arcgis_dialog', lambda *a, **k: None)
    monkeypatch.setattr(module, 'agamim_auth_tab', lambda *a, **k: page)
    for name in ('choose_account_type', 'choose_account', 'enter_password', 'choose_sms_verification', 'complete_otp', 'ensure_single_tab'):
        monkeypatch.setattr(module, name, Mock())
    page.bring_to_front = Mock(side_effect=[None, PlaywrightError('simulated cleanup failure')] * 2)
    check_cleanup_scenarios(lambda: module.bypass_secondary_auth(page))


def status_picture_page():
    from pages.status_picture.status_picture_page import StatusPicturePage
    page = StatusPicturePage.__new__(StatusPicturePage)
    BasePage.__init__(page, FakePage())
    return page

def test_status_picture_category_reader():
    """Objective: Verify status picture category reader.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = status_picture_page()
    operation = Mock()
    buttons = SimpleNamespace(count=operation, nth=lambda i: i)
    page._report_frame = lambda: SimpleNamespace(get_by_role=lambda *a, **k: buttons)
    page._value_on_node = lambda node: 0
    expected = {'category_10_terrorists': 0, 'category_2_aircraft': 0, 'category_1_rockets': 0}
    check_reader_scenarios(operation, page.read_alerts_by_category, 3, expected, 'read_alerts_by_category')

def test_status_picture_ranking_reader():
    """Objective: Verify status picture ranking reader.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    page = status_picture_page()
    operation = Mock()
    container = SimpleNamespace(evaluate=operation, text_content=lambda **k: '')
    page._ranking_group = lambda: container
    check_reader_scenarios(operation, page._ranking_from_text, ['Settlement', '4'], {'Settlement': 4}, '_ranking_from_text')
    check_reader_scenarios(operation, page._ranking_from_text, [], {}, '_ranking_from_text')

def test_status_picture_gauge_reader(monkeypatch):
    """Objective: Verify status picture gauge reader.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    import pages.status_picture.status_picture_page as module
    page = status_picture_page()
    operation = Mock()
    image = SimpleNamespace(count=lambda: 1)
    image.first = SimpleNamespace(get_attribute=operation)
    page._report_frame = lambda: SimpleNamespace(locator=lambda s: image)
    import core.components.kpi as kpi_module

    monkeypatch.setattr(kpi_module, 'extract_gauge_scale', lambda raw: {'value': int(raw), 'maximum': 10})
    check_reader_scenarios(operation, lambda: page._gauge_scale(page.UNDER_FIRE_CARD), '0', {'value': 0, 'maximum': 10}, '_gauge_scale')

@pytest.mark.parametrize('kind', ['card', 'category', 'ranking'])
def test_status_picture_callers_fail_on_missing_data(monkeypatch, kind):
    """Objective: Verify status picture callers fail on missing data.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    from contextlib import nullcontext
    from tests.sanity.status_picture_dashboard import test_status_picture_validation as module
    monkeypatch.setattr(module, 'apply_golden_range', lambda page: {})
    monkeypatch.setattr(module, 'validation_step', lambda *a: nullcontext())
    dashboard = SimpleNamespace(read_alerts_by_category=lambda: {}, read_top_10_settlements=lambda: {})
    with pytest.raises(AssertionError):
        if kind == 'card':
            module.require_card({}, 'total_warning_zones')
        elif kind == 'category':
            module.test_screen_1_alerts_by_category(dashboard)
        else:
            module.test_screen_1_top_settlements(dashboard)


@pytest.mark.parametrize('explicit', [True, False])
@pytest.mark.parametrize('kind', ['chart', 'slicer', 'visual', 'table'])
def test_shared_component_readers(monkeypatch, explicit, kind):
    """Objective: Verify shared component readers.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    from core.components.chart import Chart
    from core.components.slicer import Slicer
    from core.components.visual import count_data_marks
    from core.components.visual_table import VisualTable
    page = FakePage()
    owner = BasePage(page)
    spy = Mock(wraps=owner.retry_with_backoff)
    monkeypatch.setattr(owner, 'retry_with_backoff', spy)
    kwargs = {'retry_page': owner} if explicit else {}
    frame = Mock()
    operation = Mock()
    if kind == 'chart':
        chart = Chart(page, frame, **kwargs)
        node = SimpleNamespace(text_content=operation)
        root = SimpleNamespace(locator=lambda s: SimpleNamespace(count=lambda: 1, nth=lambda i: node))
        check_reader_scenarios(operation, lambda: chart._texts(root, 'text'), 'Value', ['Value'], 'Chart._texts')
    elif kind == 'slicer':
        slicer = Slicer(page, frame, **kwargs)
        dropdown = SimpleNamespace(inner_text=operation)
        check_reader_scenarios(operation, lambda: slicer._dropdown_shows_selection(dropdown, 'A'), 'A', True, 'Slicer._dropdown_shows_selection')
    elif kind == 'visual':
        node = SimpleNamespace(bounding_box=operation)
        container = SimpleNamespace(page=page, locator=lambda s: SimpleNamespace(count=lambda: 1, nth=lambda i: node))
        check_reader_scenarios(operation, lambda: count_data_marks(container, **kwargs), {'width': 10, 'height': 10}, 1, 'count_data_marks')
    else:
        table = VisualTable(page, frame, **kwargs)
        row = SimpleNamespace(evaluate=operation)
        check_reader_scenarios(operation, lambda: table._row_cells(row), ['0'], ['0'], 'VisualTable._row_cells')
    if explicit:
        assert spy.called

def test_shared_visual_absent_title():
    """Objective: Verify shared visual absent title.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    from core.components.visual import displayed_title_text
    absent = SimpleNamespace(count=lambda: 0)
    container = SimpleNamespace(page=FakePage(), get_by_role=lambda *a: absent, locator=lambda *a: absent, get_attribute=lambda *a: '', evaluate=lambda *a: '')
    assert displayed_title_text(container) == ''

@pytest.mark.parametrize('primary_failure', [False, True])
def test_shared_visual_table_cleanup(primary_failure):
    """Objective: Verify shared visual table cleanup.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    from core.components.visual_table import VisualTable
    table = VisualTable(FakePage(), Mock())
    for name in ('_require_click_target', '_right_click', '_click_show_as_table', '_confirm_menu_click', '_wait_for_back_button'):
        setattr(table, name, Mock())
    table._collect_live_grid = Mock(return_value=[{'a': '0'}])
    table._leave_table = Mock()
    assert table.read_rows(object(), name='Table') == [{'a': '0'}]
    table._leave_table.side_effect = PlaywrightError('simulated cleanup failure')
    if primary_failure:
        table._collect_live_grid.side_effect = PlaywrightError('primary grid failure')
    with pytest.raises(AssertionError) as caught:
        table.read_rows(object(), name='Table')
    if primary_failure:
        assert 'primary grid failure' in str(caught.value)
        assert 'simulated cleanup failure' in '\n'.join(getattr(caught.value, '__notes__', []))
    else:
        assert 'simulated cleanup failure' in str(caught.value)


def test_shared_portal_login_reader():
    """Objective: Verify shared portal login reader.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    from core.portal.page import ReportShell
    page = FakePage()
    page.url = 'https://example.invalid/'
    shell = ReportShell(page)
    operation = Mock()
    shell._hitachbrut_button = lambda: SimpleNamespace(is_visible=operation)
    check_reader_scenarios(operation, shell._is_login_page, False, False, 'ReportShell._is_login_page')
    check_reader_scenarios(operation, shell._is_login_page, True, True, 'ReportShell._is_login_page')

def test_shared_portal_empty_catalog():
    """Objective: Verify shared portal empty catalog.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    from core.portal.page import ReportShell
    page = FakePage()
    operation = Mock(return_value=False)
    page.get_by_text = lambda *a: SimpleNamespace(first=SimpleNamespace(is_visible=operation))
    shell = ReportShell(page)
    assert shell._catalog_shows_no_products() is False
    check_reader_scenarios(operation, shell._catalog_shows_no_products, True, True, 'ReportShell._catalog_shows_no_products')

def test_shared_browser_preserves_microsoft_popup():
    """Objective: Verify shared browser preserves microsoft popup.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    import browser_session
    main = Mock()
    main.url = 'https://example.invalid/'
    popup = Mock()
    popup.url = 'https://login.microsoftonline.com/common/login'
    popup.is_closed.return_value = False
    context = Mock()
    context.pages = [main, popup]
    browser_session.install_single_tab_policy(context, main)
    callback = context.on.call_args.args[1]
    callback(popup)
    browser_session.ensure_single_tab(context, main)
    popup.close.assert_not_called()
    main.goto.assert_not_called()

def test_shared_browser_unknown_tab_fails():
    """Objective: Verify shared browser unknown tab fails.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    import browser_session
    main = Mock()
    main.url = 'https://example.invalid/'

    class Popup:
        closed = False
        close = Mock()

        def wait_for_load_state(self, *a, **k):
            return None

        def is_closed(self):
            return self.closed

        @property
        def url(self):
            raise PlaywrightError('tab URL unreadable')
    popup = Popup()
    context = Mock()
    context.pages = [main, popup]
    browser_session.install_single_tab_policy(context, main)
    callback = context.on.call_args.args[1]
    with pytest.raises(AssertionError, match='tab URL unreadable'):
        callback(popup)
    popup.close.assert_not_called()

def test_shared_browser_cleanup():
    """Objective: Verify shared browser cleanup.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    import browser_session
    main = Mock()
    main.bring_to_front.side_effect = PlaywrightError('simulated cleanup failure')
    context = SimpleNamespace(pages=[main])
    check_cleanup_scenarios(lambda: browser_session.ensure_single_tab(context, main))

def test_shared_browser_closed_auth_popup():
    """Objective: Verify shared browser closed auth popup.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    import browser_session

    class Popup:

        def __init__(self, closed):
            self.closed = closed

        def is_closed(self):
            return self.closed

        @property
        def url(self):
            raise PlaywrightError('popup unreadable')
    browser_session.wait_for_auth_popups_to_finish(SimpleNamespace(pages=[Popup(True)]), timeout_ms=100)
    with pytest.raises(AssertionError, match='popup unreadable'):
        browser_session.wait_for_auth_popups_to_finish(SimpleNamespace(pages=[Popup(False)]), timeout_ms=100)


def test_alerts_population_reader():
    """Objective: Verify alerts population reader.

Preconditions / Active Filters: Offline fake browser objects.

Test Steps:
1. Run the reader or caller with the configured fake.

Expected Result: Successful values are preserved and failed reads raise contextual failures."""
    from pages.alerts_analysis.population_page import AlertsPopulationPage
    page = AlertsPopulationPage.__new__(AlertsPopulationPage)
    BasePage.__init__(page, FakePage())
    operation = Mock()
    page._report_ready_locator = lambda: SimpleNamespace(is_visible=operation)
    check_reader_scenarios(operation, page._screen2_anchor_visible, False, False, '_screen2_anchor_visible')

def test_public_inquiries_coordinate_parse_failure():
    """Objective: Verify that invalid grid coordinates fail with the original cause.

Preconditions / Active Filters: Offline coordinate parsing.

Test Steps:
1. Parse valid and invalid grid coordinates.

Expected Result: Valid coordinates return the same band; invalid coordinates raise ReadError chained to the parsing error."""
    from core.errors import ReadError
    from pages.public_inquiries import page as inquiries

    assert inquiries.content_band(8, 8) == 2
    calls = (
        lambda: inquiries.content_band("invalid", 0),
        lambda: inquiries.header_index_at_x([], "invalid"),
        lambda: inquiries.header_index_at_x([("a", {"left": "invalid", "right": 1})], 0),
        lambda: inquiries.bind_viewport({"scrollTop": "invalid"}, None),
    )
    for call in calls:
        with pytest.raises(ReadError, match="parse failed for grid coordinates") as caught:
            call()
        assert isinstance(caught.value.__cause__, ValueError)


def test_db_parity_map_read_failure(monkeypatch):
    """Objective: Verify that map parity reads do not hide browser errors.

Preconditions / Active Filters: Offline fake map and browser objects.

Test Steps:
1. Read a map containing zero, a map without a number, and a map whose browser read fails.

Expected Result: Successful values are preserved and persistent browser errors raise LoadTimeoutError."""
    from core.base_page import BasePage
    from tests.helpers import db_parity_engine

    monkeypatch.setattr(BasePage, "_timeout_steps", lambda self, total_ms=None: [1, 1])
    container = Mock()
    container.page = FakePage()
    container.text_content.return_value = "0"
    assert db_parity_engine.map_number(container) == 0
    container.text_content.return_value = ""
    assert db_parity_engine.map_number(container) is None
    error = PlaywrightError("map unreadable")
    container.text_content.side_effect = error
    with pytest.raises(LoadTimeoutError, match="map unreadable") as caught:
        db_parity_engine.map_number(container)
    assert caught.value.__cause__ is error

    monkeypatch.setattr(db_parity_engine, "scope_host", lambda frame, scope: frame)
    host = Mock()
    named = host.get_by_role.return_value
    named.page = FakePage()
    named.count.return_value = 1
    assert db_parity_engine.map_container(host, "map", None) is named.first
    named.count.side_effect = error
    with pytest.raises(LoadTimeoutError, match="map unreadable"):
        db_parity_engine.map_container(host, "map", None)

@pytest.mark.parametrize("mode", ["html", "svg", "error", "svg_error"])
def test_refresh_caption_reads_html_and_svg(mode):
    """Objective: Verify freshness captions rendered as HTML or SVG.

Preconditions / Active Filters: Offline fake report frame.

Test Steps:
1. Read a freshness caption with the configured browser response.

Expected Result: HTML and SVG captions return their text; other browser errors fail the read."""
    from core.portal.page import ReportShell

    page = ReportShell.__new__(ReportShell)
    BasePage.__init__(page, FakePage())
    page.timeout = 100
    page._timeout_steps = lambda total_ms=None: [1, 1]
    page._last_refresh_phrase = lambda: "Updated"
    page._dismiss_powerbi_refresh_popup = lambda: None
    caption = Mock()
    parent = Mock()
    body = Mock()
    caption.locator.return_value = parent
    caption.inner_text.return_value = "Updated today"
    parent.inner_text.return_value = ""
    body.inner_text.return_value = ""
    if mode in ("svg", "svg_error"):
        caption.inner_text.side_effect = PlaywrightError("Node is not an HTMLElement")
        caption.text_content.return_value = "Updated today"
    if mode == "error":
        caption.inner_text.side_effect = PlaywrightError("caption unreadable")
    if mode == "svg_error":
        caption.text_content.side_effect = PlaywrightError("caption unreadable")
    frame = Mock()
    frame.get_by_text.return_value.first = caption
    frame.locator.return_value = body
    page._report_frame = lambda: frame

    from unittest.mock import patch
    with patch("core.portal.page.expect"):
        if mode in ("error", "svg_error"):
            with pytest.raises(LoadTimeoutError, match="caption unreadable"):
                page._last_refresh_caption_text()
        else:
            assert page._last_refresh_caption_text() == "Updated today"
            if mode == "svg":
                assert caption.inner_text.call_count == 1


@pytest.mark.parametrize("mode", ["alternative", "all_blocked", "read_error", "closed"])
def test_rescue_tab_alternative_click(mode):
    """Objective: Verify alternative targets for the same rescue tab.

Preconditions / Active Filters: Offline fake report frame.

Test Steps:
1. Click a tab whose first matching element cannot be clicked.

Expected Result: Another matching target can be clicked; unreadable elements and exhausted alternatives fail."""
    from core.errors import ReadError

    page = rescue_page()
    first = Mock()
    first.is_visible.return_value = True
    first.click.side_effect = PlaywrightTimeoutError("click intercepted")
    second = Mock()
    second.is_visible.return_value = True
    second.bounding_box.return_value = {"width": 100, "height": 30}
    second.get_attribute.return_value = "Tab"
    second.inner_text.return_value = "Tab"
    if mode == "all_blocked":
        second.click.side_effect = PlaywrightTimeoutError("alternative intercepted")
    if mode == "read_error":
        first.is_visible.side_effect = PlaywrightError("tab unreadable")
    if mode == "closed":
        page.page.closed = True
    matches = Mock()
    matches.count.return_value = 1
    matches.nth.return_value = first
    alternatives = Mock()
    alternatives.count.return_value = 1
    alternatives.nth.return_value = second
    frame = Mock()
    frame.get_by_text.return_value = matches
    frame.locator.return_value = alternatives
    page._report_frame = lambda: frame

    if mode == "alternative":
        page._click_text("Tab")
        second.click.assert_called_once_with(timeout=5000)
    else:
        with pytest.raises(ReadError):
            page._click_text("Tab")
        if mode in ("read_error", "closed"):
            second.click.assert_not_called()


def test_rescue_graph_reads_multiline_snapshot_label():
    """Objective: Verify a graph label split across rendered lines.

Preconditions / Active Filters: Offline graph snapshot containing a multiline label.

Test Steps:
1. Read the graph when the direct label lookup finds no single element.
2. Repeat with a snapshot that does not contain the label.

Expected Result: The label captured in the graph is returned; a missing label fails."""
    from core.errors import ReadError

    page = rescue_page()
    page._scroll_exact = Mock()
    visual = {"x": 1100, "y": 100, "w": 200, "h": 100, "body": "2026\nEvent\nlabel 27", "lines": []}
    page._snap = Mock(return_value={"visuals": [visual], "runs": []})
    page._graph_band = Mock(return_value=(80, 250, True))
    page._phrase = Mock(return_value="")
    graph = {"year": 2026, "representation_table": [{"event": "Event label", "value": 27}]}
    assert page._read_graph(graph)["representation_table"][0]["event"] == "Event label"
    visual["body"] = "2026 Other label 27"
    with pytest.raises(ReadError, match="actual graph label is missing"):
        page._read_graph(graph)

@pytest.mark.parametrize("mode", ["detached", "detaches_during_read", "unreadable", "closed"])
def test_hosen_listbox_detached_frame(mode):
    """Objective: Verify listbox searches across detached and active frames.

Preconditions / Active Filters: Offline fake frames and browser objects.

Test Steps:
1. Search for a date listbox after a frame read fails.

Expected Result: Only a confirmed detached frame on an open page is skipped; other read errors fail."""
    from pages.hosen_status.page import HosenStatusPage

    page = HosenStatusPage.__new__(HosenStatusPage)
    BasePage.__init__(page, FakePage(closed=mode == "closed"))
    page._timeout_steps = lambda total_ms=None: [1, 1]

    first = Mock()
    first.is_detached.return_value = mode == "detached"
    first_boxes = first.get_by_role.return_value

    def fail_read():
        if mode in ("detaches_during_read", "closed"):
            first.is_detached.return_value = True
            raise PlaywrightError("Frame was detached")
        raise PlaywrightError("listbox unreadable")

    first_boxes.count.side_effect = fail_read
    second = Mock()
    second.is_detached.return_value = False
    box = Mock()
    box.is_visible.return_value = True
    box.get_attribute.return_value = "SlicerDate"
    second.get_by_role.return_value.count.return_value = 1
    second.get_by_role.return_value.nth.return_value = box

    if mode in ("detached", "detaches_during_read"):
        assert page._visible_listbox([first, second]) == (box, second)
    else:
        with pytest.raises(AssertionError):
            page._visible_listbox([first, second])


def test_marsal_svg_group_text_uses_text_content():
    """Objective: Marsal group scans read SVG text.

    Preconditions / Active Filters: Offline fake group node.

    Test Steps:
    1. Read a group whose inner_text fails because the node is not HTML.

    Expected Result: The SVG text is returned. Other read errors still fail.
    """
    from pages.marsal.page import node_text

    node = Mock()
    node.inner_text.side_effect = PlaywrightError("Node is not an HTMLElement")
    node.text_content.return_value = "שינוע 12"
    assert node_text(node, 800) == "שינוע 12"

    node.inner_text.side_effect = PlaywrightError("group unreadable")
    with pytest.raises(PlaywrightError, match="group unreadable"):
        node_text(node, 800)


def test_alerts_svg_tooltip_uses_text_content():
    """Objective: Population tooltips rendered as SVG still return their text.

    Preconditions / Active Filters: Offline fake report frame.

    Test Steps:
    1. Read a visible tooltip whose inner_text fails because the node is not HTML.

    Expected Result: The SVG tooltip text is returned. Other read errors still fail.
    """
    from pages.alerts_analysis.population_page import AlertsPopulationPage

    page = AlertsPopulationPage.__new__(AlertsPopulationPage)
    BasePage.__init__(page, FakePage())
    page.timeout = 100
    page._timeout_steps = lambda total_ms=None: [1, 1]
    target = Mock()
    target.is_visible.return_value = True
    target.inner_text.side_effect = PlaywrightError("Node is not an HTMLElement")
    target.text_content.return_value = "מחוז דרום 12"
    node = Mock()
    node.count.return_value = 1
    node.first = target
    frame = Mock()
    frame.locator.return_value.filter.return_value = node
    page._report_frame = lambda: frame
    assert page._tooltip_text() == "מחוז דרום 12"

    target.inner_text.side_effect = PlaywrightError("tooltip unreadable")
    with pytest.raises(LoadTimeoutError, match="tooltip unreadable"):
        page._tooltip_text()


def test_alerts_unhoverable_mark_is_skipped():
    """Objective: A chart mark whose hover times out is skipped while later marks are read.

    Preconditions / Active Filters: Offline fake chart marks.

    Test Steps:
    1. Hover two visible marks where the first hover times out and the second opens a tooltip.
    2. Repeat with the page closed.

    Expected Result: The readable mark is kept. A closed page still fails.
    """
    from pages.alerts_analysis.population_page import AlertsPopulationPage

    page = AlertsPopulationPage.__new__(AlertsPopulationPage)
    BasePage.__init__(page, FakePage())
    page.timeout = 100
    page._timeout_steps = lambda total_ms=None: [1, 1]
    page._dismiss_overlay = lambda: None
    page._tooltip_text = lambda: "מחוז צפון\n12"

    blocked = Mock()
    blocked.is_visible.return_value = True
    blocked.hover.side_effect = PlaywrightTimeoutError("hover blocked")
    readable = Mock()
    readable.is_visible.return_value = True
    marks = Mock()
    marks.count.return_value = 2
    marks.nth.side_effect = lambda index: blocked if index == 0 else readable
    container = Mock()
    container.locator.return_value = marks

    found = page._hover_mark_values(container, lambda raw: ("מחוז צפון", 12) if "12" in raw else None)
    assert found == {"מחוז צפון": 12}

    page.page = FakePage(closed=True)
    with pytest.raises(ReadError, match="hover blocked"):
        page._hover_mark_values(container, lambda raw: ("מחוז צפון", 12))


def test_fleet_optional_hierarchy_focus_tolerates_missing_tooltip():
    """Objective: An optional hierarchy focus hover does not block the control probe.

    Preconditions / Active Filters: Offline fake fleet page.

    Test Steps:
    1. Probe expansion when the segment tooltip does not appear.
    2. Probe again when the hover raises another read failure.

    Expected Result: The control is still probed. Other read failures still fail.
    """
    page = fleet_page()
    page.hover_chart_segment = Mock(
        side_effect=LoadTimeoutError("chart tooltip for segment 'x' on 'unit'", steps_ms=[1])
    )
    page.dismiss_tooltip = Mock()
    page._segment_label_target = Mock(return_value=SimpleNamespace(click=Mock()))
    page._find_expand_hierarchy_button = Mock(return_value=SimpleNamespace(is_visible=lambda **k: True))
    assert page.probe_expand_hierarchy("unit", segment_label="x") == "enabled"

    page.hover_chart_segment.side_effect = LoadTimeoutError("tooltip unreadable", steps_ms=[1])
    with pytest.raises(LoadTimeoutError, match="tooltip unreadable"):
        page.probe_expand_hierarchy("unit", segment_label="x")


def test_credit_overlay_click_uses_report_frame():
    """Objective: Overlay dismissal evaluates the report document, not a FrameLocator.

    Preconditions / Active Filters: Offline fake iframe.

    Test Steps:
    1. Click the topmost overlay node at a viewport coordinate.

    Expected Result: The report Frame receives the click script.
    """
    from pages.credit_consumption.credit_consumption_page import CreditConsumptionPage

    page = CreditConsumptionPage.__new__(CreditConsumptionPage)
    BasePage.__init__(page, FakePage())
    page.timeout = 100
    page._timeout_steps = lambda total_ms=None: [1, 1]
    frame = Mock()
    frame.evaluate.return_value = "BUTTON close"
    handle = Mock()
    handle.content_frame.return_value = frame
    iframe = Mock()
    iframe.bounding_box.return_value = {"x": 10, "y": 20, "width": 800, "height": 600}
    iframe.element_handle.return_value = handle
    iframe.content_frame = object()
    page._dashboard_iframe = lambda: iframe
    page._click_topmost_at(40, 50)
    frame.evaluate.assert_called_once()
    assert frame.evaluate.call_args.args[1] == [30, 30]


def test_fleet_unmeasurable_shape_is_skipped():
    """Objective: Chart scans skip glyphs whose short geometry probe times out.

    Preconditions / Active Filters: Offline fake page.

    Test Steps:
    1. Measure a chart glyph whose bounding box times out.

    Expected Result: An open page skips the glyph. A closed page fails.
    """
    from pages.fleet_dashboard.main_dashboard_page import MainDashboardPage
    from core.errors import ReadError

    page = MainDashboardPage.__new__(MainDashboardPage)
    page.page = FakePage()
    shape = Mock()
    shape.bounding_box.side_effect = PlaywrightTimeoutError("Timeout 300ms exceeded")
    assert page._scan_shape_box(shape, 300) is None

    page.page = FakePage(closed=True)
    with pytest.raises(ReadError, match="page is closed"):
        page._scan_shape_box(shape, 300)


def test_portal_environment_combobox_opens_from_selection_label():
    """Objective: The environment list opens when the selected label covers the combobox.

    Preconditions / Active Filters: Offline fake combobox.

    Test Steps:
    1. Open a combobox whose input click is intercepted by the selected label.

    Expected Result: The visible selection label is clicked.
    """
    from pages.portal.portal_page import PortalPage

    page = PortalPage.__new__(PortalPage)
    combo = Mock()
    combo.click.side_effect = PlaywrightTimeoutError("intercepted")
    selection = Mock()
    selection.count.return_value = 1
    selection.first.is_visible.return_value = True
    page.page = Mock()
    page.page.locator.return_value.filter.return_value = selection
    page._open_environment_combobox(combo)
    selection.first.click.assert_called_once_with(timeout=5000)
