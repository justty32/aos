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

    def talk_round(self, ids):
        try:
            with open(os.path.join(self.desk, 'pending', '+'.join(ids) + '.json'), encoding='utf-8') as fh:
                return [r for r in json.load(fh).get('round') or [] if isinstance(r, dict)]
        except (OSError, ValueError):
            return []

    def talk_answer(self, ids, text):
        with self.a.cv:
            live = next((list(g['ids']) for g in self.a.parked if set(g['ids']) & set(ids)), None)
        key = '+'.join(live or ids)
        if not live and humandesk.answered(self.desk, key):      # a parked round can be answered, whatever done/ holds
            return humandesk.ANSWERED, f'round {key} is already answered'
        if not (any(humandesk.on_desk(self.desk, i) for i in live) if live else any(humandesk.pending(self.desk, i) for i in ids)):
            # the llm keeps another desk: it would never read this
            return 1, f'round {key} is not on the desk (looked in {os.path.join(self.desk, "pending")})'
        return humandesk.answer(self.desk, key, text, lambda first: self.a.ctl('retry', mid=first))

    def talk_cancel(self, ids):
        return self.a.ctl('cancel', mid=ids[0])

    def parked_ids(self):
        with self.a.cv:
            return {i for g in self.a.parked for i in g['ids']}
