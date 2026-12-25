# aos_use.py: kernel.use/v1 -- the name of the format and of its meta.json key, one snapshot line, the words "readings" takes.
import json
from datetime import datetime, timezone

from aos_args import UsageError

FORMAT = 'kernel.use/v1'
KEY = 'interfaces'      # in X/meta.json: the live formats X's root answers
USAGE = f'readings {FORMAT} [-t <seconds>]'


def line(epoch, kernel, who, what, *apart, **value):
    """One snapshot as a JSON line. apart: what else tells two lines of one kernel, who and what apart."""
    at = datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')
    return json.dumps({'format': FORMAT, 'series': json.dumps([kernel, who, what, *apart]), 'epoch': epoch, 'at': at,
                       'value': {'kernel': kernel, 'who': who, 'what': what, **value}}, ensure_ascii=False) + '\n'


def timeout(argv):
    """The words after "readings" -> the seconds of -t (1 without it), or UsageError naming what is offered."""
    t = 1.0
    if len(argv) == 3 and argv[1] == '-t':
        try:
            t = float(argv[2])
        except ValueError:
            t = -1.0
    if argv[:1] != [FORMAT] or len(argv) not in (1, 3) or (len(argv) == 3 and argv[1] != '-t') or not 0 <= t <= 60:
        raise UsageError(f'readings: usage: {USAGE}')
    return t
