# ecaclaude.py: the claude extension of an eca (aos-spec/agent/eca/claude): the settings of each CLI start; its level's list is ecaclaudelist.py.
# Whether an eca carries claude is the agent's one test (agentclaude.claude_on: listed at the eca level, or by default on
# Claude Code and not taken off, main "Claude Code ecas carry claude by default"), handed here as an argument (the
# screen) or to eca-llm as its own flag --claude-carried (a round off screen); nothing here reads it from the registers.
# The claude level has its own list (X eca claude ext ls|add|rm; items memory, compact), registered in
# X/eca/claude/meta.json, read from S/eca/claude/meta.json on its first start ("Items at the claude level" in main);
# compact is carried unless taken off ("ext-deleted" in that register; compact.md "compact is on by default").
# Each start of the CLI (a round off screen: eca-llm with ecaclaudellm.py; the screen: ecaa2a.write_settings) gets one
# settings file of this agent written from S and X ("aos declares, the CLI does"): auto memory off, or on in
# X/eca/claude/memory/ with the memory item (memory.md); the inbox refused off screen and in a screen without eca-a2a ("The inbox is only for eca-a2a" in keep.md);
# teammates in-process (keep.md details); S/eca/claude/hooks.json merged after eca's own hooks (hook.md; unreadable:
# Blocked, the CLI is not started); the skills of S/eca/claude/skills/ as the plugin X/eca/claude/plugin/ (skills.md);
# and ecaclaudehook.py on SessionStart, Stop, StopFailure, PostCompact (the three events, hook.md). Nothing of the user's
# own settings is written ("The user's own settings are left alone").
import os
import shlex
import shutil

import aos_json
from ecaclaudebase import (AOS, COMPACT, EMIT_S, HOOK, HOOK_EVENTS, KNOWN, LEVEL, NAME, PLUGIN, PLUGIN_ENV,    # noqa: F401
                           PLUGIN_NAME, Blocked, cdir, drop, emit, now, path, read_json, source_of, warn, write_json)
# moved to ecaclaudebase; callers still reach them as ecaclaude.<name>
from ecaclaudelist import compact_off, compact_on, compact_why, ext_call, items, level, own_settings, register  # noqa: F401
# moved to ecaclaudelist; callers still reach compact_why, ext_call as ecaclaude.<name>


def source_hooks(S):
    """S/eca/claude/hooks.json: the "hooks" part of a Claude Code settings file; none: {}; unreadable: Blocked."""
    p = os.path.join(S, 'eca', NAME, 'hooks.json') if S else ''
    if not p or not os.path.lexists(p):
        return {}
    try:
        with open(p, encoding='utf-8') as fh:
            d = aos_json.load(fh)
    except (OSError, ValueError) as e:
        raise Blocked(f'{p}: cannot read it as JSON ({e}); the CLI was not started (its hooks could not be attached)')
    if not isinstance(d, dict) or not all(isinstance(v, list) for v in d.values()):
        raise Blocked(f'{p}: not a JSON object of event -> list of hook groups; the CLI was not started (its hooks could '
                      'not be attached)')
    return d


def same_tree(a, b):
    """Do the folders a and b hold the same files with the same bytes?"""
    def files(top):
        got = {}
        for d, _, names in os.walk(top):
            for n in names:
                with open(os.path.join(d, n), 'rb') as fh:
                    got[os.path.relpath(os.path.join(d, n), top)] = fh.read()
        return got
    try:
        return os.path.isdir(b) and files(a) == files(b)
    except OSError:
        return False


def plugin(root, S, who):
    """skills.md: S/eca/claude/skills/<name>/ copied into the plugin X/eca/claude/plugin/ for this start; one that holds them
    already is left as it is (a CLI that stays reads it). -> its path, or
    '' (no skills: not an error; a copy that fails: one warning line, no skills this start)."""
    src, dst = os.path.join(S, 'eca', NAME, 'skills') if S else '', path(root, PLUGIN)
    try:
        if src and os.path.isdir(src) and same_tree(src, os.path.join(dst, 'skills')):
            return dst
        shutil.rmtree(dst, ignore_errors=True)
        if not src or not os.path.isdir(src):
            return ''
        os.makedirs(os.path.join(dst, '.claude-plugin'))
        write_json(os.path.join(dst, '.claude-plugin', 'plugin.json'),
                   {'name': PLUGIN_NAME, 'description': 'the skills of this aos agent (written at each start; do not edit)'})
        shutil.copytree(src, os.path.join(dst, 'skills'))
    except OSError as e:
        warn(root, who, f'the skills in {src} were not handed to the CLI ({e.strerror or e})')
        shutil.rmtree(dst, ignore_errors=True)
        return ''
    return dst


def merge(root, doc, a2a, offscreen, who):
    """Fill a settings doc of this agent (eca's own hooks already in doc["hooks"]) for one start of the CLI. Raises
    Blocked when S/eca/claude/hooks.json cannot be read."""
    S = source_of(root)
    extra = source_hooks(S)
    its = items(root, S)
    if 'memory' in its:      # memory.md "The memory item"
        mem = path(root, 'memory')
        os.makedirs(mem, exist_ok=True)
        doc.update(autoMemoryEnabled=True, autoMemoryDirectory=mem)
    else:                    # memory.md "Auto memory is off by default"
        doc['autoMemoryEnabled'] = False
    if offscreen or not a2a:
        doc['crossSessionInbound'] = 'refuse'
    doc['teammateMode'] = 'in-process'
    hooks = doc.setdefault('hooks', {})
    cmd = shlex.quote(HOOK) + ' ' + shlex.quote(root) + (' a2a' if a2a and not offscreen else '')
    for ev in HOOK_EVENTS:      # off the CLI's path (setsid -f): Claude Code -p ends, and ends a hook still running, right
        # after StopFailure (seen with 2.1.348); PostCompact's summary is read as soon as the CLI ends: waited for
        c = cmd if ev == 'PostCompact' else f'setsid -f {cmd} >/dev/null 2>&1'
        hooks.setdefault(ev, []).append({'hooks': [{'type': 'command', 'command': c}]})
    for ev, groups in extra.items():
        hooks.setdefault(ev, []).extend(groups)
    plug = plugin(root, S, who)
    if plug and os.environ.get(PLUGIN_ENV):
        warn(root, who, f'{PLUGIN_ENV} is set in the environment already; the skills of S/eca/claude/skills were not '
                        'handed to the CLI')
    elif plug:
        doc['env'] = dict(doc.get('env') or {}, **{PLUGIN_ENV: plug})
    return doc


def screen_merge(root, doc, a2a, cl):
    """ecaa2a: the settings of a screen (doc as eca-a2a wrote it), with claude's when the eca carries it (cl: the agent's
    claude_on). A lost conversation is seen to before this (agenteca.screen_make: ecaclaudellm.screen_session)."""
    if not cl:
        return doc
    return merge(root, doc, a2a, False, 'eca open')
