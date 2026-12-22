# oaimask.py: a key masked as *** in a text that may be JSON, where it stands and inside any string once decoded (an
# escape such as "abc\u003123" hides it from a plain replace). Used by oaicli (an upstream's error body) and the llm
# kernel (llmksend: all a model's side prints); "Masking keys" in aos-spec/llm/kernel/key.
import json, re

# A JSON string as it stands, quotes and escapes in it. One with no closing quote runs to the end of the text (a
# backslash last too): it is matched once, so the scan stays linear; it does not decode, so it is never let through.
# Possessive (Python 3.11 and on): nothing kept to go back to, a 10 MB string takes no more memory than itself (the
# plain "(?:[^"\\]|\\.)*" kept about 120 bytes for each character). Before 3.11 the same matches, unrolled: memory
# for each escape, not each character.
try:
    STR_RE = re.compile(r'"(?:[^"\\]++|\\.)*+(?:"|\\?\Z)', re.S)
except re.error:
    STR_RE = re.compile(r'"[^"\\]*(?:\\.[^"\\]*)*(?:"|\\?\Z)', re.S)
TOK_RE = re.compile(STR_RE.pattern + r'|-?[0-9][-+.0-9eE]*', re.S)      # a string, or a number outside them
# The names of the reply's own fields ("stdout" in aos-spec/llm, "Five extra usage keys" in aos-spec/agent/tokens, media): the same in
# every reply, so nothing is hidden by masking them, and without them the reply cannot be read (a key file holding just "x").
NAMES = ('text', 'calls', 'id', 'name', 'args', 'usage', 'in', 'out', 'cached', 'cache_read', 'cache_write', 'fresh', 'turns', 'ctx', 'media',
         'path', 'mime')
NAME_RE = re.compile(r'"(?:%s)"(?=[ \t\r\n]*:)' % '|'.join(NAMES))
DEEP = json.dumps('(reply not shown: too deeply nested to mask its key)')
BROKE = json.dumps('(reply not shown: its key stood outside its strings, where *** would break the JSON)')


def is_json(s):
    """-> True (JSON), False (not), None (maybe: too deeply nested for the reader). Numbers are not made into numbers
    (a 5000-digit one is no error), so only the shape of the text counts."""
    try:
        json.loads(s, parse_int=str, parse_float=str, parse_constant=str)
        return True
    except ValueError:
        return False
    except RecursionError:
        return None


def mask(s, key):
    """The key as *** ("Masking keys" in aos-spec/llm/kernel/key): where it stands as it is, and inside any string of a
    JSON text once decoded. Whether the text is JSON is judged on it as it came, before anything is masked. In a JSON
    text each string (or object key) that holds it, as it stands or once decoded, is put back in its place masked;
    nothing else of the text changes (numbers, blanks, a key twice in one object: each string is looked at where it
    stands, nothing is read into a dict). A masked string keeps non-ASCII as it is, unless a lone surrogate is in it
    (then every one as \\u....). Outside the strings, a number holding the key becomes a string, masked ("9***7"), so
    the text stays JSON; any other hit there (true, or across two numbers) leaves nothing of it going out (one line
    saying so). Text that is not JSON gets the plain replace. A text too deeply nested for the reader is looked at the
    same way (a hit outside its strings left after its numbers: that one line too); an escape in it that is not in a
    string that decodes leaves nothing of it going out (one line saying so): never a hidden key. (A key holds no
    blank, " or \\: key_bad in oaicli.) The reply's own field names (NAMES) are left as they are."""
    if '\\' not in s and key not in s:     # no escape: each string decodes to what stands, and the key is not there
        return s
    ok = is_json(s)
    if ok is False:
        return s.replace(key, '***')
    bad = []

    def one(m):
        t = m.group(0)
        if ok and NAME_RE.match(s, m.start()):
            return t
        if '\\' not in t:
            return t.replace(key, '***')
        try:
            x = json.loads(t)
        except ValueError:
            bad.append(t)
            return t.replace(key, '***')
        if key in x:
            x = x.replace(key, '***')
            t = json.dumps(x, ensure_ascii=False)
            try:
                t.encode('utf-8')
            except UnicodeEncodeError:
                t = json.dumps(x)
        return '"***"' if key in t else t     # the key standing across an escape ("\\nabc" for "nabc")
    out = STR_RE.sub(one, s)
    if ok is None and (bad or '\\' in STR_RE.sub('', s)):     # an escape outside the strings, or in one that does
        return DEEP                                            # not decode, could hide the key: not shown
    if key in NAME_RE.sub('', out):          # outside the strings now: in a number it becomes a string; anything else, BROKE
        def num(m):
            t = m.group(0)
            return t if t[0] == '"' or key not in t else json.dumps(t.replace(key, '***'))
        out = TOK_RE.sub(num, out)
        if key in NAME_RE.sub('', out):      # JSON, or too deep to tell (then it may be): *** there could break it, so none of it
            return BROKE
    return out
