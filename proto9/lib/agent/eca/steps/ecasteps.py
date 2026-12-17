# ecasteps.py: eca-steps-view's work, the steps event file of an eca turned into the view, one line a step.
# X/eca/steps/events.jsonl (one line per hook call, written by ./eca-steps-hook;
# events.1.jsonl before it) is turned into X/eca/steps/view.jsonl: one line a step (a PreToolUse and its PostToolUse,
# paired by session and tool_use_id) saying what it read, wrote, ran and asked (an aos req, a letter, a subagent),
# each item sure true|false; a step it cannot read says unknown and why (any error while reading one step, too: the
# other steps go on). A step whose PreToolUse line is gone (older than the events kept) is unknown: the line after the
# tool has no input ("The steps event file" in aos-spec/agent/eca/events). The same events give the same bytes every
# time (nothing of the clock, keys sorted). How each tool is read: TOOLS below; Bash: ecastepsrun.
import json
import os

import ecastepsbash as B
from ecastepsrun import ARG_MAX, bash  # noqa: F401 (bash: ecasteps.bash for the tests)

EVENTS, OLD, VIEW, VIEW_OLD = 'events.jsonl', 'events.1.jsonl', 'view.jsonl', 'view.1.jsonl'
VIEW_MAX = 16 * 1024 * 1024       # bytes of view.jsonl; what is older goes to view.1.jsonl (as much again), the rest out
COMMAND_MAX = 65536               # a Bash command longer than this (the hook keeps 4 KiB) is not read
CUT = '...[cut]'                  # what eca-steps-hook puts after a string it cut
NONE = set('TodoWrite WebFetch WebSearch ToolSearch ExitPlanMode EnterPlanMode AskUserQuestion TaskOutput BashOutput '
           'KillShell KillBash'.split())     # tools that read and write no local file
FILE_TOOLS = {'Read': ('read', 'file_path'), 'Write': ('wrote', 'file_path'), 'Edit': ('wrote', 'file_path'),
              'MultiEdit': ('wrote', 'file_path'), 'NotebookEdit': ('wrote', 'notebook_path')}
AGENT_TOOLS = ('Agent', 'Task')
STEP_KEYS = ('session_id', 'transcript_path', 'tool_use_id', 'cwd')
NAMES = ('session_id', 'tool_use_id', 'tool_name', 'cwd', 'transcript_path')     # must be a string or a number
SCALAR = (str, int, float, bool, type(None))


def is_cut(s):
    return isinstance(s, str) and s.endswith(CUT)


def translate(tool, ti, cwd, cut):
    """-> {read, wrote, ran, asked} or {unknown: why} for one tool call with input ti."""
    if not isinstance(ti, dict):
        return {'unknown': 'the input was cut whole' if cut else 'no tool_input object'}
    out = {'read': [], 'wrote': [], 'ran': [], 'asked': []}
    if tool in FILE_TOOLS:
        kind, key = FILE_TOOLS[tool]
        f = ti.get(key)
        if not isinstance(f, str) or not f or is_cut(f):
            return {'unknown': '%s without a %s' % (tool, key) + (' (the input was cut)' if is_cut(f) else '')}
        out[kind].append({'path': B.join(cwd, f) if (cwd or f.startswith('/')) else f, 'by': tool,
                          'sure': f.startswith('/') or bool(cwd)})
    elif tool in ('Glob', 'Grep'):
        d = ti.get('path') or cwd
        if not isinstance(d, str) or is_cut(d) or is_cut(ti.get('pattern')):
            return {'unknown': '%s: no path and no cwd, or the input was cut' % tool}
        out['read'].append({'path': B.join(cwd, d), 'by': '%s %s' % (tool, str(ti.get('pattern', ''))[:ARG_MAX]),
                            'what': 'names' if tool == 'Glob' else 'content', 'sure': True})
    elif tool == 'Bash':
        cmd = ti.get('command')
        if not isinstance(cmd, str):
            return {'unknown': 'Bash without a command'}
        if is_cut(cmd) or '_cut' in ti:
            return {'unknown': 'the command was cut (longer than the hook keeps): not read'}
        if len(cmd) > COMMAND_MAX:
            return {'unknown': 'the command is longer than %d characters: not read' % COMMAND_MAX}
        return bash(cmd, cwd)
    elif tool in AGENT_TOOLS:
        out['asked'].append({'to': 'subagent:' + str(ti.get('subagent_type') or 'general-purpose'), 'via': tool,
                             'what': str(ti.get('description') or '')[:ARG_MAX], 'sure': True})
    elif tool.endswith('__mail_send'):
        to = ti.get('to')
        out['asked'].append({'to': to if isinstance(to, str) and to else '(reply: its sender)', 'via': 'mail',
                             'what': str(ti.get('title') or '')[:ARG_MAX], 'sure': isinstance(to, str) and bool(to)})
    elif tool not in NONE:
        return {'unknown': 'no rule for the tool ' + tool}
    return out


def load(paths):
    """-> (events in file order, number of lines that are not a JSON object). A field of NAMES that is not a string or
    a number is taken out (named in bad_fields)."""
    evs, bad = [], 0
    for f in paths:
        try:
            fh = open(f, 'rb')
        except OSError:
            continue
        with fh:
            for line in fh:
                try:
                    d = json.loads(line)
                except Exception:      # noqa: BLE001 -- not JSON, too deep, ...: a bad line
                    d = None
                if isinstance(d, dict) and isinstance(d.get('hook'), str):
                    wrong = [k for k in NAMES if k in d and not isinstance(d[k], (str, int, float)) and d[k] is not None]
                    for k in wrong:
                        del d[k]
                    if wrong:
                        d['bad_fields'] = wrong
                    evs.append(d)
                elif line.strip():
                    bad += 1
    return evs, bad


