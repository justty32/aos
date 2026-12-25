# llmkhold.py: llm hold and llm go -- the hold state (X/llm/hold.json, kept across restarts), its end by time, and its words in llm queue.
# "hold", "go", "The hold across a restart" in aos-spec/llm/kernel/queue; "hold.json" in its impl. A mixin of
# llmkpart.LLMPart (self.cv, self.dir, self.root, self.log, self.fail_text; my_turn asks held()). A hold stops sending
# onward only: what is in flight finishes, admission is not changed. who is the --from name as given; how it is shown
# (X itself or outside) is llmkwords.who. The notices hear of it through on_hold / on_release (llmkline).
import calendar, json, os, time

import aos_lib as L
from aos_time import UTC, utc_iso
import proclib as P
from llmkbase import button_args
from llmkquiet import BAD, parse_duration
import llmkwords as W

HOLD_FILE = 'hold.json'


def iso(t):
    return utc_iso(t)


def from_iso(s):
    """'2026-12-18T05:00:00Z' -> epoch seconds; ValueError when it is not one."""
    return float(calendar.timegm(time.strptime(s, UTC)))


class HoldMixin:
    """The hold of the llm part. self.hold: None (not held) or {"who", "since", "until" (None = until go), "reason"},
    times in epoch seconds; changed under self.cv; the file follows each change."""

    def hold_path(self):
        return os.path.join(self.dir, HOLD_FILE)

    def held(self):
        """(under self.cv) Is sending onward held now?"""
        return self.hold is not None

    def hold_load(self, now=None):
        """At each start of the part (open): X/llm/hold.json. Absent: not held. A hold whose time passed while L was
        down: released now, one log line. Still held: one log line "started while held". A file that cannot be read
        counts as held by nobody known (the line stays stopped until go), one log line."""
        now = time.time() if now is None else now
        self.hold = None
        try:
            with open(self.hold_path(), encoding='utf-8') as fh:
                d = json.load(fh)
            h = {'who': str(d['who']), 'since': from_iso(d['since']),
                 'until': None if d.get('until') is None else from_iso(d['until']), 'reason': W.one_line(d.get('reason', ''))}
        except FileNotFoundError:
            return
        except (OSError, ValueError, TypeError, KeyError, AttributeError) as e:
            try:
                since = os.stat(self.hold_path()).st_mtime
            except OSError:
                since = now
            self.hold = {'who': '-', 'since': since, 'until': None, 'reason': f'{HOLD_FILE} cannot be read'}
            self.log(f'started while held: {self.hold_path()} cannot be read ({type(e).__name__}); held until go')
            return
        if h['until'] is not None and h['until'] <= now:
            self.hold_drop_file()
            self.log(f'hold ended while down (until {iso(h["until"])}; held by {W.who_log(h["who"], self.root)} '
                     f'since {iso(h["since"])})')
            self.hook_tell(self.on_release, h, f'{self.root}/llm', 'expired')
            return
        self.hold = h
        self.log(f'started while held: by {W.who_log(h["who"], self.root)} since {iso(h["since"])}, until '
                 f'{iso(h["until"]) if h["until"] is not None else "go"}')

    def hold_save(self):
        h = self.hold
        P.write_file(self.hold_path(), json.dumps({'who': h['who'], 'since': iso(h['since']),
                                                   'until': None if h['until'] is None else iso(h['until']),
                                                   'reason': h['reason']}, ensure_ascii=False) + '\n')

    def hold_drop_file(self):
        try:
            os.unlink(self.hold_path())
        except FileNotFoundError:
            pass

    def hold_words(self, now=None):
        """The hold's part of llm queue's first line: '' when not held, else
        "held by <who> since <time> until <time>|go[: <reason>]"."""
        h = self.hold
        if h is None:
            return ''
        until = iso(h['until']) if h['until'] is not None else 'go'
        return (f'held by {W.who(h["who"], self.root)} since {iso(h["since"])} until {until}'
                + (f': {h["reason"]}' if h['reason'] else ''))

    def h_hold(self, argv, out):
        """llm hold [<duration>] [<reason>...] [--from <name>]. Held already: who, until and reason are replaced, since
        stays (the line has been stopped since then)."""
        words, frm = button_args(argv, 'hold')
        now = time.time()
        sec = parse_duration(words[0], now) if words else None
        if words and sec is None and words[0][:1].isdigit() and words[0].rstrip('smhd').replace('.', '', 1).isdigit():
            raise L.UsageError(f'llm hold: {BAD}: 90, 90s, 10m, 2h, 1d (nothing done)')
        reason = W.one_line(' '.join(words[1:] if sec is not None else words))
        with self.cv:
            old = self.hold
            self.hold = {'who': frm, 'since': old['since'] if old else now,
                         'until': now + sec if sec is not None else None, 'reason': reason}
            h = dict(self.hold)
            try:
                self.hold_save()
            except OSError as e:
                self.hold = old
                return P.reply(out, 1, self.fail_text(f'hold: cannot write {self.hold_path()} ({e.strerror or e}); nothing changed'))
            self.cv.notify_all()
        until = iso(h['until']) if h['until'] is not None else 'go'
        def was(by):
            return f' (it was held already, since {iso(h["since"])} by {by(old["who"], self.root)}: who, until and reason replaced)' if old else ''
        self.log(f'hold by {W.who_log(frm, self.root)} until {until}: {reason or "-"}{was(W.who_log)}')
        self.hook_tell(self.on_hold, h, bool(old))
        out.write(f'held until {until}: calls in flight finish, waiting and new calls wait{was(W.who)}\n')
        return 0

    def h_go(self, argv, out):
        """llm go [--from <name>]. Not held: says so, exit 0, nothing done (as ext add of what is carried already)."""
        words, frm = button_args(argv, 'go')
        if words:
            raise L.UsageError(f'llm go takes only --from <name> (nothing done)')
        with self.cv:
            h = self.hold
            if h is None:
                out.write('not held; nothing done\n')
                return 0
            try:
                self.hold_drop_file()
            except OSError as e:
                return P.reply(out, 1, self.fail_text(f'go: cannot remove {self.hold_path()} ({e.strerror or e}); still held'))
            self.hold = None
            self.cv.notify_all()
        self.log(f'go by {W.who_log(frm, self.root)} (held by {W.who_log(h["who"], self.root)} since {iso(h["since"])})')
        self.hook_tell(self.on_release, h, frm, 'go')
        out.write(f'released (held since {iso(h["since"])} by {W.who(h["who"], self.root)}); the waiting calls are sent in order\n')
        return 0

    def hold_tick(self, now):
        """A timed hold ends at its time: released, one log line ("L's own act": by <X>/llm)."""
        with self.cv:
            h = self.hold
            if h is None or h['until'] is None or now < h['until']:
                return
            try:
                self.hold_drop_file()
            except OSError as e:
                self.log(f'hold ended by its time, but {self.hold_path()} cannot be removed ({e.strerror or e})')
            self.hold = None
            self.cv.notify_all()
        self.log(f'hold ended by its time (until {iso(h["until"])}; held by {W.who_log(h["who"], self.root)} since {iso(h["since"])})')
        self.hook_tell(self.on_release, h, f'{self.root}/llm', 'expired')
