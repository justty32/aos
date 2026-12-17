# ecashellparse.py: the reading part of ecashell.py (split off for the 300-line limit): parse(src, base, scope, ctx,
# st, out) cuts a bash command line into simple commands (words with their quotes taken off and their byte offsets,
# scopes, subshells, here-documents) by the rules of anchor-1213's lib/shell.lua, plus what shell.lua does not do (the
# Python one is the one the view trusts; README.md, eca-steps): <(...) and >(...) parsed as commands (the word is
# "procsub"), the commands of a case (patterns left out), $(...) and `...` in an unquoted here-document parsed as
# commands, each command's "before" / "after" (the operator around it: && || | ; & newline), nesting past DEPTH_MAX
# raises TooDeep. ecashellword.py reads one word; ecashell.py says which word is run.
import re

from ecashellword import META, WordReader

REDIR_OP = re.compile(r'[<>][<>&|]?[-<]?')
DEPTH_MAX = 32       # $( ( `...` bash -c eval ... inside each other


class TooDeep(Exception):
    pass


class _Parse(WordReader):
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

    def skip_scan(self, open_, close):     # skip_balanced, but a $(...) or `...` inside is read as commands
        depth = 0
        while self.i < self.n:
            c = self.src[self.i]
            if c == '\\':
                self.i += 2
            elif c == "'":
                j = self.src.find("'", self.i + 1)
                self.i = (j if j >= 0 else self.n - 1) + 1
            elif c == '$' and self.ch(self.i + 1) == '(' and depth:
                self.dollar_paren()
            elif c == '`' and depth:
                self.backtick()
            else:
                depth += (c == open_) - (c == close)
                self.i += 1
                if depth == 0:
                    return

    def dollar_paren(self):     # i at "$" of "$(" (or "<" / ">" of "<(" / ">("): the inside as commands; -> raw text
        s = self.i
        if self.src[s] == '$' and self.ch(self.i + 2) == '(':      # $(( )) arithmetic: a $(...) in it runs
            self.i += 1
            self.skip_scan('(', ')')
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

    def expand_body(self, a, b, cmd):     # an unquoted here-document's body src[a:b]: its $(...) and `...` run
        got = []          # (before the command it is fed to, as a $(...) in its words)
        p = _Parse(self.src[:b], self.base, self.scope, self.st, got)
        p.i = a
        while p.i < b:
            c = p.src[p.i]
            if c == '\\':
                p.i += 2
            elif c == '$' and p.ch(p.i + 1) == '(':
                p.dollar_paren()
            elif c == '`':
                p.backtick()
            else:
                p.i += 1
        k = next((k for k, x in enumerate(self.out) if x is cmd), len(self.out))
        self.out[k:k] = got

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
                                         'delim': h['delim'], 'expand': h['expand']})
            if h['expand'] and ('$(' in self.src[bstart:body_end] or '`' in self.src[bstart:body_end]):
                self.expand_body(bstart, body_end, h['cmd'])
        self.pending = []

    def parse_list(self, term, sc, cctx):
        self.st['depth'] = self.st.get('depth', 0) + 1
        try:
            if self.st['depth'] > DEPTH_MAX:
                raise TooDeep('nested deeper than %d' % DEPTH_MAX)
            self._parse_list(term, sc, cctx)
        finally:
            self.st['depth'] -= 1

    def _parse_list(self, term, sc, cctx):
        state = {'prev_pipe': False, 'want': None, 'sep': None, 'cases': 0, 'pattern': False}

        def newcmd():
            return {'words': [], 'scope': sc, 'ctx': cctx, 'heredocs': [], 'sub': False, 'parent': None,
                    'before': state['sep']}
        state['cmd'] = newcmd()

        def finish(sep):
            cmd = state['cmd']
            if cmd['words'] or cmd['heredocs']:
                cmd['sub'] = state['prev_pipe'] or sep in ('|', '&')
                cmd['after'] = sep
                self.out.append(cmd)
                state['sep'] = sep
            elif sep in ('&&', '||', '|'):
                state['sep'] = sep
            state.update(prev_pipe=(sep == '|'), want=None)
            state['cmd'] = newcmd()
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
                if c2 == ';' or c2 == '&':      # ;; ;& ;;& end a case item: a pattern comes next
                    state['pattern'] = state['cases'] > 0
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
                if state['pattern']:      # a|b) in a case: one more pattern
                    self.i += 1
                    continue
                finish('|')
                self.i += 2 if c2 == '&' else 1
            elif c == '(' and state['pattern'] and not state['cmd']['words']:
                self.i += 1        # (a) in a case: the pattern's own parenthesis
            elif c == '(':
                self.i += 1
                if not state['cmd']['words']:
                    self.parse_list(')', self.child(), 'group')     # ( ... ) subshell; f() is skipped
                else:
                    state['cmd']['funcdef'] = True
            elif c == ')':
                self.i += 1
                if state['pattern']:      # the end of a case pattern: its words are not a command
                    state['cmd'], state['pattern'] = newcmd(), False
                elif term == ')':
                    finish(')')
                    return
            elif c in '<>' and c2 == '(':      # <(...) >(...): the inside runs; the word is a pipe's name
                s = self.i
                raw = self.dollar_paren()
                w = {'text': raw, 'raw': raw, 'start': self.base + s + 1, 'quoted': False, 'subst': True,
                     'procsub': True}
                if state['want']:
                    w.update(redir=True, op=state['want'])
                    state['want'] = None
                state['cmd']['words'].append(w)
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
                self.word(state, finish)
        finish('eof')

    def word(self, state, finish):
        w = self.read_word()
        want, cmd = state['want'], state['cmd']
        bare = not w['quoted'] and not cmd['words']
        if bare and w['text'] == 'case':
            state['cases'] += 1
        elif bare and w['text'] == 'esac' and state['cases']:
            state['cases'] -= 1
            state['pattern'] = False
        if w['raw'].isdigit() and w['raw'].isascii() and not w['quoted'] and self.ch(self.i) in ('<', '>'):
            return       # an fd number in front of a redirection (2>&1): not a word
        if want in ('<<', '<<-'):
            w.update(redir=True, op=want)
            cmd['words'].append(w)
            self.pending.append({'delim': w['text'], 'strip': want == '<<-', 'cmd': cmd, 'expand': not w['quoted']})
            state['want'] = None
            return
        if want:
            w.update(redir=True, op=want)
            state['want'] = None
        cmd['words'].append(w)
        if (not w['quoted'] and w['text'] == 'in' and state['cases'] and cmd['words'][0]['text'] == 'case'
                and len(cmd['words']) == 3):
            finish(';')       # case WORD in: the patterns come next
            state['pattern'] = True


def parse(src, base, scope, ctx, st, out):
    _Parse(src, base, scope, st, out).parse_list(None, scope, ctx)
    return out
