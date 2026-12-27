"""Generic, report-agnostic failures so reports can distinguish load timeouts from data bugs."""

import re


_SECRET = re.compile(
    r"(?i)\b(password|passwd|token|access_token|refresh_token|authorization|cookie|secret|api_key)"
    r"(\s*[=:]\s*)([^\s,;&]+)"
)


def redact_read_error(value: object) -> str:
    """Return diagnostic text with common credential values removed."""
    return _SECRET.sub(r"\1\2[redacted]", str(value))


class ReadError(AssertionError):
    """A required page read failed; the message identifies the reader and target."""


class LoadTimeoutError(AssertionError):
    """UI did not become ready within the progressive wait budget."""

    def __init__(
        self,
        description: str,
        *,
        steps_ms: list[int],
        cause: BaseException | None = None,
    ):
        total = sum(steps_ms)
        message = (
            f"[LOAD_TIMEOUT] {description} — לא הופיע בזמן "
            f"(תקציב={total}ms, צעדים={steps_ms}ms). "
            f"זה כשל טעינה/המתנה, לא בהכרח באג נתונים."
        )
        super().__init__(message)
        self.description = description
        self.steps_ms = steps_ms
        self.cause = cause


def save_read_state(value: object) -> tuple:
    """Remember a collection or scalar before retrying a read."""
    if isinstance(value, list):
        return value, list(value)
    if isinstance(value, dict):
        return value, dict(value)
    if isinstance(value, set):
        return value, set(value)
    return value, value


def restore_read_state(saved: tuple) -> object:
    """Restore state so a retried read does not duplicate partial results."""
    value, snapshot = saved
    if isinstance(value, list):
        value[:] = snapshot
    elif isinstance(value, dict):
        value.clear()
        value.update(snapshot)
    elif isinstance(value, set):
        value.clear()
        value.update(snapshot)
    return value

def handle_cleanup_error(error: Exception, description: str) -> None:
    """Attach a cleanup failure to an active error, or fail if cleanup was required."""
    detail = f"{description}: {type(error).__name__}: {redact_read_error(error)}"
    current: BaseException = error
    primary = current.__context__
    seen = {id(current)}
    # Skip causes belonging to the cleanup failure itself when a nested helper
    # wrapped that failure before it reached this handler.
    while primary is not None and current.__cause__ is primary and id(primary) not in seen:
        seen.add(id(primary))
        current = primary
        primary = current.__context__
    if primary is not None and primary is not error:
        primary.add_note(detail)
        return
    raise ReadError(detail) from error
