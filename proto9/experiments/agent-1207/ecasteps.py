# ecasteps.py: eca-steps-view's work (12-13, task 007 view-steps-plan; line alt-steps-1213) -- X/eca/steps/events.jsonl
# (one line per hook call, written by ./eca-steps-hook; events.1.jsonl before it) turned into X/eca/steps/view.jsonl:
# one line a step (a PreToolUse and its PostToolUse, paired by session and tool_use_id) saying what it read, wrote, ran
# and asked (an aos req, a letter, a subagent), each item sure true|false; a step it cannot read says unknown and why.
# The same events give the same bytes every time (nothing of the clock, keys sorted). How each tool is read: TOOLS
# below and README.md (eca-steps); Bash: bash() here with ecashell and ecastepsbash.
import json
import os

import ecashell as S
import ecastepsbash as B

EVENTS, OLD, VIEW, VIEW_OLD = 'events.jsonl', 'events.1.jsonl', 'view.jsonl', 'view.1.jsonl'
VIEW_MAX = 16 * 1024 * 1024       # bytes of view.jsonl; what is older goes to view.1.jsonl (as much again), the rest out
CUT = '...[cut]'                  # what eca-steps-hook puts after a string it cut
ARGS_MAX, ARG_MAX = 32, 256       # a ran item keeps its first 32 arguments, each to 256 characters
NONE = set('TodoWrite WebFetch WebSearch ToolSearch ExitPlanMode EnterPlanMode AskUserQuestion TaskOutput BashOutput '
           'KillShell KillBash'.split())     # tools that read and write no local file
FILE_TOOLS = {'Read': ('read', 'file_path'), 'Write': ('wrote', 'file_path'), 'Edit': ('wrote', 'file_path'),
              'MultiEdit': ('wrote', 'file_path'), 'NotebookEdit': ('wrote', 'notebook_path')}
AGENT_TOOLS = ('Agent', 'Task')
STEP_KEYS = ('session_id', 'transcript_path', 'tool_use_id', 'cwd')


def pattern_key(w):
    """A word like $(env | grep -o '^AOS[0-9A-Z_]*') lists the variables whose names start with AOS -> 'AOS*'."""
    if w['subst'] and 'env' in w['raw'] and 'grep' in w['raw']:
        m = B.PREFIX.search(w['raw'])
        return (m.group(1) if m else '?') + '*'
    return None


def cleared(cmds, c, p):
    """What of the environment is cleared for program p (command c) in this call: {name or 'AOS*' or '*': how}."""
    got = {}
    if p['env']['clear_all']:
        got['*'] = 'env -i'
    for name in p['env']['unset']:
        got[name] = 'env -u'
    up = c['parent']
    while up:      # env -i bash -c '...': what the launching command cleared reaches inside
        q = S.program(up)
        if q and q['env']['clear_all']:
            got['*'] = 'env -i (on the enclosing %s)' % q['name']
        for name in (q['env']['unset'] if q else ()):
            got.setdefault(name, 'env -u (on the enclosing %s)' % q['name'])
        up = up['parent']
    loopvar = {}
    for e in cmds:
        if e['index'] >= c['index']:
            break
        ws = [w for w in e['words'] if not w.get('redir')]
        if len(ws) > 2 and ws[0]['text'] == 'for' and ws[2]['text'] == 'in':
            for w in ws[3:]:
                if pattern_key(w):
                    loopvar[ws[1]['text']] = pattern_key(w)
        q = S.program(e)
        if q and q['name'] == 'unset' and S.reaches(e, c):
            for a in q['args']:
                v = a['raw'].strip('"').lstrip('$').strip('{}')
                if pattern_key(a):
                    got[pattern_key(a)] = 'unset $(env|grep)'
                elif a['raw'].lstrip('"').startswith('$') and v in loopvar:
                    got[loopvar[v]] = 'for loop over env|grep'
                elif not a['text'].startswith('-'):
                    got[a['text']] = 'unset'
    return got


