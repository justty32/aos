# agentmail.py: the agent's side of mail (aos-spec/agent/mail): MailMixin, a mixin of agent.Agent -- put, send, ls, show, rm.
# Also the mailbox kept in save.json and the new_mail event (taking in the spool and the mail door: maildoor.py); the
# letter check and the spool it shares with X/agent/mail/.exec are in mailspool.py.
import json, re

import aos_json
import aos_lib as L
import aos_time
from mailput import deliver, root_why
from mailspool import (MAIL_MAX, check_letter, field, field_key, letter_bytes, plain, shown_root, title_ctl_why, too_big_why,
                       topic_shown, topic_why)

SHOWN_HEADS = ('id', 'from', 'to', 'at', 'title', 'topic', 're', 'reply_to', 're letter', 'at local', 'n', 'dir', 'text')      # a line of show's header
PAINTS = re.compile(r'\r(?!\n)|[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]')      # control characters but TAB, newline, the CR of CRLF


def one_line_ok(t):
    return isinstance(t, str) and t.strip() and '\n' not in t and '\r' not in t


class MailMixin:
    """mail on a running agent X: put, send, ls, show, rm; the mailbox (letters in and out, one row of numbers) is
    kept with the agent (self.mail, in PROC/agent/save.json: "The mailbox is carried on" in aos-spec/agent/mail); letters the .exec put in the spool while X was
    stopped are taken in when it starts and on every mail command ("Taking in letters at start" in aos-spec/agent/mail)."""

    def mail_new(self):
        return {'next': 1, 'box': []}      # box: [{"n", "dir": "in"|"out", "seen": bool, "letter"}], "by" (maildoor.mail_who), "re_n" (out: send --re <n> --keep)

    def mail_alloc(self):
        """(with self.cv held) "Numbers" in aos-spec/agent/mail: the next number, never used again."""
        n = self.mail['next']
        self.mail['next'] = n + 1
        return n

    def mail_unread(self):
        """"new_mail" in aos-spec/agent/mail: the received letters not seen yet that are in the mailbox (at start: from before it stopped)."""
        with self.cv:
            return [r for r in self.mail['box'] if r['dir'] == 'in' and not r['seen']]

    def mail_event(self, rows, unread=None):
        """"new_mail" in aos-spec/agent/mail: new_mail through emit (not a built-in event): {"agent", "letters": [{"n", "from",
        "title", "re", "topic"}]} -- one event for a batch; at start also "unread" (what was not seen before it
        stopped), sent then even with no new letter."""
        if not rows and not unread:
            return
        def item(r):
            l = r['letter']
            d = {'n': r['n'], 'from': l.get('from'), 'title': l.get('title')}
            d.update((k, l[k]) for k in ('re', 'topic') if k in l)
            return d
        e = {'agent': self.proc, 'letters': [item(r) for r in rows or []]}
        if unread:
            e['unread'] = [item(r) for r in unread]
        self.emit('new_mail', json.dumps(e, ensure_ascii=False).encode())

    def mail_row(self, n):
        with self.cv:
            return next((r for r in self.mail['box'] if r['n'] == n), None)

    def mail_re_row(self, row):
        """(with self.cv held) "show and rm" in aos-spec/agent/mail (details): the row of the letter that row's letter answers, or None."""
        l = row['letter']
        if 're' not in l:
            return None
        def same(a, b):      # ids are any JSON value; True is not 1
            return type(a) is type(b) and a == b
        if row['dir'] == 'out':
            if 're_n' in row:      # what --re was given; gone: not known
                return self.mail_row(row['re_n'])
            found = [r for r in self.mail['box'] if r['dir'] == 'in' and 'id' in r['letter'] and same(r['letter']['id'], l['re'])
                     and l.get('to') in (r['letter'].get('from'), r['letter'].get('reply_to'))]      # "re" is the other side's id
            return found[0] if len(found) == 1 else None
        r = next((r for r in self.mail['box'] if r['dir'] == 'out' and same(r['n'], l['re'])), None)
        if r is None or r['letter'].get('to') != l.get('from') and 'peer_note' not in l:      # peer_note: a port's failure letter
            return None
        return r

    @staticmethod
    def mail_shown(row, re_row):
        """The text of show ("show and rm" in aos-spec/agent/mail, details): one line a key, the body last."""
        l = row['letter']
        keys = [k for k in ('id', 'from', 'to', 'at', 'title', 'topic', 're', 'reply_to') if k in l]
        keys += sorted(k for k in l if k not in keys and k != 'text')      # any other key: a plain string as is, else compact JSON
        s = ''
        for k in keys:
            s += f'{field_key(k)}: {field(l[k])}\n'
            if k == 'at' and aos_time.local_of(l[k]):      # "show and rm" in aos-spec/agent/mail (details)
                s += f'at local: {aos_time.local_of(l[k])}\n'
            if k == 're' and re_row is not None:      # "show and rm" in aos-spec/agent/mail (details): the letter it answers, still here
                s += f're letter: #{re_row["n"]} {plain(re_row["letter"].get("title", ""))}\n'
        s += f'n: {row["n"]}\ndir: {row["dir"]}\n'      # ours, after the letter's own keys; the body stays last
        if 'text' not in l:
            return s
        t = l['text']      # controls other than TAB, newline and CRLF as blanks: they cannot paint over the header
        t = PAINTS.sub(' ', t) if isinstance(t, str) else field(t)
        end = '' if t.endswith('\n') else '\n'
        lines = (t + end).split('\n')[:-1]
        heads = tuple(f'{h}: ' for h in SHOWN_HEADS + tuple(field_key(k) for k in keys))
        if any(x.startswith(heads) for x in lines[1:]):      # a later line looks like a header line: say where the text is
            return f'{s}text: (all {len(lines)} lines below, to the end)\n{t}{end}'
        return f'{s}text: {t}{end}'

    def mail_put_back(self, row):
        """The letter just put in could not be saved: out of the box again, so that sent once more it is not there twice. -> True;
        False when it was read meanwhile (then it was received)."""
        with self.cv:
            if row['seen'] or not any(r is row for r in self.mail['box']):
                return False
            self.mail['box'] = [r for r in self.mail['box'] if r is not row]
            self.mail_sizes.pop(row['n'], None)
            return True

    def h_mail(self, argv, stdin, out):
        usage = ('usage: agent mail put | send [--to <root>] [--re <n>] [--topic T] [--keep] [-j] [title...] | '
                 'ls [-a|-n K] [--new] [--in|--out] [--topic T] [-j] | show [--keep] [-j] <n> | rm <n>...')
        if not argv:
            raise L.UsageError(usage)
        sub, rest = argv[0], argv[1:]
        while not self.up.wait(1) and not self.stopping:      # "Taking in letters at start" in aos-spec/agent/mail: what came while it was stopped is
            pass      # taken in (and told) at start first; mail commands wait until then, with no cap (was at most 10 s)
        if sub == 'put':      # "put" in aos-spec/agent/mail: called by send; takes it in at once (a running agent)
            if rest:
                raise L.UsageError('usage: agent mail put   (the letter, a JSON object, on stdin)')
            raw = stdin.read(MAIL_MAX + 1)      # ours: at most 1 MiB here too (R/agent/.sock: the way mail-exec takes)
            if len(raw) > MAIL_MAX:
                for _ in range(256):      # read on a little (16 MiB at most), so the sender is not cut off before it hears why
                    if not stdin.read(1 << 16):
                        break
                return self.mail_reply(out, 1, f'mail put: not taken: {too_big_why()}')
            letter, why = check_letter(raw)
            if why:
                return self.mail_reply(out, 1, f'mail put: not taken: {why}')
            self.mail_event(self.mail_take_spool())
            size = len(letter_bytes(letter)[0])      # ours: the size it is kept at (checked: at most 1 MiB)
            who, by = self.mail_who(letter)
            with self.cv:
                why = self.mail_full_why(size, who=who)
                if not why:
                    row = {'n': self.mail_alloc(), 'dir': 'in', 'seen': False, 'letter': letter, **by}
                    self.mail['box'].append(row)
                    self.__dict__.setdefault('mail_sizes', {})[row['n']] = size
            if why:      # one line in X/log (at most once a minute), the sender is told
                self.door_note(('full',), f'refused a letter: {why}')
                return self.mail_reply(out, 1, f'mail put: not taken: {why}')
            why = self.save()
            if why and self.mail_put_back(row):      # "Receiving" in aos-spec/agent/mail: exit 0 only for a letter that is saved
                self.door_note(('save',), f'refused a letter: the mailbox cannot be saved ({why})')
                return self.mail_reply(out, 1, f'mail put: not taken: {self.proc} cannot save its mailbox ({why}); send it again later')
            self.mail_event([row])
            return 0
        self.mail_event(self.mail_take_spool())      # "Taking in letters at start" in aos-spec/agent/mail: every mail command takes in the spool too
        if sub == 'send':
            return self.mail_send(rest, stdin, out)
        if sub == 'ls':
            return self.mail_ls(rest, out)
        if sub == 'show':
            p = L.AP('agent mail show')
            p.add_argument('--keep', action='store_true')
            p.add_argument('-j', '--json', action='store_true')
            p.add_argument('n')
            a = p.parse_args(rest)
            n = self.mail_num(a.n)
            with self.cv:
                row = self.mail_row(n)
                if row is None:
                    return self.mail_reply(out, 1, f'mail show: no letter {a.n} in this mailbox (a letter is gone once '
                                                   'read without --keep; agent mail ls lists them)')
                if a.keep:
                    if row['dir'] == 'in':
                        row['seen'] = True
                else:
                    self.mail['box'] = [r for r in self.mail['box'] if r is not row]
                l = row['letter']
                re_row = self.mail_re_row(row)
            if a.json:
                out.write(json.dumps(l, ensure_ascii=False) + '\n')
                return 0
            out.write(self.mail_shown(row, re_row))
            return 0
        if sub == 'rm':
            if not rest:
                raise L.UsageError('usage: agent mail rm <n>...')
            ns = [self.mail_num(x) for x in rest]
            with self.cv:
                have = {r['n'] for r in self.mail['box']}
                miss = [str(n) for n in ns if n not in have]
                if miss:      # ours: nothing is deleted when one of them is not there
                    return self.mail_reply(out, 1, f'mail rm: no letter {" ".join(miss)} in this mailbox (nothing deleted)')
                self.mail['box'] = [r for r in self.mail['box'] if r['n'] not in ns]
            return 0
        raise L.UsageError(f'agent mail: unknown command "{sub}" (nothing done); {usage}')

    def mail_reply(self, out, rc, text):
        out.write(L.err_text(text) if rc else text)
        return rc

    @staticmethod
    def mail_num(s):
        if not re.fullmatch(r'[1-9][0-9]*', s or ''):
            raise L.UsageError(f'bad letter number "{s}" (1, 2, 3, ...)')
        return int(s)

    def mail_ls(self, rest, out):
        p = L.AP('agent mail ls')
        p.add_argument('-a', '--all', action='store_true')
        p.add_argument('-n', type=int)
        p.add_argument('--new', action='store_true')
        g = p.add_mutually_exclusive_group()
        g.add_argument('--in', dest='inn', action='store_true')
        g.add_argument('--out', action='store_true')
        p.add_argument('--topic')
        p.add_argument('-j', '--json', action='store_true')
        a = p.parse_args(rest)
        with self.cv:
            rows = [dict(r) for r in self.mail['box']]
        if a.topic is not None:      # "ls" in aos-spec/agent/mail: only those of that topic (filters first, then the last K)
            rows = [r for r in rows if r['letter'].get('topic') == a.topic]
        if a.new:
            rows = [r for r in rows if r['dir'] == 'in' and not r['seen']]
        if a.inn:
            rows = [r for r in rows if r['dir'] == 'in']
        if a.out:
            rows = [r for r in rows if r['dir'] == 'out']
        if not a.all:
            k = 20 if a.n is None else max(a.n, 0)
            rows = rows[len(rows) - k:] if k else []
        s = ''
        for r in rows:
            l = r['letter']
            if a.json:
                s += json.dumps(dict(l, n=r['n'], dir=r['dir'], seen=r['seen'] if r['dir'] == 'in' else None),
                                ensure_ascii=False) + '\n'
                continue
            seen = '-' if r['dir'] == 'out' else 'seen' if r['seen'] else 'new'
            other = l.get('to') if r['dir'] == 'out' else l.get('from')
            top = topic_shown(l.get('topic'))      # "ls" in aos-spec/agent/mail: a column more, when it has one (TAB -> blank)
            top = '' if top is None else f'\t{top}'
            s += f'{r["n"]}\t{r["dir"]}\t{seen}\t{plain(other)}\t{plain(l.get("at", "-"))}\t{plain(l.get("title"))}{top}\n'      # controls -> blank
        out.write(s)
        return 0

    def mail_send(self, rest, stdin, out):
        """Sending ("send" in aos-spec/agent/mail). The letter: "id" = its number here, "from" = this agent (whoever called send), "at" now;
        put into R's mail door by this process ("Delivery": mailput.deliver, mailput.put_to); --keep keeps a copy (out)."""
        p = L.AP('agent mail send')
        p.add_argument('--to')
        p.add_argument('--re')
        p.add_argument('--topic')
        p.add_argument('--keep', action='store_true')
        p.add_argument('-j', '--json', action='store_true')
        p.add_argument('title', nargs='*')
        a = L.parse_words(p, rest, 'title')     # flags among or after the words too, -- as say/ask
        data = stdin.read().decode('utf-8', 'replace') if stdin is not None else ''
        extra = {}
        if a.json:
            if a.title:
                raise L.UsageError('agent mail send -j: the title goes in the JSON on stdin, not in argv')
            try:
                extra = aos_json.loads(data)
            except ValueError as e:
                return self.mail_reply(out, 1, f'mail send -j: stdin is not JSON ({e}); nothing sent')
            if not isinstance(extra, dict):
                return self.mail_reply(out, 1, 'mail send -j: stdin is not a JSON object; nothing sent')
            own = [k for k in ('id', 'from', 'at') if k in extra]
            if own:      # "send": id, from, at are the mailbox's (any other key is carried through)
                return self.mail_reply(out, 1, f'mail send -j: {", ".join(json.dumps(k) for k in own)} cannot be given in the JSON '
                                               '(id, from, at are filled in by the mailbox); nothing sent')
            if a.re is not None and 're' in extra:
                return self.mail_reply(out, 1, 'mail send -j: "re" twice (--re and in the JSON); nothing sent')
            title = extra.pop('title', None)
            if a.topic is not None and 'topic' in extra:
                return self.mail_reply(out, 1, 'mail send -j: "topic" twice (--topic and in the JSON); nothing sent')
            if 'text' in extra and not isinstance(extra['text'], str):
                return self.mail_reply(out, 1, 'mail send -j: "text" must be a string; nothing sent')
        if a.to is None and a.re is None and not (a.json and 'to' in extra):
            raise L.UsageError('agent mail send: give --to <root>, "to" in the -j JSON, or --re <n> (at least one)')
        if a.json and 'to' in extra:
            if a.to is not None:
                return self.mail_reply(out, 1, 'mail send -j: "to" twice (--to and in the JSON); nothing sent')
            a.to = extra.pop('to')
            if not isinstance(a.to, str):
                return self.mail_reply(out, 1, 'mail send -j: "to" must be a string; nothing sent')
        if a.to is not None:
            bad = L.path_check('agent mail send --to', a.to, 'a letter goes to the root of an agent (give an absolute path)')
            if bad:
                return self.mail_reply(out, bad[0], bad[1])
        if not a.json and a.title:
            title = ' '.join(a.title)
            if data.strip():
                extra['text'] = data
        elif not a.json:
            title, _, text = data.partition('\n')
            if text.strip():
                extra['text'] = text
        if not one_line_ok(title):
            return self.mail_reply(out, 1, 'mail send: no title (one line, not empty: the first line of stdin, the words '
                                           'after the options, or "title" in the -j JSON); nothing sent')
        if title_ctl_why(title.strip()):      # "Letters" in aos-spec/agent/mail
            return self.mail_reply(out, 1, f'mail send: {title_ctl_why(title.strip())}; nothing sent')
        if a.topic is not None:
            extra['topic'] = a.topic
        if 'topic' in extra and topic_why(extra['topic']):      # "Letters" in aos-spec/agent/mail
            return self.mail_reply(out, 1, f'mail send: {topic_why(extra["topic"])}; nothing sent')
        to = a.to or None
        if a.re is not None:
            n = self.mail_num(a.re)
            row = self.mail_row(n)
            if row is None or row['dir'] != 'in':
                why = 'it is one you sent' if row is not None else 'it is not in this mailbox (read and gone?)'
                return self.mail_reply(out, 1, f'mail send --re {n}: no received letter {n} ({why}); to answer one '
                                               'that is gone, use --to and put "re" in the -j JSON; nothing sent')
            l = row['letter']
            extra['re'] = l.get('id')
            if 'topic' not in extra and not topic_why(l.get('topic')):      # "Replies and topic in send" in aos-spec/agent/mail: a reply keeps its topic
                extra['topic'] = l['topic']
            if to is None:
                to = l.get('reply_to') or l.get('from')
                if not isinstance(to, str) or not to.startswith('/'):
                    return self.mail_reply(out, 1, f'mail send --re {n}: that letter has no reply_to or from to answer '
                                                   'to; use --to; nothing sent')
        to = root_why(to)[0] or to      # sent to and kept as its real path (aos_real); one put_to refuses (a ".." in it, ...) is left as given
        with self.cv:
            n = self.mail_alloc()      # the number is taken even when nothing is kept ("id" needs it: "send")
        letter = {'id': n, 'from': self.proc, 'to': to, 'at': L.now_ts(), 'title': title.strip()}
        letter.update(extra)
        # put into the receiver's mail door by this process, nothing of the receiver's run (mailput.deliver, mailput.py);
        # what it says back is shown as its words, labeled; what this side found out is said as ours
        data, why = letter_bytes(letter)      # a lone surrogate (from -j or argv): said, not a crash
        if why:
            return self.mail_reply(out, 1, f'mail send: {why}; nothing sent')
        r, to = deliver(to, data), shown_root(to)      # to: as it is printed and logged from here on (one line)
        if r.rc != 0:
            rc = 1 if r.rc in (3, 4) or 124 <= r.rc <= 127 else r.rc      # 124-127 are the caller's side ("Common exit codes" in aos-spec/base/call): a failed delivery is 1
            if r.kind == 'unsure':      # it may be in: not "not sent" (sent again it may come twice)
                L.logline('mail', f'letter {n} to {to}: not sure it was taken (exit {r.rc})')
                if hasattr(out, 'unsure'):      # a caller in this process asks which failure it is (attention_host)
                    out.unsure = True
                return self.mail_reply(out, rc, '\n'.join([f'mail send: {r.text} Nothing kept here.']))
            L.logline('mail', f'letter {n} to {to} was not taken (exit {r.rc})')
            if r.kind == 'said':
                return self.mail_reply(out, rc, '\n'.join([f'mail send: {to} did not take the letter (its put exited '
                                                           f'{r.rc}); not sent, nothing kept here (send it again if you '
                                                           f'want):', r.text]))
            return self.mail_reply(out, rc, '\n'.join([f'mail send: not sent, nothing kept here: '
                                                       f'{r.text.removeprefix(L.ERR)}']))
        if a.keep:
            with self.cv:
                row = {'n': n, 'dir': 'out', 'seen': False, 'letter': letter}
                if a.re is not None:      # our number of the answered letter (for show); the letter itself has its id
                    row['re_n'] = self.mail_num(a.re)
                self.mail['box'].append(row)
        out.write(''.join(f'{l}\n' for l in [r.text] if l) + f'{n}\n')
        return 0
