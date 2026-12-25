# llmkpick.py: which model a call goes to and whether it is let in -- the models it can go to, the limit table on them (admit; llmkline.my_turn at the head), and the reply's "model".
# "When the llm kernel judges" and "A preset with a list of models" in aos-spec/llm/kernel/impl. A mixin of
# llmkpart.LLMPart (self.cv, self.limits, self.log, self.fail_text, self.is_stopping; check_flags is
# llmkconf's, openai_msgs llmksend's, table_read and tell_table llmkline's, gate prochook's). A call's model is chosen
# where it is judged, under one hold of self.cv: the verdict that chose it is the one that lets it in or not. A model
# chosen again at the head that the before_call hooks have not seen goes to them first (hook_again, on a thread of its
# own, the call standing aside meanwhile).
import json, threading, time

import proclib as P
from llmkbase import Bad
import llmkwords as W


class PickMixin:
    """Choosing a call's model, admitting it, the reply's "model" (a mixin of llmkpart.LLMPart)."""

    def fits(self, recs, merged, req, share=None):
        """(outside self.cv) The listed models the call can go to (recs: {model: its record as the call came in}, in
        order) -> ({model: its messages (openai_msgs)}, {model: why not}). Why not: a flag of the call it does not take, a picture when it takes none, a picture that cannot go to
        it. The messages are made once for each kind of model (asked by L itself or not, taking pictures or not). share: openai_msgs's."""
        ok, no, made = {}, {}, {}
        for name, m in recs.items():
            try:
                self.check_flags(m, merged)
                pics = 'image' in m['media']
                if not pics:       # only "history" is looked at: a round's pictures are in it too
                    for n, e in enumerate(req.get('history') or [], 1):
                        if isinstance(e, dict) and e.get('media'):
                            raise Bad(f'model "{name}" does not accept images (history message {n})')
                kind = (bool(m['openai']), pics)
                if kind not in made:
                    made[kind] = self.openai_msgs(m, req, share)
                ok[name] = made[kind]
            except Bad as e:
                no[name] = str(e)
        return ok, no

    def choose(self, models, frm, size):
        """(under self.cv) The limit table on the call's models in order -> (Verdict, the model): the first one not
        refused (one it would only wait for is taken, and the call waits); all refused: the first's refusal; a broken
        table: broken. One model: that one judged, as for any call. All are judged on one reading of the table at one
        time (Limits.snapshot): a table swapped between two of them counts for none; each choosing reads it anew."""
        rows, now, first = self.limits.snapshot(), time.time(), None
        for m in models:
            v = self.limits.judge(m, frm, size, now, rows)
            if v.action != 'refuse':
                return v, m
            first = first or (v, m)
        return first

    def admit(self, row, models, merged, raw, req, why, out):
        """The one place a call that is not wrong is let in or turned away, in this order: stopping ("When the llm kernel
        stops": 1), the limit table ("When the llm kernel judges" in aos-spec/llm/kernel/impl: refused 5, broken 1), the
        model chosen taking the call (Bad: 2, not booked), the before_call hooks ("Blocked" in aos-spec/llm/kernel/hook:
        5; a --content hook gets req too; asked aside, door_hooks: stopping meanwhile is 1, the caller hanging up rc
        None). -> None (into the queue) or (rc, text): not queued, one ledger line with that rc (None: the caller left,
        nothing to answer). row: from, preset, model, size (stdin bytes); row["model"] becomes the one chosen (choose;
        with no table the first). models: the call's, in order; why: fits()'s why-nots; merged: its flags; raw: its
        stdin; req: it read as JSON; out: the caller. The reading is told (tell_table) before anything can raise. Its
        warn lines (warn_new) go to the log before a refusal, and otherwise once the hooks let the call through: none
        for a call they block. A hold does not change any of this."""
        if self.is_stopping():
            return 1, self.fail_text('stopping')
        seen, v = row.setdefault('warned', set()), None
        if self.limits is not None:
            with self.cv:       # numbered as it is made, as the head's are (llmkline.tell_table)
                v, row['model'] = self.choose(models, row['from'], row['size'])
                read = self.table_read(v)
            self.tell_table(read)
            if v.action in ('refuse', 'broken'):
                self.warn_new(v, row['model'], seen)
            if v.action == 'refuse':      # "Blocked by a limit" in aos-spec/impl/std/limit: one log line each
                self.log(f'refused a call from {W.clean(row["from"])} (model {row["model"]}): {v.line}')
            if v.action in ('refuse', 'broken'):
                return v.rc, self.fail_text(v.line)
        if row['model'] in why:       # the one chosen does not take the call: it is wrong (2)
            raise Bad(why[row['model']])
        blocked = self.door_hooks({'llm': self.root, 'from': row['from'], 'preset': row['preset'],
                                   'model': row['model'], 'args': merged}, req, out)
        if blocked == 'stopping':
            return 1, self.fail_text('stopping')
        if blocked == 'hup':
            return None, ''
        if blocked:
            return 5, self.fail_text(f'blocked by before_call hook {blocked[0]}: {blocked[1]}')
        if v is not None:
            self.warn_new(v, row['model'], seen)
        return None

    def ask_hooks(self, data, req, what, cancel=None, hooks=None):
        """(out of self.cv) The before_call hooks asked about data -> None (let through) or (name, reason). What fails in
        asking them is logged by its type only (its words may hold the event, the conversation too) and blocks. cancel
        (a threading.Event): set, the hook running is ended and no other is started; hooks: the ones read (prochook.gate)."""
        try:
            return self.gate('before_call', data, more={'content': req}, cancel=cancel, hooks=hooks)
        except Exception as x:      # not to be
            self.log(f'before_call hooks could not be asked about {what} ({type(x).__name__}); not sent to it')
            return '-', 'the before_call hooks could not be asked'

    def door_hooks(self, data, req, out):
        """The before_call hooks asked as a call comes in, on a thread of their own, the caller waiting meanwhile ("before_call"
        in aos-spec/llm/kernel/hook): -> 'stopping' or 'hup' the moment L stops or the caller hangs up, else what they
        said. Stopping and the hang-up are looked at before what they said, at every wake: a caller gone before a quick
        block is 'hup' (nothing to answer), not 5. On a hang-up the hook running is ended (cancel: no outcome told); on
        stopping it is one of self.children, wait_done ends it with the rest. With no blockable before_call hook there is
        nothing to wait for: asked here (the notify ones only queued), no thread. The hooks are read once: the ones that
        decided that are the ones asked (one added meanwhile is not, so no blockable one runs on the caller's thread)."""
        box, cancel = [], threading.Event()
        what = f'a call from {W.clean(data["from"])}, model {data["model"]}'
        with self.cv:
            hs = [(n, dict(h)) for n, h in self.hooks.get('before_call', {}).items()]
        if not any(h.get('blockable') for _, h in hs):
            box.append(self.ask_hooks(data, req, what, hooks=hs))
        else:
            def ask():
                r = self.ask_hooks(data, req, what, cancel, hs)
                with self.cv:
                    box.append(r)
                    self.cv.notify_all()
            threading.Thread(target=ask, daemon=True).start()
        with self.cv:
            while True:
                if self.is_stopping():
                    return 'stopping'
                if P.hung_up(out):
                    cancel.set()
                    return 'hup'
                if box:
                    return box[0]
                self.cv.wait(0.1)

    def warn_new(self, v, model, seen):
        """The warn limits v is over, one log line each ("warn" in aos-spec/impl/std/limit), but those said already for
        this call and model (seen: kept with the call, its (model, limit) pairs): a head judged again and again while
        it waits says a limit once, and one newly over, or over for a model chosen anew, when it is."""
        for k, w in v.warns.items():
            if (model, k) not in seen:
                seen.add((model, k))
                self.log(w)

    def hook_again(self, e, m):
        """(on a thread of its own, out of self.cv) The head chose m for e, a model the before_call hooks have not seen
        (e["hooked"]: the ones they let through): they are asked about it, as at the door ("A preset with a list of
        models"), while e stands aside (e["hooking"]: llmkline.my_turn passes over it) and the calls behind it may be
        judged and sent. Let through: m joins e["hooked"]; blocked: m leaves e["models"]. Either way e is judged again
        where it stands. The list never runs out: the model chosen at the door stays in it, let through already. A call
        that ended meanwhile (dropped, hung up, L stopping) left without waiting for this: what the hooks say is not
        kept. The hook's process is one of self.children: wait_done ends it with the rest. The notices hear that e is
        back in its place (on_queue_change)."""
        preset, merged, req = e['ask']
        blocked = self.ask_hooks({'llm': self.root, 'from': e['frm'], 'preset': preset, 'model': m, 'args': merged},
                                 req, f'call {e["n"]}, model {m}')     # failing to ask: m blocked, not stood aside for ever
        with self.cv:
            if (e['hooking'] != m or e['end'] is not None or e['why'] is not None or e not in self.q
                    or self.is_stopping()):
                return
            if blocked is None:
                e['hooked'].add(m)
            else:
                e['models'] = [x for x in e['models'] if x != m]
            e['hooking'] = None
            self.cv.notify_all()
        self.hook_tell(self.on_queue_change)

    @staticmethod
    def answer_text(text, model=None):
        """The text an answer is written as, ending in a newline (none when empty). model: the call went through a preset
        with a list of models, and a reply that is a JSON object gets "model", the name of the one used ("A preset with
        a list of models"), put in before its last "}": the reply is read only to see that it is one, never written
        again, so it stays as the model's side sent it (its keys masked, llmksend.redact). A reply with "model" already
        keeps its own (for example another llm kernel behind, naming the one it used); one that is not an object, or is
        too deeply nested to be read, stays as it is."""
        if model is not None:
            try:
                d = json.loads(text)
            except (ValueError, RecursionError):      # too deep to read: stays as it is
                d = None
            if isinstance(d, dict) and 'model' not in d:
                body = text.rstrip()        # an object: "}" last but for JSON blanks
                text = (body[:-1].rstrip() + (', ' if d else '') + '"model": ' + json.dumps(model) + '}'
                        + text[len(body):])
        return text if not text or text.endswith('\n') else text + '\n'
