# llmkline.py: the queue of the llm part and its buttons -- whose turn it is (the hold, the limit table), llm queue, drop, move_to, llm limit, and the points the notices hook onto.
# "Queue", "llm queue" in aos-spec/llm/kernel; "Call numbers", "llm queue lines", "drop", "move_to" in its branch queue;
# "llm limit", "When the llm kernel judges" in its impl (the table itself is llmklimit). A mixin of llmkpart.LLMPart
# (self.cv, self.table_lk, self.q, self.limits, self.limit, self.root, self.log, self.fail_text; held() and hold_words() are
# llmkhold's; choose, warn_new and hook_again llmkpick's). A queue entry: {n, state waiting|running|done, t, sent, model,
# models, hooked, hooking, ask, warned, frm, size, msgs, cancel, why, end}; "done" = its answer is in hand (a drop comes
# too late then); model: the one chosen (one the before_call hooks let through, but when a limit refused it at the
# head), models: the ones the head may choose among (llmkpick.fits), hooked: the ones the hooks let through, hooking:
# the one they are asked about now (the call stands aside meanwhile), ask: (preset, flags, stdin read) for them,
# warned: the warn lines said. The on_* methods and queue_words are empty here: the notices (llmknote) fill them; each
# is called once, in one place, outside self.cv, through hook_tell (what it raises is logged).
import re, threading, time

import aoslib as L
import proclib as P
from llmkbase import FROM_ROW, button_args
from llmklimit import HELP_ROWS as LIMIT_ROWS
import llmkwords as W

INT_RE = re.compile(r'^-?\d+$')
LIMIT_HELP = [LIMIT_ROWS[0], (LIMIT_ROWS[1][0] + ' [--from <name>]', LIMIT_ROWS[1][1], [FROM_ROW]), L.HELP_ROW]


def sending(x):
    """Being sent or just answered: it holds a place of the limit until it leaves the queue."""
    return x['state'] != 'waiting'


