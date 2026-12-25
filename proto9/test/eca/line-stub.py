#!/usr/bin/env python3
# line-stub.py: the stub claude, codex, pi and agy of harness eca-line: each start writes argv, env names, some env values and the settings file it got to <work>/starts/.
import json
import os
import sys
import time

ME = os.path.basename(sys.argv[0])
ARGV = sys.argv[1:]
W = os.path.dirname(os.path.dirname(os.path.abspath(sys.argv[0])))


def arg(name):
    return ARGV[ARGV.index(name) + 1] if name in ARGV[:-1] else ''


def record():
    path = arg('--settings')
    try:
        with open(path) as fh:
            doc = json.load(fh)
    except (OSError, ValueError):
        doc = None
    keep = {k: v for k, v in os.environ.items() if k.startswith('T_') or k in ('HOME', 'CLAUDE_CONFIG_DIR', 'CLAUDE_CODE_DISABLE_CRON', 'TMPDIR')}
    screen = ME in ('claude', 'pi') and '-p' not in ARGV or ME == 'codex' and ARGV[:1] != ['exec']
    d = {'cli': ME, 'kind': 'screen' if screen else 'off', 'argv': ARGV, 'env': keep, 'names': sorted(os.environ),
         'settings_path': path, 'settings': doc}
    p = os.path.join(W, 'starts', '%020d-%d.json' % (time.time_ns(), os.getpid()))
    with open(p + '.tmp', 'w') as fh:
        json.dump(d, fh)
    os.rename(p + '.tmp', p)
    return screen


def out(d):
    print(json.dumps(d), flush=True)


def result(uuid=None):
    out({'type': 'result', 'subtype': 'success', 'is_error': False, 'result': 'stub ok', 'num_turns': 1,
         'usage': {'input_tokens': 5, 'output_tokens': 2}, 'user_message_uuids': [uuid]})


def claude():
    if '--input-format' not in ARGV:
        sys.stdin.read()
        result()
        return
    for line in sys.stdin:
        try:
            m = json.loads(line)
        except ValueError:
            continue
        if 'SLOW' in str(m.get('message', {}).get('content')):
            time.sleep(30)
        if 'BG' in str(m.get('message', {}).get('content')):      # background work: the CLI stays
            out({'type': 'system', 'subtype': 'background_tasks_changed', 'tasks': [{'task_type': 'local_bash', 'description': 'job'}]})
        result(m.get('uuid'))


def agy():
    for line in sys.stdin:
        m = json.loads(line)
        res = {'sessionId': 'stub-agy'} if m.get('method') == 'session/new' else {'stopReason': 'end_turn'}
        if 'id' in m and 'method' in m:
            out({'jsonrpc': '2.0', 'id': m['id'], 'result': res})


def main():
    if record():
        print('stub screen', flush=True)
        time.sleep(600)
    elif ME == 'claude':
        claude()
    elif ME == 'codex':
        sys.stdin.read()
        with open(arg('-o'), 'w') as fh:
            fh.write('stub ok')
        out({'type': 'thread.started', 'thread_id': 'stub-thread'})
    elif ME == 'pi':
        print('stub ok')
    else:
        agy()


main()
