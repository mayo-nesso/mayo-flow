"""Ticket codes: make them and read them."""
import re

from .errors import BadRequest

_CURRENT = re.compile(r"^T-(\d{4})-(\d{5})-([A-Z])$")
_OLD = re.compile(r"^BO(\d+)/(\d{4})$")


def _check_letter(event_no, seq):
    return chr(ord("A") + (event_no * 31 + seq) % 26)


def make_code(event_no, seq):
    letter = _check_letter(event_no, seq)
    return f"T-{event_no:04d}-{seq:05d}-{letter}"


def parse_code(code):
    """Read a code into {"event_no", "seq", "legacy"}."""
    match = _CURRENT.match(code or "")
    if match:
        event_no, seq = int(match.group(1)), int(match.group(2))
        if match.group(3) != _check_letter(event_no, seq):
            raise BadRequest("bad ticket code")
        return {"event_no": event_no, "seq": seq, "legacy": False}
    match = _OLD.match(code or "")
    if match:
        return {"event_no": int(match.group(1)), "seq": int(match.group(2)),
                "legacy": True}
    raise BadRequest("bad ticket code")
