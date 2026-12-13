# ecashellword.py: how ecashellparse reads one word of a bash command line (split off for the 300-line limit): the
# quotes taken off, $(...) and `...` parsed as commands of their own, and what makes the word not known before it runs
# -- "subst": a $(...), `...`, $NAME, ${...}, $1, $@ ... in it (quoted or not; inside '...' a $ is only a $), "brace":
# an unquoted {a,b} or {1..3} (bash makes more than one word of it), "doubt": $'...' with a backslash escape or $"..."
# (what the word becomes is not worked out here).
import re

PLAIN_END = re.compile(r'[ \t\n;&|()<>\\\'"$`]')
NAME = re.compile(r'[A-Za-z0-9_]+')
BRACE = re.compile(r'\{[^{}\s]*(?:,|\.\.)[^{}\s]*\}')
SPECIAL = set('0123456789@*#?$!-')
META = ' \t\n;&|()<>'


class WordReader:
    """Mixed into ecashellparse._Parse: needs src, n, i, base, ch(), skip_scan(), dollar_paren(), backtick()."""

    def dollar(self, buf, shape):     # i at a "$" not followed by "(": -> True when it was an expansion
        src, d = self.src, self.ch(self.i + 1)
        if d == '{':      # ${...}: a $(...) or `...` in it (${x:-$(cat a)}) runs
            s = self.i
            self.i += 1
            self.skip_scan('{', '}')
            buf.append(src[s:self.i])
        elif d and (d.isalpha() or d == '_') and d.isascii():
            m = NAME.match(src, self.i + 1)
            buf.append(src[self.i:m.end()])
            self.i = m.end()
        elif d in SPECIAL and d:
            buf.append(src[self.i:self.i + 2])
            self.i += 2
        else:
            return False
        shape.append('S')
        return True

    def read_word(self):
        src, start, buf, quoted, subst, shape, doubt = self.src, self.i, [], False, False, [], False
        while self.i < self.n:
            c = src[self.i]
            if c in META:
                break
            if c == '$' and self.ch(self.i + 1) == '"':     # $"..." (translated by the locale): read as "...", not sure
                self.i += 1
                doubt = True
                continue
            if c == '\\':
                if self.ch(self.i + 1) != '\n':
                    buf.append(self.ch(self.i + 1))
                    quoted = True
                    shape.append('Q')
                self.i += 2
            elif c == "'":
                j = src.find("'", self.i + 1)
                j = self.n if j < 0 else j
                buf.append(src[self.i + 1:j])
                quoted, self.i = True, j + 1
                shape.append('Q')
            elif c == '"':
                self.i += 1
                quoted = True
                shape.append('Q')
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
                    elif d == '$' and self.dollar(buf, shape):
                        subst = True
                    else:
                        buf.append(d)
                        self.i += 1
            elif c == '$':
                d = self.ch(self.i + 1)
                if d == '(':
                    buf.append(self.dollar_paren())
                    subst = True
                    shape.append('S')
                elif d == "'":     # $'...' with backslash escapes
                    j = self.i + 2
                    while j < self.n and src[j] != "'":
                        j += 2 if src[j] == '\\' else 1
                    buf.append(src[self.i + 2:j])
                    doubt = doubt or '\\' in src[self.i + 2:j]      # $'a\nb': the escapes are not decoded here
                    quoted, self.i = True, j + 1
                    shape.append('Q')
                elif self.dollar(buf, shape):
                    subst = True
                else:
                    buf.append(c)
                    shape.append(c)
                    self.i += 1
            elif c == '`':
                buf.append(self.backtick())
                subst = True
                shape.append('S')
            else:
                m = PLAIN_END.search(src, self.i)
                j = m.start() if m else self.n
                buf.append(src[self.i:j])
                shape.append(src[self.i:j])
                self.i = j
        w = {'text': ''.join(buf), 'raw': src[start:self.i], 'start': self.base + start + 1, 'quoted': quoted,
             'subst': subst}
        if '{' in w['raw'] and BRACE.search(''.join(shape)):
            w['brace'] = True
        if doubt:
            w['doubt'] = True
        return w
