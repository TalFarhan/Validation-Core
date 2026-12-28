"""Register the project-wide pytest plugins.

tests.plugins.reporting: run directory, CSV reports, and ReportPortal.
tests.plugins.diagnostics: failure screenshots and traces.
tests.plugins.browser: browser session, authentication, and video.
tests.helpers.sanity_yaml.plugin: the --sanity-tag filter.
"""

pytest_plugins = [
    "tests.plugins.reporting",
    "tests.plugins.diagnostics",
    "tests.plugins.browser",
    "tests.helpers.sanity_yaml.plugin",
]
