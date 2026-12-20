# ecaclaudebase: what the claude extension's files share: names, the X/eca/claude paths, small file and process helpers.
import json
import os
import subprocess
import time

import aospath
import aosfile
from aosargs import UsageError
from aosfile import read_json      # others call C.read_json (through ecaclaude)

HOOK = aospath.prog('ecaclaudehook.py')
AOS = aospath.prog('aos')
NAME = 'claude'
KNOWN = ('memory', 'compact')      # "Items at the claude level" in main
COMPACT = 'compact'                # on unless taken off (compact.md "compact is on by default")
LEVEL = 'eca claude'
HOOK_EVENTS = ('SessionStart', 'Stop', 'StopFailure', 'PostCompact')    # hook.md details: the three events
PLUGIN = 'plugin'                  # X/eca/claude/plugin/: the skills handed over (skills.md details: --plugin-dir's shape)
PLUGIN_NAME = 'aos'                # a skill <name> is "aos:<name>" in the CLI (seen with 2.1.348)
PLUGIN_ENV = 'CLAUDE_CODE_PLUGIN_DIRS'     # the settings' env takes it like --plugin-dir (seen with 2.1.348)
EMIT_S = 10
_src = {}


class Blocked(UsageError):
    """The CLI must not be started (hook.md "The CLI's own tools are blocked with the CLI's hooks": hooks.json unreadable)."""


def cdir(root):
    d = os.path.join(root, 'eca', NAME)
    os.makedirs(d, exist_ok=True)
    return d


def path(root, name):
    return os.path.join(cdir(root), name)


def now():
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())


def warn(root, who, msg):
    """One English warning line in X/log ("Say so when it cannot be done" in main); only into a log that is there."""
    import aoslog
    aoslog.append_log(root, f'{now()} {who}: warning: {msg}\n')


def write_json(p, doc):
    aosfile.write_json(p, doc, indent=1)


def drop(p):
    try:
        os.remove(p)
    except OSError:
        pass


def emit(root, name, data):
    """aos req X agent emit <name> with the event JSON (hook.md: only notify; one that cannot be emitted is dropped)."""
    try:
        subprocess.run([AOS, 'req', root, 'agent', 'emit', name], input=json.dumps(data, ensure_ascii=False).encode(),
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=EMIT_S)
    except (OSError, subprocess.SubprocessError):
        pass


def source_of(root):
    """S, the agent's source folder (X src), asked once a process."""
    if root not in _src:
        try:
            p = subprocess.run([AOS, 'req', root, 'src'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.DEVNULL, timeout=EMIT_S)
            s = p.stdout.decode('utf-8', 'replace').strip() if p.returncode == 0 else ''
        except (OSError, subprocess.SubprocessError):
            s = ''
        _src[root] = s if s.startswith('/') and os.path.isdir(s) else ''
    return _src[root]
