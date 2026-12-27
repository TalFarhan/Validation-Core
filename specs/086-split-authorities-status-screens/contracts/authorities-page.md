# Contract: Authorities Status Dashboard Page

## Existing consumer interface

Existing consumers continue to use:

```python
from pages.authorities_status.page import AuthoritiesStatusPage

dashboard = AuthoritiesStatusPage(browser_page)
```

`AuthoritiesStatusPage` remains a subclass of `ReportShell`. It exposes every existing public and private method under the same name, with the same parameters, defaults, return values, and exceptions. Class attributes, including `DASHBOARD_SEARCH_TERM`, remain available.

The public methods are:

- Screen 1: `wait_for_screen_1_idle`, `select_screen_1_filter`, `wait_for_screen_1_filter_labels`, `section_anchor_visible`, `read_screen_1_metrics`
- Screen 2: `wait_for_screen_2_idle`, `open_screen_2`, `select_screen_2_filter`, `screen_2_section_visible`, `select_sub_tab`, `extract_visual_as_table`, `read_screen_2_metrics`
- Screen 3: `wait_for_screen_3_idle`, `open_screen_3`, `select_screen_3_filter`, `screen_3_section_visible`, `read_screen_3_metrics`
- Screens 4–7: `open_screen_4(title)`, `open_screen_5(title)`, `open_screen_6(title)`, `open_screen_7(title)`, `read_screen_4_metrics(block)`, `read_screen_5_metrics(block)`, `read_screen_6_metrics(block)`, `read_screen_7_metrics(block)`
- Shared block operations: `wait_for_block_idle`, `open_screen_by_title`, `apply_block_filters`, `read_block_metrics`
- Inherited portal operations supplied by `ReportShell`, including navigation and freshness verification

## Final class structure

```python
# pages/authorities_status/page.py
from pages.authorities_status.screen1 import AuthoritiesStatusScreen1
from pages.authorities_status.screen2 import AuthoritiesStatusScreen2
from pages.authorities_status.screen3 import AuthoritiesStatusScreen3
from pages.authorities_status.screen4 import AuthoritiesStatusScreen4
from pages.authorities_status.screen5 import AuthoritiesStatusScreen5
from pages.authorities_status.screen6 import AuthoritiesStatusScreen6
from pages.authorities_status.screen7 import AuthoritiesStatusScreen7

class AuthoritiesStatusPage(
    AuthoritiesStatusScreen1,
    AuthoritiesStatusScreen2,
    AuthoritiesStatusScreen3,
    AuthoritiesStatusScreen4,
    AuthoritiesStatusScreen5,
    AuthoritiesStatusScreen6,
    AuthoritiesStatusScreen7,
):
    """Authorities Status report — Screen 1 through Screen 7 readers."""
```

Each screen class inherits directly from `AuthoritiesStatusCommon`. `AuthoritiesStatusCommon` inherits directly from `ReportShell`. No method is defined by more than one of these dashboard classes.

## Internal module dependencies

- Screen modules may import public definitions from `common.py`.
- `common.py` and screen modules do not import `page.py`.
- Screen modules do not import other screen modules.
- Existing calls from the common dispatcher to screen-specific methods continue through `self`, using the original conditions. These calls are listed in [method-mapping.md](../method-mapping.md).
- Module-level helpers imported across modules use the public names listed in the mapping.
- The facade does not need to re-export private module-level helpers.

## JavaScript loading

```python
def load_script(relative_path: str) -> str:
    """Read a UTF-8 JavaScript asset relative to pages/authorities_status/js/."""
```

- Example: `load_script("screen1/count_for_heading.js")`.
- Cache results with `functools.lru_cache`.
- Store the loaded content in a module-level constant and use that constant where the original literal appeared.
- Missing files and decoding errors propagate.
- The dynamic back-control script substitutes only its designated placeholders and produces the same output for every combination of `present` and `point`.

## Test compatibility

- Existing Authorities Status sanity and UI tests, fixtures, and golden data remain unchanged.
- Existing unit tests may redirect module-level patches to the module that now executes the affected code.
- Instance-level substitutions continue to work because all methods share one instance.
- Assertions, expected values, and test scenarios remain unchanged.
- No new validation checks or tests are added.
