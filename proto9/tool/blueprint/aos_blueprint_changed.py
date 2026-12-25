"""aos_blueprint_changed: asks the running tree: 'aos' calls, 'kernel ls -j', the ext lists, and what was changed on an agent after it was started.

What was changed is asked of the agent itself, read only: 'X src diff' (llm line, prompt, tools, hooks, ext names against its
source folder), 'X agent timer ls -j', 'X agent goal', 'X cwd'. Only names come out: never a prompt, an llm line, a hook's or
timer's words (they may hold a key or its path). The text of a short goal does, since proc(goal=) holds it openly.
"""
import json
import os
import subprocess
from dataclasses import dataclass, field

from aos_blueprint import ROOT_LEVEL

CALL_TIMEOUT = 60      # s: one 'aos req' call; 'kernel exec' answers once the proc has started
NO_ANSWER = 124        # exit code given back when aos did not answer within CALL_TIMEOUT (as timeout(1) does)
GOAL_MAX = 120         # characters of a goal written out; a longer one, or one of several lines, is only named
NAMES_MAX = 12         # names listed of one kind; the rest is counted
GOAL_ITEMS = ('agent tools goal_done', 'agent hook done goal_remind')      # 'goal set' registers these itself, 'goal clear' removes them
GOAL_DEFAULTS = {'nudges': '3', 'max': 'none'}     # 'goal set' without -n and -m; proc(goal=) has no word for others


def aos(home, words, stdin=''):
    """Run $AOS_HOME/bin/aos with words, stdin as given (never the caller's). -> (exit code, stdout and stderr joined, stripped)."""
    try:
        r = subprocess.run([os.path.join(home, 'bin', 'aos')] + list(words), capture_output=True, text=True,
                           timeout=CALL_TIMEOUT, input=stdin)
    except subprocess.TimeoutExpired:
        return NO_ANSWER, f'no answer in {CALL_TIMEOUT} s'
    return r.returncode, (r.stdout + r.stderr).strip()


def kernel_ls(home, k):
    """-> ({proc id: the object of 'kernel ls -j'}, '') or (None, why): the procs under the kernel at root k."""
    rc, out = aos(home, ['req', k, 'kernel', 'ls', '-j'])
    if rc != 0:
        return None, f'{k}: kernel ls -j failed (exit {rc}): {out}'
    procs = {}
    for line in out.splitlines():
        try:
            o = json.loads(line)
        except json.JSONDecodeError:
            return None, f'{k}: kernel ls -j printed a line that is not JSON: {line}'
        i = o.get('id') if isinstance(o, dict) else None
        if not isinstance(i, str) or i in ('', '.', '..') or '/' in i or not i.isprintable():      # the reply may be anyone's: an id is one folder
            return None, f'{k}: kernel ls -j named a proc whose id is not one plain folder name: {json.dumps(i)[:200]}'
        procs[i] = o
    return procs, ''


def read_meta(x, level):
    """-> the object in the instance's meta.json of that level ('.' or a domain), or None when not there or unreadable."""
    path = os.path.join(x, 'meta.json') if level == ROOT_LEVEL else os.path.join(x, *level.split('/'), 'meta.json')
    try:
        with open(path, encoding='utf-8') as f:
            meta = json.load(f)
    except (OSError, json.JSONDecodeError):
        return None
    return meta if isinstance(meta, dict) else None


def read_ext(x, level):
    """-> the "ext" list of that level's meta.json in the instance, or None."""
    ext = (read_meta(x, level) or {}).get('ext')
    return ext if isinstance(ext, list) else None


@dataclass
class Changed:
    """What differs on a running agent from a proc started anew from its source folder; names only."""
    names: dict = field(default_factory=dict)  # 'llm' | 'llm-timeout' | 'system' -> []; 'tools' | 'hooks' | 'timers'
    #                                            -> ['+name' (there now, new or replaced) | '-name' (gone)]; 'goal' -> flags given
    ext: list = field(default_factory=list)    # (level, name, there now): ext names that differ from the source's
    newer: int = 0                             # items only the source changed since: the agent still has the old one
    cwd: object = None                         # str: its cwd now; None: not asked or not told
    goal: object = None                        # str: the text of its goal, when it has one that is not done
    why: str = ''                              # not '': the agent did not answer this request; the rest was not asked


def carries_agent(x):
    """-> whether the proc x is an agent, so that it takes the requests changed() sends."""
    return 'agent' in (read_ext(x, ROOT_LEVEL) or [])


