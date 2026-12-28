"""Rescue Capabilities sanity fixture."""

from tests.helpers.dashboard_fixture import bind_dashboard
from pages.rescue_capabilities.page import RescueCapabilitiesPage

dashboard = bind_dashboard(RescueCapabilitiesPage)
