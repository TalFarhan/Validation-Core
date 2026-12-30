# Contract: Pytest Plugins

## Registration

The root `conftest.py` registers each plugin once:

```python
pytest_plugins = [
    "tests.plugins.reporting",
    "tests.plugins.diagnostics",
    "tests.plugins.browser",
    "tests.helpers.sanity_yaml.plugin",
]
```

Nested conftest files do not define `pytest_plugins`. Plugins do not import dashboard pages or database clients.

## Ownership

Line numbers refer to the 660-line root `conftest.py` inspected during planning.

| Destination | Existing definitions |
| --- | --- |
| `tests/plugins/reporting.py` | `_safe_artifact_name`, `_test_artifact_dir`, `_test_failed`, `_pytest_item_status`, `_default_launch_name`, active configuration and validation-step listener, ReportPortal helpers, launch metadata helpers, `pytest_configure`, `pytest_sessionfinish`, `run_report_book`, `test_run_report` |
| `tests/plugins/diagnostics.py` | `_as_playwright_page`, `_active_playwright_page`, `_attach_failure_screenshot`, `_stop_tracing`, `pytest_runtest_makereport` |
| `tests/plugins/browser.py` | `AUTH_PATH`, `pytest_addoption`, `_want_video`, `_save_session_video`, `video_run_dir`, `browser_context`, `session_page`, `auth_page` |
| `tests/helpers/sanity_yaml/plugin.py` | Existing `--sanity-tag` option and collection filter |
| Root `conftest.py` | Plugin registration and a short description of plugin ownership |

## Preserved behavior

- Fixture names, scopes, autouse behavior, and teardown order remain unchanged.
- `run_report_book` and `test_run_report` continue to produce the CSV report.
- `test_run_report` remains automatically applied to every test.
- `--video`, `--sanity-tag`, `--reportportal`, `--html`, and `--junitxml` retain their behavior.
- One run directory and one manifest are created per run.
- Reporting configuration occurs before ReportPortal, HTML, and JUnit consume their settings.
- Failure screenshots are captured once and attached to HTML and ReportPortal as before.
- Traces and videos are saved under the same conditions.
- Existing exception handling during reporting and cleanup is preserved.
- Each plugin is registered once; no hook or fixture is duplicated through root re-exports.

## Cross-plugin interfaces

- Reporting exposes public functions for artifact directory lookup, test failure status, and sending screenshots to ReportPortal.
- Diagnostics exposes public functions for stopping traces.
- Browser imports those public functions from reporting and diagnostics.
- Diagnostics imports reporting. Reporting imports neither of the other new plugins.
- Mutable run paths remain owned by reporting and are accessed through its functions.
