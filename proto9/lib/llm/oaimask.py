# oaimask.py: a key masked as *** in a text that may be JSON, where it stands and inside any string once decoded (an
# escape such as "abc\u003123" hides it from a plain replace). Used by oaicli (an upstream's error body) and the llm
# kernel (llmksend: all a model's side prints); "Masking keys" in aos-spec/llm/kernel/key.
import json, re

# A JSON string as it stands, quotes and escapes in it. One with no closing quote runs to the end of the text (a
# backslash last too): it is matched once, so the scan stays linear; it does not decode, so it is never let through.
STR_RE = re.compile(r'"(?:[^"\\]|\\.)*(?:"|\\?\Z)', re.S)
DEEP = json.dumps('(reply not shown: too deeply nested to mask its key)')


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
    JSON text once decoded. In a JSON text each string (or object key) that holds it once decoded is put back in its
    place masked; nothing else of the text changes (numbers, blanks, a key twice in one object: each string is looked
    at where it stands, nothing is read into a dict). A masked string keeps non-ASCII as it is, unless a lone surrogate
    is in it (then every one as \\u....). Text that is not JSON stays as it is. A text too deeply nested for the reader
    is looked at the same way; an escape in it that is not in a string that decodes leaves nothing of it going out
    (one line saying so): never a hidden key."""
    s = s.replace(key, '***')
    if '\\' not in s:         # no escape: each string decodes to what stands, already masked
        return s
    ok = is_json(s)
    if ok is False:
        return s
    bad = []

    def one(m):
        t = m.group(0)
        if '\\' not in t:
            return t
        try:
            x = json.loads(t)
        except ValueError:
            bad.append(t)
            return t
        if key not in x:
            return t
        x = x.replace(key, '***')
        y = json.dumps(x, ensure_ascii=False)
        try:
            y.encode('utf-8')
        except UnicodeEncodeError:
            y = json.dumps(x)
        return y
    out = STR_RE.sub(one, s)
    if ok is None and (bad or '\\' in STR_RE.sub('', s)):     # an escape outside the strings, or in one that does
        return DEEP                                            # not decode, could hide the key: not shown
    return out
