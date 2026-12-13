# ecashellparse.py: the reading part of ecashell.py (split off for the 300-line limit): parse(src, base, scope, ctx,
# st, out) cuts a bash command line into simple commands (words with their quotes taken off and their byte offsets,
# scopes, subshells, here-documents) by the rules of anchor-1213's lib/shell.lua; ecashell.py says which word is run.
import re

META = ' \t\n;&|()<>'
PLAIN_END = re.compile(r'[ \t\n;&|()<>\\\'"$`]')
REDIR_OP = re.compile(r'[<>][<>&|]?[-<]?')


class _Parse:
    def __init__(self, src, base, scope, st, out):
        self.src, self.n, self.i, self.base, self.scope, self.st, self.out = src, len(src), 0, base, scope, st, out
        self.pending = []

    def ch(self, k):
        return self.src[k] if 0 <= k < self.n else ''

    def child(self):
        self.st['n'] += 1
        return self.scope + '/' + str(self.st['n'])

    def skip_balanced(self, open_, close):     # i at the open char; leaves i after the matching close
        depth = 0
        while self.i < self.n:
            c = self.src[self.i]
            if c == '\\':
                self.i += 2
            elif c == "'":
                j = self.src.find("'", self.i + 1)
                self.i = (j if j >= 0 else self.n - 1) + 1
            else:
                if c == open_:
                    depth += 1
                elif c == close:
                    depth -= 1
                self.i += 1
                if depth == 0:
                    return

    def dollar_paren(self):     # i at "$" of "$(": parse the inside as commands; -> the raw text
        s = self.i
        if self.ch(self.i + 2) == '(':      # $(( )) arithmetic
            self.i += 1
            self.skip_balanced('(', ')')
            return self.src[s:self.i]
        self.i += 2
        self.parse_list(')', self.child(), 'subst')
        return self.src[s:self.i]

    def backtick(self):     # i at "`"
        s, j = self.i, self.i + 1
        while j < self.n and self.src[j] != '`':
            j += 2 if self.src[j] == '\\' else 1
        inner = self.src[self.i + 1:j]
        parse(inner, self.base + self.i + 1, self.child(), 'subst', self.st, self.out)
        self.i = j + 1
        return self.src[s:min(self.i, self.n)]

    def read_word(self):
        src, start, buf, quoted, subst = self.src, self.i, [], False, False
        while self.i < self.n:
            c = src[self.i]
            if c in META:
                break
            if c == '\\':
                if self.ch(self.i + 1) != '\n':
                    buf.append(self.ch(self.i + 1))
                    quoted = True
                self.i += 2
            elif c == "'":
                j = src.find("'", self.i + 1)
                j = self.n if j < 0 else j
                buf.append(src[self.i + 1:j])
                quoted, self.i = True, j + 1
            elif c == '"':
                self.i += 1
                quoted = True
                while self.i < self.n:
                    d = src[self.i]
                    if d == '"':
                        self.i += 1
                        break
                    if d == '\\':
                        e = self.ch(self.i + 1)
                        if e != '\n':
                            buf.append(e if e in '$`"\\' else '\\' + e)
                        self.i += 2
                    elif d == '$' and self.ch(self.i + 1) == '(':
                        buf.append(self.dollar_paren())
                        subst = True
                    elif d == '`':
                        buf.append(self.backtick())
                        subst = True
                    else:
                        buf.append(d)
                        self.i += 1
            elif c == '$':
                d = self.ch(self.i + 1)
                if d == '(':
                    buf.append(self.dollar_paren())
                    subst = True
                elif d == '{':
                    s = self.i
                    self.i += 1
                    self.skip_balanced('{', '}')
                    buf.append(src[s:self.i])
                    subst = True
                elif d == "'":     # $'...' with backslash escapes
                    j = self.i + 2
                    while j < self.n and src[j] != "'":
                        j += 2 if src[j] == '\\' else 1
                    buf.append(src[self.i + 2:j])
                    quoted, self.i = True, j + 1
                elif d and (d.isalpha() or d == '_') and d.isascii():
                    m = re.compile(r'[A-Za-z0-9_]+').match(src, self.i + 1)
                    buf.append(src[self.i:m.end()])
                    subst, self.i = True, m.end()
                else:
                    buf.append(c)
                    self.i += 1
            elif c == '`':
                buf.append(self.backtick())
                subst = True
            else:
                m = PLAIN_END.search(src, self.i)
                j = m.start() if m else self.n
                buf.append(src[self.i:j])
                self.i = j
        return {'text': ''.join(buf), 'raw': src[start:self.i], 'start': self.base + start + 1, 'quoted': quoted,
                'subst': subst}

    def read_heredocs(self):     # i just after a newline
        for h in self.pending:
            bstart = body_end = self.i
            while self.i < self.n:
                e = self.src.find('\n', self.i)
                e = self.n if e < 0 else e
                line = self.src[self.i:e]
                if h['strip']:
                    line = line.lstrip('\t')
                if line == h['delim']:
                    body_end, self.i = self.i, e + 1
                    break
                self.i = e + 1
                body_end = self.i
            h['cmd']['heredocs'].append({'body': self.src[bstart:body_end], 'start': self.base + bstart + 1,
                                         'delim': h['delim']})
        self.pending = []

    def parse_list(self, term, sc, cctx):
        def newcmd():
            return {'words': [], 'scope': sc, 'ctx': cctx, 'heredocs': [], 'sub': False, 'parent': None}
        state = {'cmd': newcmd(), 'prev_pipe': False, 'want': None}

        def finish(sep):
            cmd = state['cmd']
            if cmd['words'] or cmd['heredocs']:
                cmd['sub'] = state['prev_pipe'] or sep in ('|', '&')
                self.out.append(cmd)
            state.update(prev_pipe=(sep == '|'), cmd=newcmd(), want=None)
        src = self.src
        while self.i < self.n:
            c, c2 = src[self.i], self.ch(self.i + 1)
            if c in ' \t':
                self.i += 1
            elif c == '\\' and c2 == '\n':
                self.i += 2
            elif c == '\n':
                finish('\n')
                self.i += 1
                if self.pending:
                    self.read_heredocs()
            elif c == '#':
                j = src.find('\n', self.i)
                self.i = self.n if j < 0 else j
            elif c == ';':
                finish(';')
                self.i += 2 if c2 == ';' else 1
            elif c == '&' and c2 == '&':
                finish('&&')
                self.i += 2
            elif c == '&' and c2 == '>':
                self.i += 2
                op = '&>'
                if self.ch(self.i) == '>':
                    self.i += 1
                    op = '&>>'
                state['want'] = op
            elif c == '&':
                finish('&')
                self.i += 1
            elif c == '|' and c2 == '|':
                finish('||')
                self.i += 2
            elif c == '|':
                finish('|')
                self.i += 2 if c2 == '&' else 1
            elif c == '(':
                self.i += 1
                if not state['cmd']['words']:
                    self.parse_list(')', self.child(), 'group')     # ( ... ) subshell; f() is skipped
            elif c == ')':
                self.i += 1
                if term == ')':
                    finish(')')
                    return     # else a case pattern: ignored
            elif c in '<>':
                op = REDIR_OP.match(src, self.i).group()
                if op[:3] == '<<<':
                    op = '<<<'
                elif op[:2] == '<<':
                    op = '<<' + ('-' if op[2:3] == '-' else '')
                if op[:2] in ('>&', '<&'):
                    op = op[:2]
                self.i += len(op)
                state['want'] = op
            else:
                w = self.read_word()
                want = state['want']
                if w['raw'].isdigit() and w['raw'].isascii() and not w['quoted'] and self.ch(self.i) in ('<', '>'):
                    pass       # an fd number in front of a redirection (2>&1): not a word
                elif want in ('<<', '<<-'):
                    w.update(redir=True, op=want)
                    state['cmd']['words'].append(w)
                    self.pending.append({'delim': w['text'], 'strip': want == '<<-', 'cmd': state['cmd']})
                    state['want'] = None
                else:
                    if want:
                        w.update(redir=True, op=want)
                        state['want'] = None
                    state['cmd']['words'].append(w)
        finish('eof')


def parse(src, base, scope, ctx, st, out):
    _Parse(src, base, scope, st, out).parse_list(None, scope, ctx)
    return out
