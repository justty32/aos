# butlersail.py: leave_sail: make each port sail once shortly before the leave time and tell the user how it went.
# Run by the butler's one-shot timer leave-sail (set by butlerleave.set_leave); state and words are in butlerleavestate.py.
import json
import os
import subprocess

import aos_path
import butlerio as io
from butlerleavestate import PORT_LIMIT, HELD, BUSY, conf, keep, now, stamp, today


def sail_port(port, env):
    """Make one port sail now -> (held | busy | sailed | failed, its result line). The one place that knows how a port is
    told to sail: `aos exec <port>/peer sync` ("sync" in aos-spec/other/peer). Run by the butler's timer, AOS_TIMER is
    in env, so the port tells its own agent first and waits its set time: that agent may still hold the ship."""
    try:
        p = subprocess.run([aos_path.AOS_BIN, 'exec', os.path.join(port, 'peer'), 'sync'], stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=PORT_LIMIT, env=env)
    except subprocess.TimeoutExpired:
        return 'failed', f'no result in {PORT_LIMIT} s'
    except OSError as e:
        return 'failed', f'cannot run aos: {e.strerror or e}'
    lines = p.stdout.decode('utf-8', 'replace').strip().split('\n')
    line = lines[-1].strip() or f'exit {p.returncode}, nothing printed'
    return ('failed' if p.returncode else 'held' if HELD in line else 'busy' if BUSY in line else 'sailed'), line


def tell(butler, user, level, title, text):
    """One note to the user: through the attention queue; a node without attention gets a letter marked as a note."""
    item = json.dumps({'title': title, 'text': text}, ensure_ascii=False).encode()
    rc, out = io.aos(user, ['attention', 'notify', '--from', butler, '--level', level, '--topic', 'leave'], item)
    if rc == 0:
        return 'attention ' + out.strip().split('\n')[-1]
    mark = io.word(butler, 'mark_high' if level == 'high' else 'mark_note')
    body = json.dumps({'title': f'{mark} {title}', 'text': text, 'topic': 'butler'}, ensure_ascii=False).encode()
    rc2, out2 = io.aos(butler, ['agent', 'mail', 'send', '--to', user, '-j'], body)
    return f'letter {out2.strip().split(chr(10))[-1]}' if rc2 == 0 else f'not told (attention: {out.strip()[:120]}; mail: {out2.strip()[:120]})'


def sail(butler, env=None):
    """leave_sail: every port sails once; the user is told. -> (exit code, English lines)."""
    d, c = today(butler), conf(butler)
    if not d.get('time'):
        return 0, 'no leave time is set for today: nothing sails (a timer left from another day)'
    env = dict(env if env is not None else os.environ)
    env.setdefault('AOS_HOME', os.path.dirname(os.path.dirname(aos_path.AOS_BIN)))
    got = [(p, *sail_port(p, env)) for p in c['ports']]
    rows = '\n'.join(io.word(butler, 'sail_row', port=os.path.basename(p.rstrip('/')), line=line) for p, _, line in got)
    kinds = {k for _, k, _ in got}
    if not got:
        told = tell(butler, c['user'], 'high', io.word(butler, 'sail_none_title', time=d['time']), io.word(butler, 'sail_none_text'))
    elif kinds <= {'sailed', 'busy'}:      # busy: a trip of that port was under way already, none was added
        told = tell(butler, c['user'], 'low', io.word(butler, 'sail_busy_title' if 'busy' in kinds else 'sail_ok_title', time=d['time'], n=len(got)), rows)
    else:
        held = [os.path.basename(p.rstrip('/')) for p, k, _ in got if k == 'held']
        key = 'sail_held' if held and 'failed' not in kinds else 'sail_bad'
        how = '\n'.join(io.word(butler, 'sail_how', port=os.path.basename(p.rstrip('/')), path=p) for p, k, _ in got if k == 'held')
        told = tell(butler, c['user'], 'high', io.word(butler, key + '_title', time=d['time'], ports='、'.join(held)),
                    rows + ('\n' + how if how else ''))
    keep(butler, sailed={'at': stamp(now()), 'ports': [{'port': p, 'result': k, 'line': line} for p, k, line in got]})
    io.append_jsonl(os.path.join(butler, 'leave-log.jsonl'), {'at': stamp(now()), 'leave': d['time'], 'told': told,
                                                              'ports': [{'port': p, 'result': k, 'line': line} for p, k, line in got]})
    return (0 if 'failed' not in kinds else 1), '\n'.join([f'{p}: {k}: {line}' for p, k, line in got] + [f'user told: {told}'])
