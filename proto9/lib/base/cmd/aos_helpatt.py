# aos_helpatt.py: what aos help says of a tool and of the programs attached under X, read and never run: a tool's line from its tooldef.json, one line for each X/<name> with an exec metatable.
# "aos help" in aos-spec/base/cmd/help; "What is not called with words" in aos-spec/base/call (a tool takes no words).
import json
import os
import shlex

import aos_aspect
import aos_mt

TOOLDEF = 'tooldef.json'


def first_sentence(s):
    s = ' '.join(str(s).split())
    i = s.find('. ')
    return s[:i + 1] if i >= 0 else s


def tool_desc(d):
    """The first sentence of a tool's description, from its tooldef.json (it is not run: a tool takes no words, "What
    is not called with words" in base/call)."""
    try:
        with open(os.path.join(d, TOOLDEF), 'rb') as fh:
            return first_sentence(json.loads(fh.read(aos_mt.META_MAX).decode('utf-8')).get('description', ''))
    except (OSError, ValueError, AttributeError):
        return '(its tooldef.json cannot be read)'


def tool_row(d):
    return '(no words; JSON on stdin)', '%s (a tool; all of it: aos read %s)' % (tool_desc(d), os.path.join(d, TOOLDEF))


def is_tool(d):
    return os.path.isfile(os.path.join(d, TOOLDEF))


def attached_lines(x, env):
    """One line for each X/<name> that has an exec metatable, sorted by name: a tool says its description, another program
    says how to ask it. The names: listing X, and the names in X/meta.json's "ext" list (a mount does not list its
    aspect folders, but finds them by name)."""
    out = []
    try:
        names = os.listdir(x)
    except OSError:
        return ''
    names = sorted(set(names) | set(aos_aspect.ext_names(x)))
    for n in names:
        d = os.path.join(x, n)
        if not n or n.startswith('.') or '/' in n or not os.path.isdir(d) or not aos_mt.find_mt(d, 'exec', env):
            continue
        if is_tool(d):
            out.append('%s\t%s (a tool)\n' % (n, tool_desc(d)))
        else:
            out.append('%s\ta program attached here; ask: aos help %s\n' % (n, shlex.join([x, n])))
    return ''.join(out)
