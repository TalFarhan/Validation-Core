"""Authorities Status report — Screen 1 through Screen 7 readers."""

from __future__ import annotations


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
