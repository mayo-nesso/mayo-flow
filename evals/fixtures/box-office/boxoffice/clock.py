"""The one place that reads the time. Tests can freeze it."""
from datetime import datetime, timezone

FORMAT = "%Y-%m-%dT%H:%M:%SZ"

_frozen = None


def freeze(iso):
    """Freeze the clock at an ISO string. Pass None to run again."""
    global _frozen
    _frozen = None if iso is None else parse(iso)


def now():
    if _frozen is not None:
        return _frozen
    return datetime.now(timezone.utc)


def now_iso():
    return now().strftime(FORMAT)


def parse(iso):
    return datetime.strptime(iso, FORMAT).replace(tzinfo=timezone.utc)


def has_passed(iso):
    return parse(iso) <= now()
