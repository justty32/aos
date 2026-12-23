#!/usr/bin/env python3
# humandesk.py: the desk of "human-llm --mode park" (X/human-desk), where a parked round gets its one answer: module and program.
# "human-llm" in aos-spec/llm/impl. hu and attention both answer through here, so the first answer wins: answer/<key> is made
# only when it is not there. As a program (hu answer runs it): humandesk.py <root> answer <id> <text...>; 0, 1 refused, 2 usage.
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


def agent(root, *argv):
    p = subprocess.run([AOS, 'req', root, 'agent', *argv], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return p.returncode, p.stdout.decode('utf-8', 'replace').strip()


def parked(root):
    """-> the ids of each parked round, from "agent status"; [] when it cannot be asked."""
    rc, out = agent(root, 'status')
    return [] if rc else [ids.split() for ids in re.findall(r'^parked: ([^(]*) \(', out, re.M)]


def main(argv):
    if len(argv) < 4 or argv[1] != 'answer':
        print('error: usage: humandesk.py <root> answer <id> <text...>')
        return 2
    root, mid, desk = argv[0], argv[2], os.path.join(argv[0], 'human-desk')
    live = next((ids for ids in parked(root) if mid in ids), None)      # one message dropped since it was parked: the key is shorter
    done = None if live else find(desk, 'done', '', mid)      # a parked round can be answered, whatever done/ holds
    if done:
        print(f'error: hu answer: round {done} is already answered')
        return 1
    key = pending(desk, mid)
    if not (on_desk(desk, mid) if live else key):
        print(f'error: hu answer: no round with {mid} on the desk ({desk}/pending)')
        return 1
    rc, why = answer(desk, '+'.join(live) if live else key, ' '.join(argv[3:]), lambda first: agent(root, 'ctl', 'retry', first))
    if rc:
        print(f'error: hu answer: {why.removeprefix("error: ")}')
    return 1 if rc else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
