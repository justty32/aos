# peernode.py: what the program does in the port's own name: say a line to the port's agent, send a letter as it; kept for later when it does not answer.
""""The port's agent" in aos-spec/other/peer. Both are requests to N, so whoever runs this program, the speaker and the
sender are the port. A request N does not take (it is stopped or asleep) is kept in state['pending'] and sent again at
the start of the next sync (flush). Only what is on an envelope goes into a line or a letter written here."""
import json
import os
import subprocess

REQ_WAIT = 30          # seconds for one request to N
PENDING_MAX = 200      # the most requests kept for later; the oldest go first
TEXT_MAX = 200         # characters of one value shown in a line


def plain(s):
    """A value from a letter made fit for one line: control characters as blanks, cut to TEXT_MAX."""
    s = ''.join(c if c.isprintable() else ' ' for c in str(s))
    return s if len(s) <= TEXT_MAX else s[:TEXT_MAX] + '...'


def envelope(letter, size):
    """One line of what is on a letter's envelope: who to whom, status, id, size. Never its title or its text."""
    return (f'{plain(letter.get("from"))} -> {plain(letter.get("to"))}  {plain(letter.get("status"))}  '
            f'id {plain(letter.get("id"))}  {size} bytes')


def _aos(words, data):
    """Run $AOS_HOME/bin/aos with words. -> (exit code, the last line of what it printed)."""
    aos = os.path.join(os.environ.get('AOS_HOME', ''), 'bin', 'aos')
    try:
        r = subprocess.run([aos] + words, input=data, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=REQ_WAIT)
    except subprocess.TimeoutExpired:
        return 124, f'no answer within {REQ_WAIT} s'
    except OSError as e:
        return 127, f'{aos} cannot be run ({e.strerror})'
    lines = r.stdout.decode('utf-8', 'replace').strip().splitlines()
    return r.returncode, plain(lines[-1]) if lines else ''


def _send(conf, item):
    """One kept request, sent now. -> (exit code, last line)."""
    if item['kind'] == 'say':
        return _aos(['req', conf.node, 'agent', 'say'], item['text'].encode('utf-8'))
    body = {'title': item['title'], 'text': item['text'], 'peer_note': item['note']}
    if item.get('re') is not None:
        body['re'] = item['re']
    return _aos(['req', conf.node, 'agent', 'mail', 'send', '--to', item['to'], '--status', item['status'], '-j'],
                json.dumps(body, ensure_ascii=False).encode('utf-8'))


def _do(conf, state, item, log):
    """Send item now. -> True when N took it. Else it is kept in state['pending'] when state is a dict (None: not
    kept, the caller cannot write the state), unless sending it again would change nothing."""
    rc, line = _send(conf, item)
    if rc == 0:
        return True
    what = 'a line for the port\'s agent' if item['kind'] == 'say' else f'a letter to {plain(item["to"])}'
    if rc == 1 and item['kind'] == 'mail':      # the receiver refused it: sending it again changes nothing
        log(f'{what} was refused and is dropped: {line}')
    elif state is None:
        log(f'{what} could not be sent ({rc}: {line}) and is not kept: a sync is running')
    else:
        pend = state.setdefault('pending', [])
        pend.append(item)
        del pend[:-PENDING_MAX]
        log(f'{what} could not be sent now ({rc}: {line}); kept for the next sync')
    return False


def say(conf, state, text, log):
    """Say text to the port's agent; it answers when it wants to, nobody waits. -> True when it took the line."""
    return _do(conf, state, {'kind': 'say', 'text': text}, log)


def mail(conf, state, to, status, title, text, log, re=None, note='report'):
    """Send a letter as the port. note marks it as written by this program ("peer_note" in the letter): 'report' to
    the window, 'bounce' for a letter that could not be carried. -> True when it was sent."""
    return _do(conf, state, {'kind': 'mail', 'to': to, 'status': status, 'title': plain(title), 'text': text,
                             're': re, 'note': note}, log)


def report(conf, state, title, text, log):
    """A PROGRESS letter to the window, when conf names one."""
    if conf.window:
        mail(conf, state, conf.window, 'PROGRESS', title, text, log)


def flush(conf, state, log):
    """Send what was kept, oldest first; what still cannot be sent stays kept."""
    kept, state['pending'] = state.get('pending', []), []
    for item in kept:
        _do(conf, state, item, log)
