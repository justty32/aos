# timerwhen.py: how timer add reads D (a duration) and T (a time of day, or ISO 8601): to seconds, and to the epoch.
# "timer add" in the details of aos-spec/agent/timer. Used by the timer proc's commands (timercmds).
import datetime, re

DUR_RE = re.compile(r'([1-9][0-9]*)([smhd]?)')
NO_TIME = (ValueError, OverflowError, OSError)      # what datetime raises for a time it cannot hold (outside the years 1 to 9999, or within a day of their ends)
UNIT = {'': 1, 's': 1, 'm': 60, 'h': 3600, 'd': 86400}


def dur(s):
    """D ("timer add" in aos-spec/agent/timer) = a positive whole number of seconds, or with s, m, h, d; at least 1 s. -> seconds or None."""
    m = DUR_RE.fullmatch(s or '')
    return int(m.group(1)) * UNIT[m.group(2)] if m else None


def when(s, now):
    """T ("timer add" in aos-spec/agent/timer) = 09:00 (the next 09:00) or ISO 8601 with no blanks (no zone = local time). -> epoch or None;
    one of NO_TIME when T is well written but no time that can be held."""
    if not s or any(c.isspace() for c in s):
        return None
    m = re.fullmatch(r'(\d{1,2}):(\d{2})(?::(\d{2}))?', s)
    if m:
        h, mi, se = int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)
        if h > 23 or mi > 59 or se > 59:
            return None
        d = datetime.datetime.fromtimestamp(now)      # naive local wall clock: the offset of the day of T is used, not now's
        t = d.replace(hour=h, minute=mi, second=se, microsecond=0)
        if t.timestamp() <= now:
            t = (d.replace(hour=12) + datetime.timedelta(days=1)).replace(hour=h, minute=mi, second=se, microsecond=0)
        return t.timestamp()
    try:
        t = datetime.datetime.fromisoformat(s)
    except ValueError:
        return None
    if t.tzinfo is None:
        t = t.astimezone()      # no zone: local time
    return t.timestamp()
