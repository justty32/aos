# ecareset.py: a CLI's own words about a used-up usage limit: is this one, and when does it reset ("The CLIs' words" in aos-spec/agent/eca/impl/usage-limit).
# Only text in, epoch seconds out; the clock and the local zone are the caller's. What the agent does with it: agentreset.py.
import datetime
import json
import os
import re
import zoneinfo

import ecaquiet

LIMITED = re.compile(r"\bhit your (?:[\w'’.-]+ ){0,4}limit\b|\b(?:usage|session|weekly|5-hour|spend) limit\b|\bquota (?:will reset|reached)\b"
                     r"|\bexhausted your (?:capacity|quota)\b", re.I)
NOT_LIMITED = re.compile(r'\(?\bnot your usage limit\b\)?', re.I)      # Claude Code's words for a short throttle of the server
JUST = 300            # a time of day at most this many seconds ago is the one that has just passed, not tomorrow's
FAR = 32 * 86400      # a time further off than this is not believed
SAME = 120            # two reset times this near are one ("in 3 h 12 min" said twice)
MONTHS = ('jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec')
DAYS = ('mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun')
LEAD = r'(?:\bresets?|\btry again)\s+(?:(?:at|on)\s+)?'
CLOCK = r'(?P<h>\d{1,2})(?::(?P<m>\d\d))?\s*(?P<ap>[ap])\.?m\b\.?'
AT = re.compile(LEAD + r'(?:(?P<mon>' + '|'.join(MONTHS) + r')[a-z]*\.?\s+(?P<d>\d{1,2})(?:st|nd|rd|th)?,?\s+(?:(?P<y>\d{4}),?\s+)?(?:at\s+)?'
                r'|(?P<wd>' + '|'.join(DAYS) + r')[a-z]*\.?,?\s+(?:at\s+)?)?' + CLOCK + r'(?:\s*\((?P<z>[^()\s]{1,64})\))?', re.I)
AFTER = re.compile(r'(?:\bresets?|\btry again)\s+(?:in|after)\s+~?\s*(?P<t>(?:\d+(?:\.\d+)?\s*(?:days?|d|hours?|hrs?|h|minutes?|mins?|m|seconds?|secs?|s)\b,?\s*'
                   r'|\d+(?:\.\d+)?[dhms](?=\d))+)', re.I)
PART = re.compile(r'(\d+(?:\.\d+)?)\s*([dhms])', re.I)
UNIT = {'d': 86400, 'h': 3600, 'm': 60, 's': 1}


def limited(text):
    """The CLI's words say that a usage limit of the account is used up (a short throttle of the server is none)."""
    return bool(LIMITED.search(NOT_LIMITED.sub('', text)))


def when(text, now, zone=None):
    """The reset time text gives -> (epoch seconds, whether it is a time of day with no day), or None: none there, or not
    one that can be told (an unknown zone, no such date, long past, too far). zone: a tzinfo for a text that names
    none; None: this computer's local time."""
    m = AFTER.search(text)
    if m:
        at = now + sum(float(n) * UNIT[u.lower()] for n, u in PART.findall(m['t']))
        return (at, False) if at - now <= FAR else None
    m = AT.search(text)
    if not m:
        return None
    try:
        tz = zoneinfo.ZoneInfo(m['z']) if m['z'] else zone
        here = datetime.datetime.fromtimestamp(now, tz)
        h = int(m['h'])
        if not 1 <= h <= 12:
            return None
        clock = datetime.time(h % 12 + (12 if m['ap'].lower() == 'p' else 0), int(m['m'] or 0))

        def at(day):
            return datetime.datetime.combine(day, clock, tz).timestamp()      # no tz: local time
        if m['mon']:
            month, day = MONTHS.index(m['mon'].lower()) + 1, int(m['d'])
            years = [int(m['y'])] if m['y'] else [here.year, here.year + 1]
            days = [datetime.date(y, month, day) for y in years]
        else:
            days = [here.date() + datetime.timedelta(n) for n in range(-1, 9)]
            if m['wd']:
                days = [d for d in days if d.weekday() == DAYS.index(m['wd'].lower())]
        t = next((t for t in map(at, days) if t >= now - JUST), None)
    except (ValueError, OverflowError, OSError, zoneinfo.ZoneInfoNotFoundError):
        return None
    return (t, not m['mon'] and not m['wd']) if t is not None and t - now <= FAR else None


def same(at, daily, old):
    """Is the reset time at (daily: a time of day only) the one at old? A time of day just used reads as tomorrow's."""
    if at is None or old is None:
        return at is old
    return abs(at - old) <= SAME or daily and abs(at - old - 86400) <= SAME


def by_itself(root):
    """X/eca/conf.json's "resume_at_reset" -> (True or False, what is wrong or None). No file, no key, or a wrong file: True."""
    path = os.path.join(root, 'eca', 'conf.json')
    try:
        conf = json.loads(ecaquiet.plain(path))
        v = conf.get('resume_at_reset', True) if isinstance(conf, dict) else None
        if not isinstance(v, bool):
            raise ValueError('resume_at_reset is neither true nor false' if isinstance(conf, dict) else 'not a JSON object')
        return v, None
    except FileNotFoundError:
        return True, None
    except (OSError, ValueError, RecursionError) as e:
        return True, f'{path}: {str(getattr(e, "strerror", None) or e)[:200]}; resume_at_reset is true'
