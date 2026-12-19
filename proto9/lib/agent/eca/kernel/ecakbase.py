# ecakbase.py: what the eca kernel's modules and eca-run share -- names, exit codes, timings, the word rules and say().
# The eca kernel K ("What the eca kernel is" and "take" in aos-spec/agent/eca/kernel): one slot is
# one open "take" request; K never starts, signals or kills a CLI. Exit codes of K's words: "eca-kernel exit codes" in
# aos-spec/agent/eca/kernel; those of eca-run: 75 and 125 in "eca-run exit codes" in aos-spec/agent/eca/kernel/impl/run.
import re, time

from aosargs import UsageError

DOMAIN = 'eca-kernel'          # the domain word: K/eca-kernel/, "K eca-kernel ..."
ENV = 'AOS_ECA_KERNEL'         # K's root, for eca-run
OK, NOT_NOW, BAD, BLOCKED = 0, 1, 2, 5      # K's words: done; not now; a bad call; blocked by a limit or dropped
RUN_NOT_NOW, RUN_FAILED = 75, 125           # eca-run's own: K said not now; K unreachable, blocked, dropped, or itself
CANNOT_RUN, NOT_FOUND = 126, 127            # eca-run: the command cannot be run / is not there (as a shell says)
TICK = 1.0                     # ours: seconds between two looks at the orphans and at stopping
READ_EVERY = 10.0              # seconds between two readings of the scopes ("Measuring" in aos-spec/agent/eca/kernel/impl)
STOP_WAIT = 3.0                # ours: at ctl stop, how long K waits for the take handlers to close their connections
FROM_MAX = 256                 # --from: at most so many characters, as the llm kernel's
CLI_RE = re.compile(r'^[a-z0-9][a-z0-9-]{0,63}$')      # <cli>: one lowercase word of letters, digits and "-"
HOWS = ('turn', 'screen')      # --how: a turn off screen (the default), or a screen
INT_RE = re.compile(r'^-?\d+$')
SLOT_RE = re.compile(r'^slot ([1-9]\d*) ([0-9a-f]{16})$')      # the line take and adopt answer when the slot is theirs


def say(out, rc, text):
    """A reply: text (a newline added) on stdout, rc as the exit code. K's refusals start "eca kernel <K>: " already, so
    no "error: " goes in front (proclib.reply adds one to any text but the llm kernel's)."""
    if text:
        out.write(text if text.endswith('\n') else text + '\n')
    return rc


def iso(t):
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t))


def utc_day(t):
    return time.strftime('%Y-%m-%d', time.gmtime(t))


def clean(s):
    """A name as one field of a queue row or a log line: white space becomes "?"."""
    return ''.join('?' if c.isspace() else c for c in s)


def from_ok(x):
    """Whether x can ride as --from: 1 to FROM_MAX characters, no white space (else the caller gives no --from; K shows "-")."""
    return bool(x) and len(x) <= FROM_MAX and not any(c.isspace() for c in x)


def parse(argv, what, flags):
    """The words of take, adopt and the buttons. flags: {"--x": True when it takes a value}; a flag may come anywhere,
    as --x <v> or --x=<v>; "-1" and the like are words; after "--" all are words. -> (words, {flag: value or True}).
    Raises UsageError (exit 2) for an unknown flag, a missing value, or a --from that is not a name."""
    words, got, i = [], {}, 0
    while i < len(argv):
        a = argv[i]
        if a == '--':
            words += argv[i + 1:]
            break
        name = a.split('=', 1)[0]
        if a.startswith('-') and not INT_RE.match(a):
            if name not in flags:
                raise UsageError(f'{DOMAIN} {what}: unknown flag "{a}" (nothing done)')
            if not flags[name]:
                got[name] = True
                i += 1
                continue
            if '=' not in a and i + 1 >= len(argv):
                raise UsageError(f'{DOMAIN} {what}: {name} needs a value (nothing done)')
            got[name] = a.split('=', 1)[1] if '=' in a else argv[i + 1]
            i += 1 if '=' in a else 2
            continue
        words.append(a)
        i += 1
    frm = got.get('--from', '-')
    if not from_ok(frm):
        raise UsageError(f'{DOMAIN} {what}: --from is a name of 1 to {FROM_MAX} characters, no blanks (nothing done)')
    got['--from'] = frm
    return words, got


def number(w, what):
    """A slot number word (1, 2, ...) -> int; else UsageError (exit 2)."""
    if not (w.isascii() and w.isdigit() and int(w) >= 1):
        raise UsageError(f'{DOMAIN} {what}: <number> is a slot\'s number in queue (1, 2, ...), not "{w}" (nothing done)')
    return int(w)
