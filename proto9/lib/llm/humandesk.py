#!/usr/bin/env python3
# humandesk.py: the desk of "human-llm --mode park" (X/human-desk), where a parked round gets its one answer or is dropped: module and program.
# "human-llm" in aos-spec/llm/impl. hu and attention both answer through here, so the first answer wins: answer/<key> is made
# only when it is not there. For me (waiting, answer_at, cancel_at) and, as a program (hu runs it):
# humandesk.py <root> answer <id> <text...> | cancel <id>; exit 0, 1 refused, 2 usage.
import json
import os
import re
import subprocess
import sys
import threading

LIB = os.path.dirname(os.path.realpath(__file__))
AOS = os.path.join(LIB, '..', 'base', 'cmd', 'aos')
ANSWERED = 'answered'      # the rc of a refusal because the round has its answer already


def find(desk, sub, end, mid):
    """-> the key of an entry in desk/sub (a name ending in end) that has message mid, or None."""
    try:
        names = os.listdir(os.path.join(desk, sub))
    except OSError:
        return None
    keys = sorted(n[:len(n) - len(end)] for n in names if n.endswith(end) and (end or '.' not in n))
    return next((k for k in keys if mid in k.split('+')), None)


def pending(desk, mid):
    return find(desk, 'pending', '.json', mid)


def answered(desk, key):
    """True when the llm has taken an answer of round key. That is no proof the agent took it in: of a round parked now
    (cut off during its rerun) it says nothing, so ask only about a round that is not parked."""
    return os.path.isfile(os.path.join(desk, 'done', key))


def on_desk(desk, mid):
    """True when round of message mid has an entry, waiting or already moved to done/."""
    return bool(pending(desk, mid) or find(desk, 'done', '.json', mid) or find(desk, 'done', '', mid))


def answer(desk, key, text, retry):
    """Give round key its answer and run it again: retry(first id) -> (rc, why) -> (0, '') or (rc, why), nothing left behind.
    rc is ANSWERED when an answer is there already."""
    first = key.split('+')[0]
    folder = os.path.join(desk, 'answer')
    ans, tmp = os.path.join(folder, key), os.path.join(folder, f'.{os.getpid()}.{threading.get_ident()}.tmp')
    try:
        os.makedirs(folder, exist_ok=True)
        with open(tmp, 'w', encoding='utf-8') as fh:
            fh.write(text + '\n')
        try:
            os.link(tmp, ans)      # fails when an answer is there already: never overwritten
        finally:
            os.unlink(tmp)
    except FileExistsError:
        return ANSWERED, f'round {key} is already answered ("agent ctl retry {first}" delivers the first answer if the round is still parked)'
    except OSError as e:
        return 1, f'the answer could not be written ({e})'
    rc, why = retry(first)
    if rc:
        try:
            os.unlink(ans)
        except FileNotFoundError:      # gone: the llm took it, so it arrived
            return 0, ''
    return rc, why


def drop(desk, ids, cancel, others=()):
    """Drop the messages ids of a round: cancel(id) -> (rc, why) for each; when none is refused, its entry leaves the desk.
    others: cancelled after them, a refusal of one of these not counting (it may be gone already)."""
    for mid in ids:
        rc, why = cancel(mid)
        if rc:
            return rc, why
    for mid in others:
        cancel(mid)
    for key in {k for k in (pending(desk, mid) for mid in [*ids, *others]) if k}:
        done = os.path.join(desk, 'done')
        os.makedirs(done, exist_ok=True)
        try:
            os.replace(os.path.join(desk, 'pending', key + '.json'), os.path.join(done, key + '.json.cancelled'))
        except FileNotFoundError:      # gone meanwhile
            pass
        try:
            os.unlink(os.path.join(desk, 'answer', key))      # an answer not taken yet goes with its round
        except FileNotFoundError:
            pass
    return 0, ''


def agent(root, *argv):
    p = subprocess.run([AOS, 'req', root, 'agent', *argv], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return p.returncode, p.stdout.decode('utf-8', 'replace').strip()


def parked(root):
    """-> (the ids of each parked round, from "agent status", None), or (None, why it could not be asked)."""
    rc, out = agent(root, 'status')
    if rc:
        return None, out.removeprefix('error: ') or f'exit {rc}'
    return [ids.split() for ids in re.findall(r'^parked: ([^(]*) \(', out, re.M)], None


def entry(desk, ids):
    """The round of the ids still parked, its words and speakers from its desk entry: waiting, or in done/ while it is rerun."""
    said, at = {}, None
    for sub in ('pending', 'done'):
        key = next((k for k in (find(desk, sub, '.json', i) for i in ids) if k), None)
        if key:
            try:
                with open(os.path.join(desk, sub, key + '.json'), encoding='utf-8') as fh:
                    doc = json.load(fh)
                said, at = {str(m.get('id')): m for m in doc['round']}, doc.get('at')
            except (OSError, ValueError, KeyError, TypeError, AttributeError):      # gone or unreadable: listed without words
                pass
            break
    rows = [{'id': i, 'text': str(said.get(i, {}).get('text') or ''), 'from': said.get(i, {}).get('from')} for i in ids]
    return {'ids': ids, 'round': rows, 'at': at}


def waiting(root):
    """-> (the parked rounds, None), or (None, why the agent could not be asked). Nothing is moved."""
    rounds, why = parked(root)
    if rounds is None:
        return None, why
    return [entry(os.path.join(root, 'human-desk'), ids) for ids in rounds], None


def look(root, mid):
    """-> (desk, the ids of the parked round with mid or None, the key of its waiting entry or None, why it could not be asked)."""
    desk = os.path.join(root, 'human-desk')
    rounds, why = parked(root)
    live = next((ids for ids in rounds or () if mid in ids), None)      # one message dropped since it was parked: the key is shorter
    return desk, live, pending(desk, mid), why


def answer_at(root, mid, text):
    """Answer the round with message mid -> (0, ''), or (rc, why); rc is ANSWERED when it has its answer already."""
    desk, live, key, why = look(root, mid)
    if why:      # not the same as not parked: done/ says nothing about a round that may be
        return 1, why
    if not live and find(desk, 'done', '', mid):      # a parked round can be answered, whatever done/ holds
        return ANSWERED, f'round {find(desk, "done", "", mid)} is already answered'
    if not (on_desk(desk, mid) if live else key):
        return 1, f'no round with {mid} on the desk ({desk}/pending)'
    return answer(desk, '+'.join(live) if live else key, text, lambda first: agent(root, 'ctl', 'retry', first))


def cancel_at(root, mid):
    """Drop the round with message mid -> (0, '') or (rc, why). No entry: still asked of the agent, which drops it or says why not."""
    desk, live, key, why = look(root, mid)
    if why:
        return 1, why
    # not listed as parked (put back by retry): the named one first, some of the others may be gone already
    others = [] if live or not key else [i for i in key.split('+') if i != mid]
    return drop(desk, live or [mid], lambda i: agent(root, 'ctl', 'cancel', i), others)


def main(argv):
    word = argv[1] if len(argv) > 2 else None
    if not (word == 'answer' and len(argv) > 3 or word == 'cancel' and len(argv) == 3):
        print('error: usage: humandesk.py <root> answer <id> <text...> | cancel <id>')
        return 2
    rc, why = cancel_at(argv[0], argv[2]) if word == 'cancel' else answer_at(argv[0], argv[2], ' '.join(argv[3:]))
    if rc:
        print(f'error: hu {word}: {why.removeprefix("error: ")}')
    return 1 if rc else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
