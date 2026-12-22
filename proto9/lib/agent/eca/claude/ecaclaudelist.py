# ecaclaudelist: the claude level's own list (X eca claude ext ls|add|rm), its register, and when compact applies.
import os

import aos_lib as L
import extdom as D
from ecaclaudebase import COMPACT, KNOWN, LEVEL, NAME, path, source_of, warn


def register(root):
    """X/eca/claude/meta.json, read only (no folder made) -> the doc or None (not there, or written wrong)."""
    return D.read_meta(os.path.join(root, 'eca', NAME, 'meta.json'))[0] if root else None


def compact_off(doc):
    """compact.md "compact is on by default": off only when the register has it taken off ("ext-deleted"; an "ext" that
    lists it, a hand edit, counts as on)."""
    if not isinstance(doc, dict) or COMPACT not in D.names_of(doc.get('ext-deleted')):
        return False
    return not (isinstance(doc.get('ext'), list) and COMPACT in D.names_of(doc['ext']))


def compact_on(root):
    return bool(root) and not compact_off(register(root))


def compact_why(cli, flags):
    """compact.md "compact is on by default": why the compact item cannot be the CLI's own /compact on an eca carrying
    claude whose llm runs `cli` with `flags` (ecalib.split_llm of the line as run now) -> '' when it can."""
    if not cli:
        return 'its llm is not eca-llm claude (or cannot be run now)'
    if cli != 'claude':
        return f'its CLI is {cli}, not Claude Code'
    if own_settings(flags):
        return 'the llm line has its own --settings (the PostCompact hook that brings the summary back cannot be attached)'
    return ''


def level(root, S=None):
    """The claude level's own list -> (names, register doc or None when it cannot be written, its path, warnings). The
    register X/eca/claude/meta.json when it has one; else (its first start) S/eca/claude/meta.json's less what was taken
    off before ("ext-deleted" kept), registered now. compact, carried by default, is not in names unless listed."""
    p = path(root, 'meta.json')
    doc, bad = D.read_meta(p)
    if doc is not None and any(k in doc for k in ('ext', 'ext-original', 'ext-added')):
        raw, ws = D.carried(doc), []
        names = raw
    else:
        S = S or source_of(root)
        raw, ws = D.read_ext(os.path.join(S, 'eca', NAME), NAME) if S else ([], [])
        names = [n for n in raw if n not in D.names_of((doc or {}).get('ext-deleted'))]
        if not bad:          # not there, or another writer's keys only (or something taken off alone): registered now
            doc = dict(doc or {}, **D.first_doc([n for n in names if n in KNOWN]))
            if S:
                D.write_meta(p, doc)
    return [n for n in names if n in KNOWN], (None if bad else doc), p, bad + ws + D.unknown(KNOWN, NAME, raw)


def items(root, S=None):
    """What the claude level carries now: its list, and compact unless taken off."""
    if not root:
        return []
    names, doc = level(root, S)[:2]
    return names + ([COMPACT] if COMPACT not in names and not compact_off(doc) else [])


def ext_call(root, S, argv, out, carried, why=''):
    """X eca claude ext ls | add <name> | rm <name> ("Items at the claude level" in main): counts from the next start of
    the CLI, so taking one on or off is only registering it. help is answered first, carried or not. carried: the
    agent's claude_on; not carried: exit 2, nothing done. why: compact_why, said after ls when compact is listed."""
    rc = L.help_at(argv, D.HELP, out, 'eca claude ext')      # "help" in aos-spec/base/call
    if rc is not None:
        return rc
    if not carried:
        out.write('error: eca claude: this eca does not carry claude ("X eca ext ls" has no claude; "X eca ext add '
                  'claude" takes it on); nothing done\n')
        return 2
    names, doc, p, ws = level(root, S)
    for w in ws:
        warn(root, 'eca claude', w)
    lst = D.ExtList(LEVEL, KNOWN, lambda: names, meta=(p, doc) if doc is not None else None,
                    defaults=lambda: [COMPACT], reg=p)      # compact.md "compact is on by default"
    rc = lst.call(argv, out)
    if rc == 0 and argv == ['ls'] and why and COMPACT in lst.names():
        out.write(f'warning: compact does not apply here: {why}; agent compact writes the summary itself\n')
    return rc




def own_settings(flags):
    """main details: the llm line carries its own settings file (--settings)."""
    return any(f == '--settings' or f.startswith('--settings=') for f in flags)
