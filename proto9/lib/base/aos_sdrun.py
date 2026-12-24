# aos_sdrun.py: the systemd-run words that keep "$" in a command's arguments from being expanded.
import re
import subprocess

SINCE = 254          # man systemd-run: --expand-environment= "Added in version 254"; before it a scope never expands
WAIT = 10            # seconds "systemd-run --version" may take
_asked = {}          # systemd-run path -> its words; a process asks each once it has had an answer


def no_expand(sd):
    """The words to give the systemd-run at sd: ['--expand-environment=no'] when it has that option, else [] (also
    when its version cannot be asked: an older one fails on an unknown option)."""
    if sd not in _asked:
        try:
            r = subprocess.run([sd, '--version'], stdin=subprocess.DEVNULL, capture_output=True, timeout=WAIT)
            m = re.match(rb'systemd (\d+)\b', r.stdout) if r.returncode == 0 else None
        except (OSError, subprocess.TimeoutExpired):
            m = None
        if not m:      # no answer: not remembered, asked again at the next start
            return []
        _asked[sd] = ['--expand-environment=no'] if int(m.group(1)) >= SINCE else []
    return _asked[sd]