class LineMixin:
    """The queue and the buttons of the llm part (a mixin of llmkpart.LLMPart)."""
    table_n = table_told = 0        # the number of the last limit table reading made, of the last one told (tell_table)

    # ----- for the notices (llmknote) to fill; empty here -----
    def on_start(self):
        """The part is up (its list read, its hold known: self.hold, self.skipped)."""

    def on_stop(self):
        """The part ends (close: after the calls in flight are done, before the carrier's own wrap-up)."""

    def on_call_end(self, e, rc, how, text):
        """An admitted call ended. e: its entry (n, model, frm, ...); how: 'answered' (rc and text are the model's
        answer or L's line about it), 'hup', 'stopping', 'kill', 'drop', 'refused' (a limit, at the head), 'broken'."""

    def on_queue_change(self):
        """A call came into the queue, started being sent, left it, or was moved (queue_snapshot says how it is now)."""

    def on_hold(self, h, replaced):
        """llm hold: h = {"who", "since", "until" (None = until go), "reason"}, epoch seconds; replaced: it was held."""

    def on_release(self, h, by, how):
        """The hold h ended: how 'go' (by: the --from of go) or 'expired' (by: <X>/llm; at start too)."""

    def on_content_hook(self, event, name, record):
        """A hook was added with --content (prochook logged it already)."""

    def on_limits(self, ok):
        """The limit table was read at an admission or for the head of the queue: ok, or broken."""

    def on_ledger(self, ok):
        """A ledger line was written (ok) or could not be (the error goes on as before)."""

    def queue_words(self):
        """More words for llm queue's first line, before the hold ('' = none): the notices' "quiet until ..."."""
        return ''

    # ----- prochook's callbacks and the hooks' env -----
    def hook_added(self, event, name, record):
        if record.get('content'):
            self.hook_tell(self.on_content_hook, event, name, record)

    def hook_outcome(self, event, name, kind, record):
        """A hook ran (prochook): the notices may fill this."""

    def hook_env(self, event):
        """The env a hook runs in: the carrier's AOS_PROC_SELF, AOS_KERNEL, AOS_OBJ, AOS_OP taken out, as for a
        stand-alone L (they left its env at its start)."""
        return dict(self.base_env(), AOS_HOOK_EVENT=event)

    # ----- whose turn ("Queue" in aos-spec/llm/kernel) -----
    def running_count(self, model=None, who=None):
        """For llmklimit: the calls being sent now, of that model (None: any), from that --from name (None: anyone)."""
        with self.cv:
            return sum(1 for x in self.q if sending(x) and (model is None or x['model'] == model)
                       and (who is None or x['frm'] == who))

    def max_running(self):
        """-> (how many may be sent at once, the limit table read well); with no table (self.limit, True)."""
        return self.limits.queue_limit(self.limit) if self.limits is not None else (self.limit, True)

    def wait_turn(self, e, out):
        """The queue: no timeout. -> 'go', 'hup', 'stopping' or 'end' (dropped, or refused at the head: e['end']).
        Each time the head reads the limit table (judged on it, or kept out by a full queue first), the notices hear
        how it read (on_limits, as at the admission), once the cv is left: a head that keeps waiting tells a table read
        well again too. One that leaves without a new reading (hung up, stopping, dropped) tells nothing. The hooks are
        asked about a new model on a thread of their own (hook_again): stopping, a hang-up or a drop end it at once."""
        pause = False
        while True:
            got, read = self.wait_turn1(e, out, pause)
            if read is not None:
                self.tell_table(read)
            if got == 'hook':        # a model the before_call hooks have not seen: asked out of the cv
                threading.Thread(target=self.hook_again, args=(e, e['hooking']), daemon=True).start()
                pause = False
                continue
            if got is not None:
                return got
            pause = True

    def wait_turn1(self, e, out, pause):
        """One stretch under self.cv -> (got, None), or (got or None, a table reading to tell): None = back after it."""
        with self.cv:
            if pause:
                self.cv.wait(0.1)
            while True:
                if e['end'] is not None:
                    return 'end', None
                if self.is_stopping():
                    return 'stopping', None
                if P.hung_up(out):
                    return 'hup', None
                go = self.my_turn(e)
                if go:
                    e['state'], e['sent'] = 'running', time.time()
                read = e.pop('table', None)
                if go or e['end'] is not None:
                    return ('go' if go else 'end'), read
                if e.pop('rehook', False):
                    return 'hook', read
                if read is not None:
                    return None, read
                self.cv.wait(0.1)

    def table_read(self, v):
        """(under self.cv, right after a reading) v: the Verdict, or whether the table read well -> (its number, the
        table read well): the numbers say their order."""
        self.table_n += 1
        return self.table_n, (v if isinstance(v, bool) else v.action != 'broken')

    def tell_table(self, read):
        """(outside self.cv) One reading to the notices, unless a later one was told already (the order they were made)."""
        with self.table_lk:
            if read[0] <= self.table_told:
                return
            self.table_told = read[0]
            self.hook_tell(self.on_limits, read[1])

    def my_turn(self, e):
        """(under self.cv) May the waiting call e be sent now? Not while held; first waiting (in queue order: first come,
        unless moved; one the before_call hooks are being asked about stands aside); fewer sending than the limit; the
        head judged again on the limit table, its model chosen again among e["models"] (llmkpick.choose: "A preset
        with a list of models"; it waits on a row of its own, "who" "each", and so do all behind it: first come, first
        sent). Kept out by a full queue, the head still tells how the table read: a fixed table is heard while the queue
        stays full. Warn limits newly over are logged (warn_new), before a refusal too (as admit does); a model chosen
        that the before_call hooks have not seen is not sent nor waited for, nor its warns said, until they let it
        through: e stands aside (e["hooking"]; wait_turn has them asked), the calls behind may be judged and sent
        meanwhile, and then e is judged again where it stands."""
        if self.held() or next((x for x in self.q if x['state'] == 'waiting' and x['end'] is None
                                and x['hooking'] is None), None) is not e:
            return False
        most, ok = self.max_running()
        if sum(1 for x in self.q if sending(x)) >= most:
            if self.limits is not None:
                e['table'] = self.table_read(ok)        # told after the cv is left (wait_turn), as below
            return False
        if self.limits is None:
            return True
        v, m = self.choose(e['models'], e['frm'], e['size'])
        e['table'] = self.table_read(v)        # told after the cv is left (wait_turn)
        if v.action in ('refuse', 'broken'):
            e['model'], e['end'], e['why'] = m, (v.rc, self.fail_text(v.line)), v.action.replace('refuse', 'refused')
            self.warn_new(v, m, e['warned'])
            if v.action == 'refuse':
                self.log(f'refused call {e["n"]} at the head of the queue (from {W.clean(e["frm"])}, model {m}): {v.line}')
            return False
        if m not in e['hooked']:
            e['hooking'] = e['rehook'] = m
            self.cv.notify_all()        # the next waiting call may be the head now
            return False
        e['model'] = m
        self.warn_new(v, m, e['warned'])
        return v.action == 'pass'

    # ----- llm queue ("llm queue lines" in aos-spec/llm/kernel/queue) -----
    def queue_text(self):
        more = self.queue_words()
        lim = self.max_running()[0]
        now = time.time()
        with self.cv:
            run = [e for e in self.q if sending(e)]
            wait = [e for e in self.q if not sending(e)]
            head = [f'running {len(run)}/{lim:g} waiting {len(wait)}', more, self.hold_words(now)]
            s = '; '.join(x for x in head if x) + '\n'
            for e in run + wait:
                secs = int(now - (e['sent'] if sending(e) else e['t']))
                frm = ''.join('?' if c.isspace() else c for c in e['frm'])
                s += f'{e["n"]}\t{"waiting" if e["state"] == "waiting" else "running"}\t{secs}\t{e["model"]}\t{frm}\t{e["size"]}\t{e["msgs"]}\n'
        return s

    def queue_snapshot(self):
        """For the notices: {"waiting", "head" (seconds the first waiting call has waited, 0 when none), "running", "limit"}."""
        lim = self.max_running()[0]
        now = time.time()
        with self.cv:
            wait = [e for e in self.q if not sending(e)]
            return {'waiting': len(wait), 'head': now - wait[0]['t'] if wait else 0,
                    'running': sum(1 for e in self.q if sending(e)), 'limit': lim}

    # ----- drop, move_to ("drop", "move_to" in aos-spec/llm/kernel/queue) -----
    def call_number(self, w, what):
        if not (w.isascii() and w.isdigit() and int(w) >= 1):
            raise L.UsageError(f'llm {what}: <number> is a call\'s number in llm queue (1, 2, ...), not "{w}" (nothing done)')
        return int(w)

    def find_call(self, n, what, out):
        """(under self.cv) -> (the entry, None) or (None, the exit code after saying it is not there)."""
        e = next((x for x in self.q if x['n'] == n), None)
        if e is not None and e['end'] is None and e['why'] is None:
            return e, None
        why = (f'call {n} is ending already' if e is not None else
               f'there is no call {n} (the last number given is {self.n})' if n > self.n else
               f'call {n} is not in the queue any more (it ended)')
        return None, P.reply(out, 1, self.fail_text(f'{what}: {why}; nothing done'))

    def h_drop(self, argv, out):
        """llm drop <number> [<reason>...] [--from <name>]: a waiting call leaves the queue; one being sent is cut from
        its model. Its caller gets 5. One whose answer is in hand already is not dropped (exit 1)."""
        words, frm = button_args(argv, 'drop')
        if not words:
            raise L.UsageError('llm drop: give the call\'s number (from llm queue) (nothing done)')
        n = self.call_number(words[0], 'drop')
        reason = W.one_line(' '.join(words[1:]))
        who = W.who(frm, self.root)
        with self.cv:
            e, rc = self.find_call(n, 'drop', out)
            if e is None:
                return rc
            if e['state'] == 'done':
                return P.reply(out, 1, self.fail_text(f'drop: call {n} had just been answered; its answer stands; not dropped'))
            state = e['state']
            e['why'], e['end'] = 'drop', (5, self.fail_text(f'dropped by {who}' + (f': {reason}' if reason else '')))
            if state == 'running':
                e['cancel'].set()      # the model's side is cut ("drop" in aos-spec/llm/kernel/queue)
            self.cv.notify_all()
        self.log(f'drop by {who}: call {n} ({state}; from {W.clean(e["frm"])}, model {e["model"]}): {reason or "-"}')
        out.write(f'dropped call {n} ({"cut from its model" if state == "running" else "it was waiting"}); its caller gets 5\n')
        return 0

    def h_move_to(self, argv, out):
        """llm move_to <number> [<position>] [--from <name>]: among the waiting calls after the move, from 0; negative
        from the end (-1 last); out of range: the nearest end. A call being sent does not move."""
        words, frm = button_args(argv, 'move_to')
        if not 1 <= len(words) <= 2:
            raise L.UsageError('llm move_to: give <number> [<position>] (nothing done)')
        n = self.call_number(words[0], 'move_to')
        if len(words) > 1 and not INT_RE.match(words[1]):
            raise L.UsageError(f'llm move_to: <position> is a whole number (0 first, -1 last), not "{words[1]}" (nothing done)')
        pos = int(words[1]) if len(words) > 1 else 0
        with self.cv:
            e, rc = self.find_call(n, 'move_to', out)
            if e is None:
                return rc
            if e['state'] != 'waiting':
                return P.reply(out, 1, self.fail_text(f'move_to: call {n} is being sent; only waiting calls move; nothing done'))
            wait = [x for x in self.q if x['state'] == 'waiting']
            was = wait.index(e)
            wait.remove(e)
            p = max(0, min(len(wait), pos if pos >= 0 else len(wait) + 1 + pos))
            wait.insert(p, e)
            self.q[:] = [x for x in self.q if x['state'] != 'waiting'] + wait
            self.cv.notify_all()
        self.log(f'move_to by {W.who(frm, self.root)}: call {n} from {was} to {p} of {len(wait)} waiting')
        self.hook_tell(self.on_queue_change)
        out.write(f'call {n} is {p} of {len(wait)} waiting now (0 = first; it was {was})\n')
        return 0

    # ----- llm limit ("llm limit" in aos-spec/llm/kernel/impl) -----
    def h_limit(self, argv, out):
        if not argv:
            raise L.unknown_word('', LIMIT_HELP, 'llm limit')
        rc = L.help_at(argv, LIMIT_HELP, out, 'llm limit')
        if rc is not None:
            return rc
        if argv == ['ls']:
            out.write(self.limits.ls_text())
            return 0
        if argv[0] == 'set':
            words, frm = button_args(argv[1:], 'limit set')
            if len(words) != 2:
                raise L.UsageError('usage: llm limit set <number> <max> [--from <name>] (nothing done)')
            rc, text = self.limits.set_max(*words)
            if rc:
                return P.reply(out, rc, self.fail_text(text.strip()))
            self.log(f'limit set by {W.who(frm, self.root)}: {text.splitlines()[0]}')
            with self.cv:
                self.cv.notify_all()      # a higher max lets the waiting go now
            out.write(text)
            return 0
        if argv[0] == 'ls':
            raise L.UsageError('llm limit ls takes no arguments (nothing done)')
        raise L.unknown_word(argv[0], LIMIT_HELP, 'llm limit')
