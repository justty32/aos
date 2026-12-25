# attention_host.py: the few things attention needs of the agent carrying it: its mailbox, its parked rounds, a request to another proc.
# Host is all of the agent attention touches (attention_plug makes one from the Agent): sending a letter from the
# mailbox, reading one without marking it, marking one read, a parked round's words (the human desk), answering or
# dropping that round. Kept apart so the queue itself knows nothing of agent.Agent.
import io
import json
import os

import aos_lib as L
import humandesk

UNSURE = 'unsure'      # in place of a letter's number: it may have arrived, so it is neither sent nor not sent


class Buf:
    def __init__(self):
        self.s, self.unsure = '', False      # unsure is set by mail send

    def write(self, s):
        self.s += s


class Host:
    """What Attention needs of the agent carrying it."""

    def __init__(self, agent):
        self.a, self.root = agent, agent.proc
        self.desk = os.path.join(self.root, 'human-desk')

    def stopping(self):
        return self.a.stopping

    def numbers(self):
        """-> (the last message number given out, the last letter number)."""
        with self.a.cv:
            return self.a.n, self.a.mail['next'] - 1

    def req(self, root, argv):
        return L.req_capture(root, argv, timeout=5)

    def mail_send(self, title, text, topic, extra=None, to=None, re=None):
        """-> (the letter's number, None), (None, why it was not sent) or (UNSURE, why it may or may not be there)."""
        argv = ['send', '--topic', topic, '-j'] + (['--re', str(re)] if re is not None else ['--to', to])
        body = dict(extra or {}, title=L.one_line(title, 200) or '-', text=text or '')
        buf = Buf()
        rc = self.a.h_mail(argv, io.BytesIO(json.dumps(body, ensure_ascii=False).encode()), buf)
        last = buf.s.strip().split('\n')[-1] if buf.s.strip() else ''
        return (int(last), None) if rc == 0 and last.isdigit() else (UNSURE if buf.unsure else None, buf.s)

    def mail_letter(self, n):
        row = self.a.mail_row(n)
        return dict(row['letter']) if row and row['dir'] == 'in' else None

    def mail_unread(self):
        return [r['n'] for r in self.a.mail_unread()]

    def mail_seen(self, n):
        with self.a.cv:
            row = self.a.mail_row(n)
            if row and row['dir'] == 'in':
                row['seen'] = True

    def mail_read(self, n):
        row = self.a.mail_row(n)
        return row is None or bool(row.get('seen'))

    def up(self):
        return self.a.up.is_set()

    def talk_rounds(self):
        """-> the id list of every round parked now."""
        with self.a.cv:
            return [list(g['ids']) for g in self.a.parked]

    def talk_waiting(self, ids):
        """-> those of ids the agent knows and has no answer for."""
        with self.a.cv:
            return [i for i in ids if i in self.a.known and i not in self.a.answers]

    def talk_round(self, ids):
        """-> the messages ids of a round: as the agent holds them while it is parked (a desk file keeps the name it got first,
        or has moved to done/), else from the desk (a round announced a moment before it is parked)."""
        with self.a.cv:
            g = next((g for g in self.a.parked if set(g['ids']) & set(ids)), None)
            if g is not None:
                return [{k: e[k] for k in ('text', 'from') if k in e} for e in (g['entries'].get(i) for i in ids) if e]
        key = '+'.join(ids)
        if not humandesk.is_key(key):      # an item kept from before "forward talk" checked them
            return []
        try:
            with open(os.path.join(self.desk, 'pending', key + '.json'), encoding='utf-8') as fh:
                return [r for r in json.load(fh).get('round') or [] if isinstance(r, dict)]
        except (OSError, ValueError):
            return []

    def talk_live(self, ids):
        """-> the ids of the round parked now that has one of ids, or None."""
        with self.a.cv:
            return next((list(g['ids']) for g in self.a.parked if set(g['ids']) & set(ids)), None)

    def talk_forget(self, ids):
        """Take away an answer left on the desk for this round."""
        for key in {'+'.join(ids), '+'.join(self.talk_live(ids) or ids)}:
            humandesk.forget(self.desk, key)

    def talk_answer(self, ids, text):
        live = self.talk_live(ids)
        key = '+'.join(live or ids)
        if not live and humandesk.answered(self.desk, key):      # a parked round can be answered, whatever done/ holds
            return humandesk.ANSWERED, f'round {key} is already answered'
        if not (any(humandesk.on_desk(self.desk, i) for i in live) if live else any(humandesk.pending(self.desk, i) for i in ids)):
            # the llm keeps another desk: it would never read this
            return 1, f'round {key} is not on the desk (looked in {os.path.join(self.desk, "pending")})'
        return humandesk.answer(self.desk, key, text, lambda first: self.a.ctl('retry', mid=first))

    def talk_cancel(self, ids):
        waiting = self.talk_waiting(ids)
        if not waiting:
            return 1, f'round {"+".join(ids)} has no message waiting (already answered or cancelled)'
        return humandesk.drop(self.desk, waiting, lambda mid: self.a.ctl('cancel', mid=mid))

    def talk_outcome(self, ids):
        """What the agent recorded of a spoken round: None while one of its messages is still without an outcome (parked,
        put back by retry, running), else 'answered' when an answer went out, or 'cancelled' (an id it no longer knows too)."""
        with self.a.cv:
            if any(i in self.a.known and i not in self.a.answers for i in ids):
                return None
            return 'answered' if any(self.a.answers.get(i, (1,))[0] == 0 for i in ids) else 'cancelled'
