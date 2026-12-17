# butlerwrap.py: put the fixed "confirm dangerous actions" lines before and after the text of a letter the user sends.
# The lines are in confirm.txt next to this file: the head, a line "---", the tail. They are the same in every letter,
# so a reader knows them and never takes them for what the user said this time. Used by mail_wrap (the user's own
# letters) and by whatever sends an answer in the user's name; letters a program sends are not wrapped.
import os

CONFIRM = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'confirm.txt')
CUT = '---'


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


def wrap(text, title_line=False, path=None):
    """text with the head before it and the tail after it. title_line: the first line of text is the letter's title
    and stays the first line (the head starts on line 2). A text that carries both already is given back as it is."""
    head, tail = parts(path)
    title, body = '', text
    if title_line:
        title, _, body = text.partition('\n')
    body = body.strip('\n')
    if body.startswith(head) and body.endswith(tail):
        inner = body
    else:
        inner = head + '\n\n' + (body + '\n\n' if body else '') + tail
    return (title + '\n' if title_line else '') + inner + '\n'
