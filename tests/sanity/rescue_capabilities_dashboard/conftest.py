"""Rescue Capabilities sanity fixture."""

pytest_plugins = ["tests.helpers.sanity_yaml.plugin"]

from tests.helpers.dashboard_fixture import bind_dashboard
from pages.rescue_capabilities.page import RescueCapabilitiesPage

dashboard = bind_dashboard(RescueCapabilitiesPage)
