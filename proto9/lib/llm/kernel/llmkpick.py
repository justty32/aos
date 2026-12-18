# llmkpick.py: which model a call goes to and whether it is let in -- the models a call can go to, the limit table on them (as the call comes in: admit; at the head of the queue: llmkline.my_turn), and the reply's "model".
# "When the llm kernel judges" and "A preset with a list of models" in aos-spec/llm/kernel/impl. A mixin of
# llmkpart.LLMPart (self.cv, self.limits, self.models, self.log, self.fail_text, self.is_stopping; check_flags is
# llmkconf's, openai_msgs llmksend's, table_read and tell_table llmkline's, gate prochook's). A call's model is chosen
# where it is judged, under one hold of self.cv: the verdict that chose it is the one that lets it in or not. A model
# chosen again at the head that the before_call hooks have not seen goes to them first (hook_again, outside self.cv).
import json, time

from llmkbase import Bad
import llmkwords as W


class PickMixin:
    """Choosing a call's model, admitting it, the reply's "model" (a mixin of llmkpart.LLMPart)."""

    def fits(self, models, merged, req):
        """(outside self.cv) The listed models the call can go to -> ({model: its messages (openai_msgs)}, {model: why
        not}). Why not: a flag of the call it does not take, a picture when it takes none, a picture that cannot go to
        it. The messages are made once for each kind of model (asked by L itself or not, taking pictures or not)."""
        ok, no, made = {}, {}, {}
        for name in models:
            m = self.models[name]
            try:
                self.check_flags(name, merged)
                pics = 'image' in m['media']
                if not pics:       # only "history" is looked at: a round's pictures are in it too
                    for n, e in enumerate(req.get('history') or [], 1):
                        if isinstance(e, dict) and e.get('media'):
                            raise Bad(f'model "{name}" does not accept images (history message {n})')
                kind = (bool(m['openai']), pics)
                if kind not in made:
                    made[kind] = self.openai_msgs(m, req)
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

    def admit(self, row, models, merged, raw, req, why):
        """The one place a call that is not wrong is let in or turned away, in this order: stopping ("When the llm kernel
        stops": 1), the limit table ("When the llm kernel judges" in aos-spec/llm/kernel/impl: refused 5, broken 1), the
        model chosen taking the call (Bad: 2, not booked), the before_call hooks ("Blocked" in aos-spec/llm/kernel/hook:
        5; a --content hook gets req too). -> None (into the queue) or (rc, text): not queued, one ledger line with that
        rc. row: from, preset, model, size (stdin bytes); row["model"] becomes the one chosen (choose; with no table the
        first). models: the call's, in order; why: fits()'s why-nots; merged: its flags; raw: its stdin; req: it read as
        JSON. The reading is told (tell_table) before anything can raise. A hold does not change any of this."""
        if self.is_stopping():
            return 1, self.fail_text('stopping')
        if self.limits is not None:
            with self.cv:       # numbered as it is made, as the head's are (llmkline.tell_table)
                v, row['model'] = self.choose(models, row['from'], row['size'])
                read = self.table_read(v)
            self.warn_new(v, row['model'], row.setdefault('warned', set()))
            self.tell_table(read)
            if v.action == 'refuse':      # "Blocked by a limit" in aos-spec/impl/std/limit: one log line each
                self.log(f'refused a call from {W.clean(row["from"])} (model {row["model"]}): {v.line}')
            if v.action in ('refuse', 'broken'):
                return v.rc, self.fail_text(v.line)
        if row['model'] in why:       # the one chosen does not take the call: it is wrong (2)
            raise Bad(why[row['model']])
        blocked = self.gate('before_call', {'llm': self.root, 'from': row['from'], 'preset': row['preset'],
                                            'model': row['model'], 'args': merged}, more={'content': req})
        if blocked:
            return 5, self.fail_text(f'blocked by before_call hook {blocked[0]}: {blocked[1]}')
        return None

    def warn_new(self, v, model, seen):
        """The warn limits v is over, one log line each ("warn" in aos-spec/impl/std/limit), but those said already for
        this call and model (seen: kept with the call, its (model, limit) pairs): a head judged again and again while
        it waits says a limit once, and one newly over, or over for a model chosen anew, when it is."""
        for k, w in v.warns.items():
            if (model, k) not in seen:
                seen.add((model, k))
                self.log(w)

    def hook_again(self, e):
        """(outside self.cv; e is the head of the queue, its thread's own) The head chose e["model"], which the
        before_call hooks have not seen (e["hooked"]: the ones they let through): they are asked for it, as at the
        door ("A preset with a list of models"). Let through: e goes on (judged again, then sent). Blocked: that model
        leaves e["models"] and the head chooses again among the rest; none left: 5, the block's words."""
        with self.cv:
            m = e['model']
        preset, merged, req = e['ask']
        blocked = self.gate('before_call', {'llm': self.root, 'from': e['frm'], 'preset': preset, 'model': m,
                                            'args': merged}, more={'content': req})
        with self.cv:
            if blocked is None:
                e['hooked'].add(m)
            else:
                e['models'] = [x for x in e['models'] if x != m]
                if not e['models'] and e['end'] is None:
                    e['end'], e['why'] = (5, self.fail_text(f'blocked by before_call hook {blocked[0]}: {blocked[1]}')), 'refused'
            self.cv.notify_all()

    @staticmethod
    def answer_text(text, model=None):
        """The text an answer is written as, ending in a newline (none when empty). model: the call went through a preset
        with a list of models, and a reply that is a JSON object gets "model", the name of the one used ("A preset with
        a list of models"), put in before its last "}": the reply is read only to see that it is one, never written
        again, so it stays as the model's side sent it (its keys masked, llmksend.redact). A reply with "model" already
        keeps its own (for example another llm kernel behind, naming the one it used); one that is not an object stays
        as it is."""
        if model is not None:
            try:
                d = json.loads(text)
            except ValueError:
                d = None
            if isinstance(d, dict) and 'model' not in d:
                body = text.rstrip()        # an object: "}" last but for JSON blanks
                text = (body[:-1].rstrip() + (', ' if d else '') + '"model": ' + json.dumps(model) + '}'
                        + text[len(body):])
        return text if not text or text.endswith('\n') else text + '\n'