def bash(command, cwd):
    """-> {read, wrote, ran, asked} of one Bash command run in cwd (None: not known)."""
    v = B.Steps()
    cmds = S.commands(command)
    cds = []      # (command, the folder after it)
    for c in cmds:
        here = cwd
        for e, d in cds:
            if S.reaches(e, c):
                here = d
        for w in c['words']:
            op = w.get('op', '')
            if op in ('<', '<>'):
                v.path('read', w, here, op)
            if op in ('>', '>>', '>|', '&>', '&>>', '<>') or (op == '>&' and not w['text'].isdigit() and w['text'] != '-'):
                v.path('wrote', w, here, op)
        p = S.program(c)
        if not p:
            continue
        if p['name'] in ('cd', 'pushd') and not p['dynamic']:
            a = p['args'][0] if p['args'] else None
            if a is None:
                cds.append((c, '~'))
            elif a['subst'] or a['text'] == '-' or (here is None and not a['text'].startswith(('/', '~'))):
                cds.append((c, None))
            else:
                cds.append((c, B.join(here, a['text'])))
        if p['name'] in B.NOEFFECT and not p['dynamic']:
            continue
        it = {'name': p['name'] if not p['dynamic'] else p['word']['raw'], 'word': p['word']['raw'] if p['dynamic']
              else p['path'], 'at': p['word']['start'], 'sure': not p['dynamic'] and c['ctx'] != 'eval',
              'args': [a['text'][:ARG_MAX] for a in p['args'][:ARGS_MAX]]}
        if '/' in p['path'] and not p['dynamic']:
            it['path'] = B.join(here, p['path']) if (here is not None or p['path'].startswith(('/', '~'))) else p['path']
        if p['via']:
            it['via'] = list(p['via'])
        if c['ctx'] != 'top':
            it['in'] = c['ctx']
        got = cleared(cmds, c, p)
        if got:
            it['cleared'] = got
        known = not p['dynamic'] and B.program_io(v, p, c, here)
        if not known or 'xargs' in p['via']:
            it['known'] = False
        v.ran.append(it)
    return {'read': v.read, 'wrote': v.wrote, 'ran': v.ran, 'asked': v.asked}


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
    """-> (events in file order, number of lines that are not a JSON object)."""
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
                except ValueError:
                    d = None
                if isinstance(d, dict) and isinstance(d.get('hook'), str):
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
    return [line(n, st, last) for n, st in enumerate(out, 1)]


def line(n, st, last):
    pre, post = st['pre'], st['post']
    e = pre or post
    if post is None:
        status = 'open' if last.get(e.get('session_id')) == st['k'] else 'no-post'
    elif post.get('done') is False:
        status = 'interrupted' if post.get('interrupted') else 'failed'
    else:
        status = 'interrupted' if post.get('interrupted') else 'done'
    d = {'n': n, 'seq': [pre and pre.get('seq'), post and post.get('seq')], 'at': e.get('at'), 'status': status,
         'tool': e.get('tool_name')}
    if pre is None:
        d['pre_seen'] = False      # only its PostToolUse is here (the hook came in late, or the Pre went with a rotation)
    for k, v in e.items():
        if k in STEP_KEYS or 'agent' in k or 'parent' in k:
            d[k] = v
    cwd = e.get('cwd') if isinstance(e.get('cwd'), str) and e.get('cwd') else None
    if not isinstance(d['tool'], str):
        d['unknown'] = 'no tool_name'
    else:
        d.update(translate(d['tool'], e.get('tool_input'), cwd, bool(e.get('cut'))))
    return d


def write(d, rows):
    """view.jsonl (and view.1.jsonl when it is past VIEW_MAX) in d, each written whole then renamed in. -> dropped."""
    lines = [(json.dumps(r, ensure_ascii=False, sort_keys=True, separators=(',', ':')) + '\n').encode('utf-8', 'replace')
             for r in rows]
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
        with open(tmp, 'wb') as fh:
            fh.write(b''.join(reversed(part)))
        os.replace(tmp, os.path.join(d, name))
    if len(parts) == 1:
        try:
            os.remove(os.path.join(d, VIEW_OLD))
        except FileNotFoundError:
            pass
    return len(lines) - cur