def steps(evs):
    """Pair each PreToolUse with its PostToolUse (same session and tool_use_id) -> the view's lines (dicts)."""
    out, open_ = [], {}
    last = {}      # session -> index of its last event
    for k, e in enumerate(evs):
        last[e.get('session_id')] = k
    for k, e in enumerate(evs):
        key = (e.get('session_id'), e.get('tool_use_id'))
        if e['hook'] == 'PreToolUse' or key not in open_ or e.get('tool_use_id') is None:
            st = {'pre': None, 'post': None, 'k': k}
            if e['hook'] == 'PreToolUse':
                st['pre'] = e
                if e.get('tool_use_id') is not None:
                    open_[key] = st
            else:
                st['post'] = e
            out.append(st)
        else:
            open_.pop(key)['post'] = e
    return [safe_line(n, st, last) for n, st in enumerate(out, 1)]


def safe_line(n, st, last):
    """line(), but an error in it (RecursionError and all, MemoryError not) makes that step unknown, not the view."""
    try:
        return line(n, st, last)
    except MemoryError:
        raise
    except Exception as x:      # noqa: BLE001
        e = st['pre'] or st['post']
        d = {'n': n, 'seq': [st['pre'] and st['pre'].get('seq'), st['post'] and st['post'].get('seq')],
             'unknown': 'could not read this step (%s: %s)' % (type(x).__name__, str(x)[:200])}
        for k in ('at', 'tool_name', 'session_id', 'tool_use_id'):
            if isinstance(e.get(k), SCALAR):
                d['tool' if k == 'tool_name' else k] = e[k]
        return d


def line(n, st, last):
    pre, post = st['pre'], st['post']
    e = pre or post
    if post is None:
        status = 'open' if last.get(e.get('session_id')) == st['k'] else 'no-post'
    elif post.get('interrupted') is True:
        status = 'interrupted'
    elif post['hook'] == 'PostToolUseFailure' or post.get('done') is False:      # by the hook's name first: a line
        status = 'failed'                                                       # cut down to at / hook says it too
    else:
        status = 'done'
    d = {'n': n, 'seq': [pre and pre.get('seq'), post and post.get('seq')], 'at': e.get('at'), 'status': status,
         'tool': e.get('tool_name')}
    if pre is None:
        d['pre_seen'] = False      # only its PostToolUse is here (the hook came in late, or the Pre went with a rotation)
    for k, v in e.items():
        if (k in STEP_KEYS or 'agent' in k or 'parent' in k or k == 'bad_fields') and (isinstance(v, SCALAR) or
                                                                                        k == 'bad_fields'):
            d[k] = v
    if not isinstance(d['seq'][0], SCALAR) or not isinstance(d['seq'][1], SCALAR) or not isinstance(d['at'], SCALAR):
        d['seq'] = [x if isinstance(x, SCALAR) else None for x in d['seq']]
        d['at'] = d['at'] if isinstance(d['at'], SCALAR) else None
    cwd = e.get('cwd') if isinstance(e.get('cwd'), str) and e.get('cwd') else None
    if not isinstance(d['tool'], str):
        d['unknown'] = 'no tool_name'
    elif pre is None and 'tool_input' not in e and not e.get('cut'):
        # eca-steps-hook keeps the input in the line before the tool only ("The steps event file": written once)
        d['unknown'] = 'its PreToolUse line is not here (older than the events kept): the input was only there'
    else:
        try:
            d.update(translate(d['tool'], e.get('tool_input'), cwd, bool(e.get('cut'))))
        except MemoryError:
            raise
        except RecursionError:
            d['unknown'] = 'nested too deep to read'
        except Exception as x:      # noqa: BLE001 -- ecashell.TooDeep and any slip of the reading
            d['unknown'] = 'could not read it (%s: %s)' % (type(x).__name__, str(x)[:200])
    return d


def write(d, rows):
    """view.jsonl (and view.1.jsonl when it is past VIEW_MAX) in d, mode 0600, each written whole then renamed in.
    -> how many steps were dropped."""
    lines = []
    for r in rows:
        try:
            s = json.dumps(r, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
        except (TypeError, ValueError, RecursionError) as x:
            s = json.dumps({'n': r.get('n'), 'unknown': 'could not write this step (%s)' % type(x).__name__})
        lines.append((s + '\n').encode('utf-8', 'replace'))
    parts, cur, size = [[]], 0, 0
    for b in reversed(lines):     # the newest fill view.jsonl, the ones before view.1.jsonl, older ones are dropped
        if size + len(b) > VIEW_MAX:
            if len(parts) == 2:
                break
            parts.append([])
            size = 0
        parts[-1].append(b)
        size += len(b)
        cur += 1
    for name, part in zip((VIEW, VIEW_OLD), parts):
        tmp = os.path.join(d, name + '.tmp')
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'wb') as fh:
            os.fchmod(fd, 0o600)
            fh.write(b''.join(reversed(part)))
        os.replace(tmp, os.path.join(d, name))
    if len(parts) == 1:
        try:
            os.remove(os.path.join(d, VIEW_OLD))
        except FileNotFoundError:
            pass
    return len(lines) - cur
