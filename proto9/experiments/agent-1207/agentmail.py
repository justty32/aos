# agentmail.py: what the agent's mail (spec-1208 mail.md, mail 0.2.1) and its X/agent/mail/.exec share -- the letter check of put (mail rules 2-4: a JSON object, the keys it must have, one of the six statuses), the spool where the .exec puts a letter while the agent is stopped or asleep (X/agent/mail/spool/, one file a letter; the agent takes them in when it starts and on every mail command, agent rule 58), and the English of "X is not running".
import json, os, re, time

STATUSES = ('REQUEST', 'PROGRESS', 'DONE', 'BLOCKED', 'NEEDS-USER', 'FAILED')     # mail rule 3
MUST = ('id', 'from', 'to', 'at', 'status', 'title')                               # mail rule 2


def spool_dir(X):
    return os.path.join(X, 'agent', 'mail', 'spool')


def check_letter(raw):
    """mail rule 4 (put's check): readable as a JSON object, has every key rule 2 says it must, status one of the six.
    "to" is not compared. Ours on top (the rule-2 shape, so ls stays one line a letter): "title" a string, one line, not
    empty. -> (letter, None) or (None, English why it is refused)."""
    if isinstance(raw, bytes):
        try:
            raw = raw.decode('utf-8')
        except UnicodeDecodeError:
            return None, 'not UTF-8 text'
    try:
        d = json.loads(raw)
    except ValueError as e:
        return None, f'not JSON ({e})'
    if not isinstance(d, dict):
        return None, 'not a JSON object'
    miss = [k for k in MUST if k not in d]
    if miss:
        return None, f'no {", ".join(json.dumps(k) for k in miss)} (a letter must have {", ".join(MUST)}: mail rule 2)'
    if d['status'] not in STATUSES:
        return None, (f'status {json.dumps(d["status"], ensure_ascii=False)} is not one of the six: '
                      f'{" ".join(STATUSES)} (mail rule 3)')
    t = d['title']
    if not isinstance(t, str) or not t.strip() or '\n' in t or '\r' in t:
        return None, 'the title is not one line of text (it must be one line, not empty: mail rule 2)'
    return d, None


def spool_put(X, letter_bytes):
    """Put a checked letter into X's spool: a temp file, then a rename (the agent skips names starting with "."); the
    names sort in the order they came. -> the path."""
    d = spool_dir(X)
    os.makedirs(d, exist_ok=True)
    name = f'{time.time_ns():020d}-{os.getpid()}.json'
    tmp = os.path.join(d, '.' + name + '.tmp')
    with open(tmp, 'wb') as fh:
        fh.write(letter_bytes)
    os.replace(tmp, os.path.join(d, name))
    return os.path.join(d, name)


def spool_files(X):
    d = spool_dir(X)
    try:
        return [os.path.join(d, n) for n in sorted(os.listdir(d)) if not n.startswith('.')]
    except OSError:
        return []


def not_running_text(X):
    return f'{X} is not running; the letter will be read when it starts.'


# ---------- the agent's side (a mixin of agent.Agent: self.cv, self.proc, self.cwd, self.children, self.mail, self.emit) ----------

import aoslib as L

PUT_TIMEOUT = 30        # ours (no spec): send waits at most 30 s for the receiver's put


def one_line_ok(t):
    return isinstance(t, str) and t.strip() and '\n' not in t and '\r' not in t


