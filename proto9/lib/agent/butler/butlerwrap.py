# butlerwrap.py: put the fixed "confirm dangerous actions" lines before and after the text of a letter the user sends.
# The lines are in confirm.txt next to this file: the head, a line "---", the tail. They are the same in every letter,
# so a reader knows them and never takes them for what the user said this time. Used by mail_wrap (the user's own
# letters) and by whatever sends an answer in the user's name; letters a program sends are not wrapped. Who answers on the
# node picks the file (confirm): the user, or a name, or nobody said (confirm-named.txt, confirm-unsaid.txt).
import os
import re

CONFIRM = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'confirm.txt')
NAMED = os.path.join(os.path.dirname(CONFIRM), 'confirm-named.txt')
UNSAID = os.path.join(os.path.dirname(CONFIRM), 'confirm-unsaid.txt')
CUT = '---'
# a node whose kernel is itself a proc of another kernel: its root is .../kernel/procs/<K>/kernel/procs/<N>
NESTED = re.compile(r'/kernel/procs/[^/]+/kernel/procs/[^/]+$')


def answers(root, env=None):
    """Who answers on the node at root -> '' the user, a name, or None (its kernel does not say)."""
    w = ' '.join((os.environ if env is None else env).get('AOS_USER_ANSWERS', '').split())[:100]
    if w:
        return '' if w == 'user' else w
    return None if NESTED.search(os.path.normpath(root)) else ''


def confirm(root, env=None):
    """-> (head, tail) for a letter of the node at root; raises as parts does."""
    w = answers(root, env)
    if w == '':
        return parts()
    head, tail = parts(UNSAID if w is None else NAMED)
    head = head.replace('{node}', root)
    return head if w is None else head.replace('{name}', w), tail


def parts(path=None):
    """-> (head, tail) of the confirm file; raises OSError when it cannot be read, ValueError when it has no "---" line
    or one side is empty."""
    with open(path or CONFIRM, encoding='utf-8') as fh:
        lines = fh.read().split('\n')
    if CUT not in lines:
        raise ValueError(f'{path or CONFIRM}: no line "{CUT}" between the head and the tail')
    i = lines.index(CUT)
    head, tail = '\n'.join(lines[:i]).strip(), '\n'.join(lines[i + 1:]).strip()
    if not head or not tail:
        raise ValueError(f'{path or CONFIRM}: the head or the tail is empty')
    return head, tail


def wrap(text, title_line=False, path=None, pair=None, always=False):
    """text with the head before it and the tail after it. title_line: the first line of text is the letter's title
    and stays the first line (the head starts on line 2). A text that carries both already is given back as it is.
    pair: (head, tail) in place of the file's (confirm). always: wrap it even then: words that may be another's choice
    (a recommended key) must not pass for the fixed lines."""
    head, tail = pair or parts(path)
    title, body = '', text
    if title_line:
        title, _, body = text.partition('\n')
    body = body.strip('\n')
    if not always and body.startswith(head) and body.endswith(tail):
        inner = body
    else:
        inner = head + '\n\n' + (body + '\n\n' if body else '') + tail
    return (title + '\n' if title_line else '') + inner + '\n'
