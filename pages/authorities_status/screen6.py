"""Authorities Status report — Screen 6."""

from __future__ import annotations

import re
from collections.abc import Sequence
from playwright.sync_api import Locator
from playwright.sync_api import Error as PlaywrightError
from core.errors import LoadTimeoutError, ReadError, redact_read_error, handle_cleanup_error

from pages.authorities_status.common import (
    AuthoritiesStatusCommon,
    load_script,
    plain,
)


INDICATOR_BOOL_JS = load_script("screen6/indicator_bool.js")
MARK_ROLE_CARD_JS = load_script("screen6/mark_role_card.js")
CLEAR_ATTRIBUTE_MARKS_JS = load_script("common/clear_attribute_marks.js")
MUNICIPALITY_NODE_JS = load_script("screen6/municipality_node.js")



class AuthoritiesStatusScreen6(AuthoritiesStatusCommon):
    def open_screen_6(self, title: str) -> None:
        """Open Screen 6 from the golden title."""
        self.open_screen_by_title(title)

    def _indicator_from_text(self, text: str) -> bool:
        """True for a check indicator and false for a cross indicator."""
        raw = plain(text)
        if re.search(r"✗|✘|✕|✖|×|cross|לא[\s_]*התייצב|לא נבחר", raw, re.IGNORECASE):
            return False
        if re.search(r"✓|✔|√|☑|check|התייצב|נבחר", raw, re.IGNORECASE):
            return True
        for match in re.finditer(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", text or ""):
            red, green, blue = (int(match.group(index)) for index in (1, 2, 3))
            if max(red, green, blue) < 70:
                continue
            if green >= red + 12 and green >= blue + 8:
                return True
            if red >= green + 12 and red >= blue:
                return False
        raise AssertionError(
            f"התייצב indicator was not a check or a cross ({raw[:160]!r})"
        )

    def _indicator_bool(self, node: Locator) -> bool:
        """True for a check indicator and false for a cross indicator."""
        try:
            raw = node.evaluate(
                INDICATOR_BOOL_JS
            )
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as exc:
            if isinstance(exc, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError("התייצב indicator was not readable") from exc
        text = plain(raw if isinstance(raw, str) else "")
        if re.search(r"✗|✘|✕|✖|×|cross|לא[\s_]*התייצב|לא נבחר", text, re.IGNORECASE):
            return False
        if re.search(r"✓|✔|√|☑|check|התייצב|נבחר", text, re.IGNORECASE):
            return True
        raise AssertionError("התייצב indicator was not a check or a cross")

    def _mark_role_card(
        self,
        role: str,
        roles: Sequence[str] | None = None,
        anchor: str = "",
        municipalities: list | None = None,
        summary_labels: Sequence[str] | None = None,
    ) -> dict | None:
        """Card whose own header equals ``role``. A longer header stays a different card."""
        names = [str(item) for item in (roles or (role,))]
        frames = list(self.page.frames)
        last = ""
        for frame in frames:
            found = self.retry_with_backoff(
                lambda _retry_step: (frame.evaluate(
                    MARK_ROLE_CARD_JS,
                    {
                        "role": role,
                        "roles": names,
                        "anchor": anchor,
                        "attr": "data-authorities-role-card",
                        "municipalities": [
                            {
                                "name": str(row.get("רשות", "")),
                                "extra": str(row.get("תפקיד_נוסף", "") or ""),
                            }
                            for row in (municipalities or [])
                            if isinstance(row, dict)
                        ],
                        "summary": [str(label) for label in (summary_labels or [])],
                    },
                )),
                description=f"AuthoritiesStatusPage._mark_role_card: read for role={redact_read_error(role)}, roles={redact_read_error(roles)}",
                retry_on=(PlaywrightError,),
            )
            if isinstance(found, dict) and found.get("ok"):
                return found
            if isinstance(found, str) and found and (not last or "no-header" in last):
                last = found
        if last:
            raise AssertionError(f"roles: card for {role!r} was not visible (near={last!r})")
        return None

    def _clear_role_card(self) -> None:
        """Drop the role-card mark."""
        try:
            self._report_frame().evaluate(
                CLEAR_ATTRIBUTE_MARKS_JS,
                "data-authorities-role-card",
            )
        except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
            handle_cleanup_error(cleanup_error, 'AuthoritiesStatusPage._clear_role_card: cleanup for self._report_frame()')

    def _municipality_node(self, card: Locator, name: str, extra: str | None) -> Locator:
        """Smallest card node that contains this authority and optional extra role."""
        try:
            handle = card.evaluate_handle(
                MUNICIPALITY_NODE_JS,
                {"name": name, "extra": extra or ""},
            )
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as exc:
            if isinstance(exc, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"roles: municipality {name!r} was not visible") from exc
        element = handle.as_element()
        if element is None:
            raise AssertionError(f"roles: municipality {name!r} was not visible")
        return element

    def _read_roles(self, golden_roles: list) -> list[dict]:
        """One attendance card per ``role`` in the golden list."""
        names = [
            str(item.get("role", ""))
            for item in golden_roles
            if isinstance(item, dict)
        ]
        found: list[dict] = []
        for item in golden_roles:
            if not isinstance(item, dict):
                continue
            role = str(item.get("role", ""))
            municipalities_in = item.get("municipalities") or []
            anchor = ""
            if municipalities_in and isinstance(municipalities_in[0], dict):
                anchor = str(municipalities_in[0].get("רשות", ""))
            summary_expected = item.get("summary") if isinstance(item.get("summary"), dict) else {}
            card = self._mark_role_card(
                role,
                names,
                anchor,
                municipalities_in,
                [self._filter_role_name(key) for key in summary_expected],
            )
            if not isinstance(card, dict):
                raise AssertionError(f"roles: card for {role!r} was not visible")
            blob = str(card.get("blob") or "")
            hits = card.get("rows") if isinstance(card.get("rows"), list) else []
            geometric = card.get("summary") if isinstance(card.get("summary"), dict) else {}
            summary = {}
            for key in summary_expected:
                label = self._filter_role_name(key)
                summary[key] = geometric.get(label) or self._metric_near(blob, label, "digit")
            municipalities = []
            hit_index = 0
            for gold_row in item.get("municipalities") or []:
                if not isinstance(gold_row, dict):
                    continue
                name = str(gold_row.get("רשות", ""))
                extra = gold_row.get("תפקיד_נוסף")
                hit = hits[hit_index] if hit_index < len(hits) else {}
                hit_index += 1
                if not isinstance(hit, dict) or not hit.get("found"):
                    raise AssertionError(
                        f"roles: municipality {name!r} {extra!r} was not visible on {role!r} ({blob[:500]!r})"
                    )
                row = {
                    "רשות": name,
                    "התייצב": self._indicator_from_text(str(hit.get("indicator") or "")),
                }
                if "תפקיד_נוסף" in gold_row:
                    row["תפקיד_נוסף"] = plain(str(extra or ""))
                municipalities.append(row)
            found.append(
                {"role": role, "summary": summary, "municipalities": municipalities}
            )
        return found

    def read_screen_6_metrics(self, block: dict) -> dict:
        """Screen 6 metrics for the keys present on ``block``."""
        return self.read_block_metrics(block)