def changed(home, x, target):
    """Ask the running agent x (target: its source folder) what is not as its source has it. -> Changed. Changes nothing."""
    c = Changed()

    def ask(*words):
        if c.why:
            return ''
        rc, out = aos(home, ['req', x, *words])
        if rc != 0:
            c.why = ' '.join(words)
        return out if rc == 0 else ''

    goal = ask('agent', 'goal') if 'goal' in (read_ext(x, 'agent') or []) else ''
    _goal(c, goal)
    items = [line.split(' ', 1) for line in ask('src', 'diff').splitlines() if ' ' in line]
    c.newer = sum(how == 'take' for how, _ in items)
    items = [words for how, words in items if how in ('keep', 'conflict') and not (goal and words in GOAL_ITEMS)]
    tools = set()
    if any(i.startswith('agent tools ') for i in items):
        tools = {line.split('\t')[0] for line in ask('agent', 'tools', 'ls').splitlines()}
    hooks = set()
    if any(i.startswith('agent hook ') for i in items):
        hooks = {' '.join(line.split('\t')[:2]) for line in ask('agent', 'hook', 'ls', '-a').splitlines()}
    if c.why:       # without those lists an item cannot be told added from gone
        return c
    for words in items:
        _item(c, x, words, tools, hooks)
    _timers(c, ask('agent', 'timer', 'ls', '-j'), target)
    now = ask('cwd')
    c.cwd = now if now.startswith('/') and now.isprintable() else None
    return c


def _item(c, x, words, tools, hooks):
    """Put one item of 'src diff' ("Following the source" in aos-spec/agent/main/restart) in c, by its words."""
    w = words.split(' ')
    if words.startswith('agent tools '):
        name = words[len('agent tools '):]
        c.names.setdefault('tools', []).append(('+' if name in tools else '-') + name)
    elif words.startswith('agent hook '):
        name = words[len('agent hook '):]
        c.names.setdefault('hooks', []).append(('+' if name in hooks else '-') + name.replace(' ', '/', 1))
    elif len(w) >= 2 and w[-2] == 'ext':
        level = '/'.join(w[:-2]) or ROOT_LEVEL
        c.ext.append((level, w[-1], w[-1] in (read_ext(x, level) or [])))
    else:
        c.names[words.removeprefix('agent ')] = []


def _timers(c, text, target):
    """Timers added by hand, and repeating ones of the source's file that are gone (one that runs once goes by itself)."""
    if c.why:
        return
    have, names = {}, []
    for line in text.splitlines():
        try:
            t = json.loads(line)
            have[str(t['name'])] = t.get('source')
        except (ValueError, KeyError, TypeError):
            continue
    names += [f'+{n}' for n, source in have.items() if not source]
    try:
        with open(os.path.join(target, 'agent', 'timer', 'timers.json'), encoding='utf-8') as f:
            wanted = json.load(f)
        names += [f'-{n}' for n, t in wanted.items() if 'every' in t and n not in have]
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    if names:
        c.names['timers'] = names


def _goal(c, text):
    """The goal 'X agent goal' prints: '<key>: <value>' lines, the last one 'goal: <text>', which may go on over more lines."""
    head, found, goal = ('\n' + text).partition('\ngoal: ')
    keys = dict(line.split(': ', 1) for line in head.splitlines() if ': ' in line)
    if not found or keys.get('status') == 'done':
        return
    c.goal = goal
    odd = [k for k in ('nudges', 'max', 'check') if keys.get(k, GOAL_DEFAULTS.get(k)) != GOAL_DEFAULTS.get(k)]
    if odd:
        c.names['goal'] = odd


def short_goal(goal):
    """-> whether the goal is written out where it is named: one line, not long."""
    return len(goal) <= GOAL_MAX and goal.isprintable()


def words_of(c):
    """-> the changed items in words, 'system, tools +a -b, timers +c'; '' when there are none."""
    out = []
    for kind, names in c.names.items():
        more = [f'and {len(names) - NAMES_MAX} more'] if len(names) > NAMES_MAX else []
        out.append(' '.join([kind] + names[:NAMES_MAX] + more))
    return ', '.join(out)


ASK = {'llm': 'llm', 'llm-timeout': 'llm timeout', 'system': 'system', 'tools': 'tools ls', 'hooks': 'hook ls -a', 'timers': 'timer ls',
       'goal': 'goal'}


def how_to_see(c, x='X'):
    """-> the requests that print those items in full."""
    asks = [ASK.get(kind, kind) for kind in c.names]
    return f"'aos req {x} agent {asks[0]}' prints it" if len(asks) == 1 else f"see 'aos req {x} agent' {' | '.join(asks)}"
