# aos_time.py: the UTC time as aos writes it (2026-12-07T14:46:38Z, "Format" in aos-spec/proc/log) and reading it back.
import time

UTC = '%Y-%m-%dT%H:%M:%SZ'      # always UTC, whole seconds, a "Z" at the end; the same text in every log line and state file


def utc_iso(t=None):
    """Epoch seconds t (None: now) -> '2026-12-07T14:46:38Z' (the fraction is cut, not rounded)."""
    return time.strftime(UTC, time.gmtime(t))
