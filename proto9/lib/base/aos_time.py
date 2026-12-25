# aos_time.py: the UTC time as aos writes it (2026-12-07T14:46:38Z, "Format" in aos-spec/proc/log) and that time in local time.
import calendar
import datetime
import time

UTC = '%Y-%m-%dT%H:%M:%SZ'      # always UTC, whole seconds, a "Z" at the end; the same text in every log line and state file


def utc_iso(t=None):
    """Epoch seconds t (None: now) -> '2026-12-07T14:46:38Z' (the fraction is cut, not rounded)."""
    return time.strftime(UTC, time.gmtime(t))


def local_iso(t):
    """Epoch seconds t -> '2026-12-07T22:46:38+08:00', local time with the zone; raises for a t that cannot be printed."""
    return datetime.datetime.fromtimestamp(t).astimezone().isoformat(timespec='seconds')


def local_of(text):
    """A time utc_iso wrote -> local_iso of it; '' for anything else."""
    try:
        return local_iso(calendar.timegm(time.strptime(text, UTC)))
    except (TypeError, ValueError, OverflowError, OSError):
        return ''
