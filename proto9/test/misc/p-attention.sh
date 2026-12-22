#!/usr/bin/env bash
# p-attention.sh: checks a proxied ask stays open (rm, drop, expire, waiting, prune) and a broken standard.json does not lose a letter or spoken round.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init attention "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
trap 'rm -rf "$W/node"' EXIT
cat > "$W/t.py" <<'PY'
import io, json, os, sys, time
H, W = sys.argv[1], sys.argv[2]
for d in ('agent', 'agent/attention', 'base', 'llm', 'proc'):
    sys.path.insert(0, os.path.join(H, 'lib', d))
sys.path.insert(0, os.path.join(H, 'lib'))
import attention_core as C
import attention_store as S

class Host:
    def __init__(self, root):
        self.root = root; self.rows = {}; self.parked = set()
    def stopping(self): return True      # the sweep thread ends at once
    def mail_letter(self, n): return self.rows.get(n)
    def mail_unread(self): return []
    def mail_seen(self, n): pass
    def mail_read(self, n): return False
    def talk_round(self, ids): return [{'from': '/x/asker', 'text': 'please decide the thing'}]
    def parked_ids(self): return set(self.parked)
    def req(self, *a): return 1, ''
    def mail_send(self, *a, **k): return None, 'no'

class Buf:
    s = ''
    def write(self, x): self.s += x

root = os.path.join(W, 'node'); os.makedirs(root)
A = C.Attention(Host(root))
def call(*argv, stdin=b''):
    o = Buf(); rc = A.call(list(argv), io.BytesIO(stdin), o); return rc, o.s
def mk(i, **kw):
    it = {'id': i, 'type': 'ask', 'kind': 'open', 'level': 'normal', 'from': '/x/asker', 'origin': None, 'topic': None, 'by': None,
          'at': S.ts(), 'state': 'proxied', 'doc': {'title': 't' + i}, 'cost': {'chars': 3, 'lines': 1, 'terms': 0, 'figures': 0, 'options': 0},
          'notes': [], 'src': {'kind': None}, 'proxy': {'at': S.ts(), 'note': 1, 'title': 'n', 'text': ''}, 'reported': True}
    it.update(kw); A.store.put(it)
for i in ('u1', 'u2', 'u3', 'u4'): mk(i)
mk('u4', by='2020-01-01T00:00Z')
mk('u5', state='proxied', level='low', reported=None)
r = lambda ok, name: print(('PASS ' if ok else 'FAIL ') + name)
r('waiting 4 asks' in call('status')[1], 'status counts proxied asks as waiting')
r(call('rm', 'u1')[0] == 0 and A.store.get('u1')['state'] == 'withdrawn', 'rm withdraws a proxied ask')
r(call('drop', 'u2', 'no')[0] == 0 and A.store.get('u2')['state'] == 'dropped', 'drop drops a proxied ask')
A.sweep()
r(A.store.get('u4')['state'] == 'expired', 'a proxied ask past --by expires')
call('next', '--via', 'terminal', '-j')
r(A.store.get('u5')['state'] == 'proxied', 'next leaves a proxied low ask proxied')
r('u3' in call('ls')[1], 'ls lists a proxied ask by default')
A.store.get('u1')['ended'] = '2000-01-01T00:00:00Z'
A.store.prune(30, 90)
r(A.store.get('u1') is None and A.store.get('u3') is not None, 'prune takes the ended one, keeps the open one')
# a broken standard.json
open(os.path.join(A.folder, 'standard.json'), 'w').write('{"batch": {"asks": 3,},}')
mail = {'from': '/x/sender', 'title': 'which one', 'text': 'pick', 're': None, 'topic': None}
A.host.rows[7] = mail
rc, o = call('forward', 'mail', stdin=json.dumps({'letters': [{'n': 7}]}).encode())
r(rc == 0 and '7' in A.store.state['mail'], 'forward mail with a broken standard queues the letter')
r(A.store.get(A.store.state['mail']['7'])['kind'] == 'open', 'a letter with any title becomes an open ask')
A.store.state['sent']['30'] = 'u3'      # a letter attention sent for u3, whose asker is /x/asker
A.host.rows[31] = {'from': '/x/asker', 'title': 'got it', 'text': '', 're': 30, 'topic': None}
A.host.rows[32] = {'from': '/x/other', 'title': 'got it', 'text': '', 're': 30, 'topic': None}
rc, o = call('forward', 'mail', stdin=json.dumps({'letters': [{'n': 31}, {'n': 32}]}).encode())
r(A.store.state['mail'].get('31') == 'receipt', 'a reply from the asker to a letter attention sent is a receipt')
r(A.store.state['mail'].get('32') not in (None, 'receipt'), 'a reply from someone else to a letter attention sent is shown as an ask')
A.host.parked = {'m1'}
rc, o = call('forward', 'talk', stdin=json.dumps({'ids': ['m1']}).encode())
r(rc == 0 and any((x.get('src') or {}).get('kind') == 'talk' for x in A.store.all()), 'forward talk with a broken standard queues the round')

import attention_lang
import attention_queue

for run, units in (('/p', 0), ('.env', 0), ('$HOME', 0), ('hello', 1), ('hello,', 1), ('done.', 1), ('Note:', 1), ('(see', 1), ('e.g.', 0)):
    r(attention_lang.other_units(run) == units, f'other_units({run!r}) counts {units}')

noted = {'id': 'a1', 'level': 'normal', 'cost': {'chars': 1}, 'notes': ['words']}
plain = {'id': 'a2', 'level': 'normal', 'cost': {'chars': 2}, 'notes': []}
r(attention_queue.order([noted, plain]) == [plain, noted], 'a shorter noted item goes behind an unnoted item of the same level')
A.close()
PY
out=$(python3 -I "$W/t.py" "$H" "$W" 2>&1)
printf '%s\n' "$out" | while IFS= read -r l; do :; done
while IFS= read -r l; do
  case "$l" in PASS*) pass=$((pass+1)); echo "$l";; FAIL*) fail=$((fail+1)); echo "$l";; *) echo "  $l";; esac
done <<< "$out"
finish
