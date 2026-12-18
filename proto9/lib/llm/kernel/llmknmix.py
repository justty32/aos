# llmknmix.py: the notices wired into the llm part -- builds its llmknote.Notifier and fills the points llmkline leaves empty (on_start ... queue_words), prochook's hook callbacks, and "llm quiet".
# aos-spec/llm/kernel/impl/notify. A mixin of llmkpart.LLMPart, put before LineMixin (self.host, self.dir,
# self.root, self.log, self.hold, self.skipped, self.max_running; queue_snapshot is here). Each point is called outside self.cv through
# hook_tell. What reaches the notices is the envelope only: outcomes and classes (llmksend puts them on the queue
# entry), counts, names, times; never the content of a call or the words an upstream sent.
import time

from llmkbase import button_args
from llmkline import sending
from llmknote import Notifier

CUT = ('hup', 'stopping', 'kill', 'drop')     # how a call ended without the model's answer: not counted
HOOK = {'ok': 'passed', 'blocked': 'blocked', 'crashed': 'crashed', 'timeout': 'timeout', 'missing': 'missing'}


def outcome(e, rc, how):
    """An admitted call's end -> (outcome, class) for Notifier.call_ended, or None (nothing to count: refused by a
    limit, a broken limit table). outcome: ok (the model's side answered: 0, 3, 5, and 2 a wrong call), unreachable,
    timeout, failed (class too fast, HTTP <status>, other), cut."""
    if how in CUT:
        return 'cut', None
    if how != 'answered':
        return None
    if rc in (0, 2, 3, 5):
        return 'ok', None
    o = e.get('outcome')
    if o in ('unreachable', 'timeout'):
        return o, None
    return 'failed', e.get('cls') or 'other'


class NoteMixin:
    """The notices of the llm part (a mixin of llmkpart.LLMPart, before LineMixin)."""

    def note(self):
        """The part's Notifier, made the first time it is asked for (its thread starts at on_start)."""
        n = getattr(self, 'notifier', None)
        if n is None:
            n = self.notifier = Notifier(self.dir, self.root, self.host, self.log, snapshot=self.queue_snapshot)
        return n

    # ----- llmkline's points -----
    def on_start(self):
        n = self.note()
        n.started(skipped=getattr(self, 'skipped', ()) or (), hold=getattr(self, 'hold', None))
        if n.th is None:
            n.start()

    def on_stop(self):
        """Before the carrier's own wrap-up: the last tick says or keeps (outbox.json) what is waiting."""
        n = getattr(self, 'notifier', None)
        if n is not None:
            n.stop()

    def on_call_end(self, e, rc, how, text):
        got = outcome(e, rc, how)
        if got is not None:
            self.note().call_ended(e.get('model') or '-', got[0], got[1], e.get('n'))

    def on_hold(self, h, replaced):
        self.note().hold_pressed(h, replaced)

    def on_release(self, h, by, how):
        self.note().hold_released(by, how)

    def on_content_hook(self, event, name, record):
        self.note().content_hook('-', name, event, record.get('target') or '-')     # hook add takes no --from

    def on_limits(self, ok):
        self.note().limits(ok)

    def on_ledger(self, ok):
        self.note().ledger(ok)

    def queue_words(self):
        n = getattr(self, 'notifier', None)
        return n.queue_words() if n is not None else ''

    # ----- prochook's callbacks (llmkline's hook_added stays: it calls on_content_hook) -----
    def hook_outcome(self, event, name, kind, record):
        if kind in HOOK:
            self.note().hook(name, HOOK[kind], blockable=bool(record.get('blockable')))

    def hook_removed(self, event, name, record):
        self.note().hook(name, 'removed')

    # ----- llm quiet -----
    def h_quiet(self, argv, out):
        """llm quiet [<duration>] [reason...] [--from <name>] | llm quiet off [--from <name>]."""
        words, frm = button_args(argv, 'quiet')
        return self.note().quiet_call(words, frm, out)

    def queue_snapshot(self):
        """For the notices: {"waiting", "head" (seconds the head, the first waiting call not standing aside, has waited;
        0 when none), "running", "limit"}."""
        lim = self.max_running()[0]
        now = time.time()
        with self.cv:
            wait = [e for e in self.q if not sending(e)]
            head = next((e for e in wait if e['hooking'] is None), None)
            return {'waiting': len(wait), 'head': now - head['t'] if head else 0,
                    'running': sum(1 for e in self.q if sending(e)), 'limit': lim}
