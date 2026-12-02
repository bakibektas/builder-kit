# ABOUTME: Reads the decision-review and lesson-compaction counts from a preference line.
# ABOUTME: A missing or broken count means 10, so an older install keeps the count it always used.
"""The counts that decide when a batch review and a lesson compaction run.

The hub and the installer refuse a count outside 3 to 50 before they write. This module only
reads, and a count outside that range becomes 10, so a hook never stops on a broken line.
"""
import re

COUNT_MIN, COUNT_MAX, COUNT_DEFAULT = 3, 50, 10
_REVIEW = re.compile(r"^every\s+(\d+)\s*,\s*(with a blind reviewer|no blind reviewer)\s*$", re.I)
_LESSONS = re.compile(r"^every\s+(\d+)\s*$", re.I)


def _flat(value):
    return " ".join(str(value or "").replace("\r", " ").split()).rstrip(".")


def parse_review(value):
    """Return (count, "blind" or "self"). A missing or broken line is 10 and a blind reviewer.

    A count outside 3 to 50 becomes 10 and keeps the mode the line named, so "no blind reviewer"
    is not lost when only the number is broken."""
    m = _REVIEW.match(_flat(value))
    if not m:
        return COUNT_DEFAULT, "blind"
    n = int(m.group(1))
    mode = "self" if m.group(2).lower().startswith("no") else "blind"
    if not COUNT_MIN <= n <= COUNT_MAX:
        n = COUNT_DEFAULT
    return n, mode


def parse_lessons(value):
    """Return the lesson count. Anything other than `every N` inside 3 to 50 is 10."""
    m = _LESSONS.match(_flat(value))
    if not m:
        return COUNT_DEFAULT
    n = int(m.group(1))
    return n if COUNT_MIN <= n <= COUNT_MAX else COUNT_DEFAULT


def review_text(n, mode):
    """The canonical Decision review line for a count and a mode."""
    clause = "no blind reviewer" if mode == "self" else "with a blind reviewer"
    return "every %d, %s" % (int(n), clause)


def lesson_text(n):
    """The canonical Lesson compaction line."""
    return "every %d" % int(n)


def accept_count(value):
    """Return a whole number from 3 to 50, or None when the hub must refuse the value.

    A boolean is not a count, even though it is an integer, and a fraction is not a count."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        n = value
    elif isinstance(value, float):
        return None
    else:
        text = str(value).strip()
        if not text.isdecimal():
            return None
        try:
            n = int(text)
        except ValueError:
            return None
    return n if COUNT_MIN <= n <= COUNT_MAX else None