class MailMixin:
    """mail 0.2.1 on a running agent X: put, send, ls, show, rm; the mailbox (letters in and out, one row of numbers) is
    kept with the agent (self.mail, in PROC/agent/save.json: agent rule 58); letters the .exec put in the spool while X was
    stopped are taken in when it starts and on every mail command (agent rule 58)."""

    def mail_new(self):
        return {'next': 1, 'box': []}      # box: [{"n", "dir": "in"|"out", "seen": bool, "letter"}]

    def mail_alloc(self):
        """(with self.cv held) mail rule 6: the next number, never used again."""
        n = self.mail['next']
        self.mail['next'] = n + 1
        return n

    def mail_take_spool(self):
        """agent rule 58: take in what the .exec put in the spool (in the order it came). One it cannot read is deleted:
        no number, no event, nobody told; one English line in X/log, the reason only (mail rule 5). -> the rows taken in."""
        rows = []
        for path in spool_files(self.proc):
            try:
                with open(path, 'rb') as fh:
                    raw = fh.read()
            except OSError:
                continue
            letter, why = check_letter(raw)
            try:
                os.unlink(path)
            except OSError:
                continue          # someone else took it
            if why:
                L.logline('mail', f'deleted a letter it could not read ({why.split(" (")[0]})')     # the reason only
                continue
            with self.cv:
                row = {'n': self.mail_alloc(), 'dir': 'in', 'seen': False, 'letter': letter}
                self.mail['box'].append(row)
            rows.append(row)
        return rows

    def mail_event(self, rows):
        """mail rule 9: new_mail through emit (not a built-in event): {"agent", "letters": [{"n", "from", "status",
        "title", "re"}]} -- one event for a batch."""
        if not rows:
            return
        ls = []
        for r in rows:
            l = r['letter']
            d = {'n': r['n'], 'from': l.get('from'), 'status': l.get('status'), 'title': l.get('title')}
            if 're' in l:
                d['re'] = l['re']
            ls.append(d)
        self.emit('new_mail', json.dumps({'agent': self.proc, 'letters': ls}, ensure_ascii=False).encode())

    def mail_row(self, n):
        with self.cv:
            return next((r for r in self.mail['box'] if r['n'] == n), None)

    def h_mail(self, argv, stdin, out):
        usage = ('usage: agent mail put | send [--to <root>] --status S [--re <n>] [--keep] [-j] [title...] | '
                 'ls [-a|-n K] [--new] [--in|--out] [-j] | show [--keep] [-j] <n> | rm <n>...')
        if not argv:
            raise L.UsageError(usage)
        sub, rest = argv[0], argv[1:]
        while not self.up.wait(1) and not self.stopping:      # agent rule 58 (0.2.2): what came while it was stopped is
            pass      # taken in (and told) at start first; mail commands wait until then, with no cap (was at most 10 s)
        if sub == 'put':      # mail rule 4: called by send; takes it in at once (a running agent)
            if rest:
                raise L.UsageError('usage: agent mail put   (the letter, a JSON object, on stdin)')
            letter, why = check_letter(stdin.read())
            if why:
                return self.mail_reply(out, 1, f'mail put: not taken: {why}')
            self.mail_event(self.mail_take_spool())
            with self.cv:
                row = {'n': self.mail_alloc(), 'dir': 'in', 'seen': False, 'letter': letter}
                self.mail['box'].append(row)
            self.save()
            self.mail_event([row])
            return 0
        self.mail_event(self.mail_take_spool())      # agent rule 58: every mail command takes in the spool too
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
                re_row = None
                l = row['letter']
                if 're' in l and isinstance(l['re'], int) and not isinstance(l['re'], bool):
                    re_row = self.mail_row(l['re'])
            if a.json:
                out.write(json.dumps(l, ensure_ascii=False) + '\n')
                return 0
            keys = [k for k in ('id', 'from', 'to', 'at', 'status', 'title', 're', 'reply_to') if k in l]
            keys += sorted(k for k in l if k not in keys and k != 'text')
            s = f'n: {row["n"]}\ndir: {row["dir"]}\n'
            for k in keys:
                v = l[k]
                s += f'{k}: {v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}\n'
                if k == 're' and re_row is not None:      # mail rule 8: the letter it answers, still here
                    s += f're letter: #{re_row["n"]} {re_row["letter"].get("title", "")}\n'
            if 'text' in l:
                t = l['text'] if isinstance(l['text'], str) else json.dumps(l['text'], ensure_ascii=False)
                s += f'text: {t}' + ('' if t.endswith('\n') else '\n')
            out.write(s)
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
        p.add_argument('-j', '--json', action='store_true')
        a = p.parse_args(rest)
        with self.cv:
            rows = [dict(r) for r in self.mail['box']]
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
            s += f'{r["n"]}\t{r["dir"]}\t{seen}\t{l.get("status")}\t{other}\t{l.get("at")}\t{l.get("title")}\n'
        out.write(s)
        return 0

    def mail_send(self, rest, stdin, out):
        """mail rule 7. The letter: "id" = its number here, "from" = this agent (rule 1: whoever called send), "at" now;
        delivered by calling R agent mail put with it on stdin (rule 4); --keep keeps a copy (out)."""
        p = L.AP('agent mail send')
        p.add_argument('--to')
        p.add_argument('--status', required=True)
        p.add_argument('--re')
        p.add_argument('--keep', action='store_true')
        p.add_argument('-j', '--json', action='store_true')
        p.add_argument('title', nargs='*')
        a = L.parse_words(p, rest, 'title')     # hole 179: flags among or after the words too, -- as say/ask
        if a.status not in STATUSES:
            raise L.UsageError(f'agent mail send: --status must be one of {" ".join(STATUSES)} (mail rule 3)')
        if a.to is None and a.re is None:
            raise L.UsageError('agent mail send: give --to <root> or --re <n> (at least one)')
        if a.to is not None:
            bad = L.path_check('agent mail send --to', a.to, 'a letter goes to the root of an agent (give an absolute path)')
            if bad:
                return self.mail_reply(out, bad[0], bad[1])
        data = stdin.read().decode('utf-8', 'replace') if stdin is not None else ''
        extra = {}
        if a.json:
            if a.title:
                raise L.UsageError('agent mail send -j: the title goes in the JSON on stdin, not in argv')
            try:
                extra = json.loads(data)
            except ValueError as e:
                return self.mail_reply(out, 1, f'mail send -j: stdin is not JSON ({e}); nothing sent')
            if not isinstance(extra, dict):
                return self.mail_reply(out, 1, 'mail send -j: stdin is not a JSON object; nothing sent')
            own = [k for k in ('id', 'from', 'at', 'to', 'status') if k in extra]
            if own:      # rule 7: id, from, at are the mailbox's; to and status come from --to/--re and --status (ours)
                return self.mail_reply(out, 1, f'mail send -j: {", ".join(json.dumps(k) for k in own)} cannot be given in the JSON '
                                               '(id, from, at are filled in by the mailbox; to and status come from --to / '
                                               '--re and --status); nothing sent')
            if a.re is not None and 're' in extra:
                return self.mail_reply(out, 1, 'mail send -j: "re" twice (--re and in the JSON); nothing sent')
            title = extra.pop('title', None)
            if 'text' in extra and not isinstance(extra['text'], str):
                return self.mail_reply(out, 1, 'mail send -j: "text" must be a string; nothing sent')
        elif a.title:
            title = ' '.join(a.title)
            if data.strip():
                extra['text'] = data
        else:
            title, _, text = data.partition('\n')
            if text.strip():
                extra['text'] = text
        if not one_line_ok(title):
            return self.mail_reply(out, 1, 'mail send: no title (one line, not empty: the first line of stdin, the words '
                                           'after the options, or "title" in the -j JSON); nothing sent')
        to = os.path.normpath(a.to) if a.to else None
        if a.re is not None:
            n = self.mail_num(a.re)
            row = self.mail_row(n)
            if row is None or row['dir'] != 'in':
                why = 'it is one you sent' if row is not None else 'it is not in this mailbox (read and gone?)'
                return self.mail_reply(out, 1, f'mail send --re {n}: no received letter {n} ({why}); to answer one '
                                               'that is gone, use --to and put "re" in the -j JSON; nothing sent')
            l = row['letter']
            extra['re'] = l.get('id')
            if to is None:
                to = l.get('reply_to') or l.get('from')
                if not isinstance(to, str) or not to.startswith('/'):
                    return self.mail_reply(out, 1, f'mail send --re {n}: that letter has no reply_to or from to answer '
                                                   'to; use --to; nothing sent')
        with self.cv:
            n = self.mail_alloc()      # the number is taken even when nothing is kept ("id" needs it, rule 7)
        letter = {'id': n, 'from': self.proc, 'to': to, 'at': L.now_ts(), 'status': a.status, 'title': title.strip()}
        letter.update(extra)
        rc, said = L.call_capture(to, ['agent', 'mail', 'put'], json.dumps(letter, ensure_ascii=False).encode(),
                                  timeout=PUT_TIMEOUT, procs=self.children, cwd=self.cwd)
        if rc != 0:
            L.logline('mail', f'letter {n} to {to} was not taken (exit {rc})')     # proc rule 15: no title, no text
            said = said.rstrip('\n')
            if said.startswith(L.ERR):
                said = said[len(L.ERR):]
            return self.mail_reply(out, rc if rc not in (3, 4) else 1,
                                   f'mail send: {to} did not take the letter (its put exited {rc}); not sent, nothing kept '
                                   f'here (send it again if you want):\n{said}')
        if a.keep:
            with self.cv:
                self.mail['box'].append({'n': n, 'dir': 'out', 'seen': False, 'letter': letter})
        said = said.strip('\n')
        out.write((said + '\n' if said else '') + f'{n}\n')
        return 0
