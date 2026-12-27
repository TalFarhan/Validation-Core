"""Offline characterization of virtual grid scrolling and paint waiting."""

import pytest
from playwright.sync_api import Error

from core.components import virtual_grid
from core.errors import ReadError


class Grid:
    def __init__(self, result=True):
        self.result = result
        self.calls = []

    def evaluate(self, script, *args):
        self.calls.append((script, args))
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


@pytest.mark.parametrize("mode", ["top", "down", "page", "x-start", "x"])
@pytest.mark.parametrize("result", [True, False])
def test_scroll_modes(mode, result):
    """Objective: Preserve grid scrolling modes and return values.

    Preconditions / Active Filters: A fake grid.

    Test Steps:
    1. Scroll the grid in the selected mode.

    Expected Result: The mode is passed to the browser and the boolean result is returned.
    """
    grid = Grid(result)
    assert virtual_grid.scroll_grid(grid, mode) is result
    assert len(grid.calls) == 1
    assert grid.calls[0][1] == (mode,)


def test_wait_for_paint():
    """Objective: Preserve waiting for two animation frames.

    Preconditions / Active Filters: A fake grid.

    Test Steps:
    1. Wait for the grid to paint.

    Expected Result: The browser evaluates a wait for two animation frames.
    """
    grid = Grid()
    assert virtual_grid.wait_for_grid_paint(grid) is None
    assert grid.calls[0][0].count("requestAnimationFrame") == 2


@pytest.mark.parametrize(
    "public,args",
    [
        ("scroll_grid", ("down",)),
        ("wait_for_grid_paint", ()),
    ],
)
def test_grid_errors(public, args):
    """Objective: Preserve failures when a grid cannot be scrolled or painted.

    Preconditions / Active Filters: A fake grid that raises a browser error.

    Test Steps:
    1. Perform the selected grid operation.

    Expected Result: ReadError is raised with the original browser error as its cause.
    """
    error = Error("detached")
    with pytest.raises(ReadError) as caught:
        getattr(virtual_grid, public)(Grid(error), *args)
    assert caught.value.__cause__ is error
