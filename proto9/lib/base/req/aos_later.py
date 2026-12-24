# aos_later.py: "Programs to run later" in aos-spec/base/req (later.md, later-detail.md): a registered program is a string of
# words "<target> [argv...]", kept unreplaced; at each run the words of the shape $AOS_<..> or $AOS_<..>/... are replaced
# from the runner's own env; $$<..> stands for the text $<..>. Pure functions; the side that registers and runs one (agent llm, ...) says what a failure means.
import os, re

from aos_wire import LineError, argv_line, read_argv_line

_WORD = re.compile(r'\$([A-Za-z_][A-Za-z0-9_]*)(/.*)?', re.S)     # "Words with $": the whole word $name, or $name/...
_ESCAPED = re.compile(r'\$\$([A-Za-z_][A-Za-z0-9_]*)(/.*)?', re.S)     # ... $$name, $$name/...: the text with one $ less
# names whose value must be an absolute path, else the line cannot be called: AOS_LLM_KERNEL ("request-sending programs and
# $AOS_LLM_KERNEL" in aos-spec/llm/kernel/main-detail.md: absent, empty or not an absolute path)
ABSOLUTE = ('AOS_LLM_KERNEL',)
# names given only to the program at the moment it runs (tools, hooks, timer): not in the runner's own env, so not replaced
RUN_ONLY = ('AOS_AGENT_SELF', 'AOS_TIMER', 'AOS_HOOK_EVENT')


class CannotCall(ValueError):
    """The line cannot be called ("Cannot be called, and ran and failed"): the English says which word and why."""


def word_kind(w):
    """"Words with $": -> ('aos', name, rest) to be replaced, ('bad', name, rest) not replaced and so the line cannot be
    called, ('text', name, rest) for $$name[/...], which stands for the text $name[/...], or None: an ordinary word, taken
    literally ($1, a$B, ${B}, $B.txt, $$, $$1, a$$B)."""
    m = _ESCAPED.fullmatch(w)
    if m:
        return 'text', m.group(1), m.group(2) or ''
    m = _WORD.fullmatch(w)
    if not m:
        return None
    return ('aos' if m.group(1).startswith('AOS_') else 'bad'), m.group(1), m.group(2) or ''


def is_replaced(w):
    k = word_kind(w)
    return k is not None and k[0] == 'aos'


def bad_word_why(w):
    """English for a word of the not-replaced kind ($HOME/x, $USER)."""
    _, name, rest = word_kind(w)
    return (f'"{w}": ${name} is not replaced (only names starting with AOS_ are). To hand over the text itself, write '
            f'"${w}"; to hand over the value, write it out, or give the one running this line an env variable whose name '
            'starts with AOS_ and write that name')


def refused(words):
    """"Registered by a request": the first word of the not-replaced kind -> its English, or None."""
    for w in words:
        k = word_kind(w)
        if k and k[0] == 'bad':
            return bad_word_why(w)
    return None


def replace(words, env=None):
    """"Words with $" at the moment of a run: -> the words to run (only the one name at the start, once; the value is
    taken as written, not tidied). Raises CannotCall when there is no word, a word is of the not-replaced kind, a name is
    not in env or empty (or, for one in ABSOLUTE, not an absolute path), or target is not an absolute path after
    replacement."""
    env = os.environ if env is None else env
    if not words:
        raise CannotCall('there is no word in the line')
    out = []
    for w in words:
        k = word_kind(w)
        if k is None:
            out.append(w)
            continue
        kind, name, rest = k
        if kind == 'text':
            out.append(w[1:])
            continue
        if kind == 'bad':
            raise CannotCall(bad_word_why(w))
        v = env.get(name, '')
        if not v and name in RUN_ONLY:
            raise CannotCall(f'"{w}": {name} is given only to the program at the moment it runs, in its env; it is not '
                             f'replaced in the line: read ${name} inside the program instead (e.g. a small script)')
        if not v:
            raise CannotCall(f'"{w}": {name} is {"empty" if name in env else "not set"} in the env of the one running '
                             f'this line; give {name}=<value> to it when it starts (for a proc: kernel exec --env '
                             f'{name}=<value>)')
        if name in ABSOLUTE and not v.startswith('/'):
            raise CannotCall(f'"{w}": {name} is "{v}", not an absolute path; give {name}=<absolute path> to the one running '
                             f'this line when it starts (for a proc: kernel exec --env {name}=<absolute path>)')
        out.append(v + rest)
    if not out[0].startswith('/'):
        raise CannotCall(f'target "{words[0]}" is "{out[0]}" after replacement, not an absolute path')
    return out


def from_file(line, folder):
    """"Written in a file", one line of text: split as the first line is read (a piece starting with " is a JSON string),
    then a relative target is counted from folder; a replaced word is left as written. -> words; raises CannotCall when
    the line cannot be split, has no word at all (an empty file, or only blanks: later-detail.md), or target is the empty
    word "" (it would be taken as folder itself). A file that is not there is the caller's: no line is registered."""
    try:
        words = read_argv_line(line.strip())
    except LineError as e:
        raise CannotCall(f'the line cannot be split into words: {e}') from None
    if not words:
        raise CannotCall('there is no word in it (the file is empty or holds only blanks)')
    if words and words[0] == '':
        raise CannotCall('target is "", an empty word')
    if words and word_kind(words[0]) is None and not words[0].startswith('/'):
        words[0] = os.path.normpath(os.path.join(folder, words[0]))
    return words


def text(words):
    """Listing a registered program: the unreplaced words as one line of text would hold them (a word with a blank is a
    JSON string); pasted back into a file it reads as the same words."""
    return argv_line(words).decode().rstrip('\n')
