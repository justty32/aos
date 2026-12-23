#!/usr/bin/env bash
# p-attention.sh: checks proxied asks stay open, a broken standard.json loses nothing, a reply becomes a notice and an answer says so.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init attention "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
trap 'rm -rf "$W/node"' EXIT
cat > "$W/t.py" <<'PY'
import io, json, os, sys, time
H, W = sys.argv[1], sys.argv[2]
for d in ('agent', 'agent/attention', 'agent/butler', 'base', 'llm', 'proc'):
    sys.path.insert(0, os.path.join(H, 'lib', d))
sys.path.insert(0, os.path.join(H, 'lib'))
import attention_core as C
import attention_store as S

class Host:
    sending = False
    def __init__(self, root):
        self.root = root; self.rows = {}; self.parked = set(); self.seen = set(); self.sent = []
    def stopping(self): return True      # the sweep thread ends at once
    def mail_letter(self, n): return self.rows.get(n)
    top = (10**6, 10**6)
    def numbers(self): return self.top
    def mail_unread(self): return []
    def mail_seen(self, n): self.seen.add(n)
    def mail_read(self, n): return n in self.seen
    def talk_round(self, ids): return [{'from': '/x/asker', 'text': 'please decide the thing'}]
    outcomes, words = {}, []
    ready, groups = False, []
    desk = os.path.join(W, 'fake-desk')
    def up(self): return self.ready
    def talk_rounds(self): return [[i] for i in sorted(self.parked)] + self.groups
    def talk_live(self, ids): return next((list(g) for g in self.talk_rounds() if set(g) & set(ids)), None)
    def talk_waiting(self, ids): return [i for i in ids if i not in self.gone]
    gone = set()
    def talk_forget(self, ids): pass
    def talk_answer(self, ids, text): self.words.append(text); return 0, ''
    def talk_outcome(self, ids): return self.outcomes.get('+'.join(ids))
    def req(self, *a): return 1, ''
    def mail_send(self, **k):
        if not self.sending: return None, 'no'
        self.sent.append(k); return 100 + len(self.sent), None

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
there = os.path.join(W, 'asker'); os.makedirs(there)
mk('u2', **{'from': there})
mk('u5', state='proxied', level='low', reported=None)
r = lambda ok, name: print(('PASS ' if ok else 'FAIL ') + name)
r('waiting 4 asks' in call('status')[1], 'status counts proxied asks as waiting')
r(call('rm', 'u1')[0] == 0 and A.store.get('u1')['state'] == 'withdrawn', 'rm withdraws a proxied ask')
rc, o = call('drop', 'u2', 'no')
r(rc == 1 and A.store.get('u2')['state'] == 'proxied' and 'not delivered' in o and 'attention rm u2' in o,
  'D1 a drop whose letter cannot be sent leaves the item and names rm')
def drop_of(i, frm, **kw):
    mk(i, state='queued', proxy=None, **{'from': frm}, **kw)
    rc, o = call('drop', i, 'no')
    st = A.store.get(i)['state']
    listed = i in call('ls')[1].split()
    A.store.drop(i)
    return rc, o, st, listed
gone = os.path.join(W, 'gone')
rc, o, st, listed = drop_of('g1', gone)
told = f'if the asker was moved, tell it at its new root: aos req {A.root} agent mail send --to <new root>'
r((rc, o, st, listed) == (0, f'dropped g1: nobody was told: nothing is at {gone} now; {told}\n', 'dropped', False),
  'drop with nothing at the asker\'s root ends the item and says nobody was told')
drop_of('g5', gone, src={'kind': 'mail', 'n': 900})
r(900 in A.host.seen, 'the letter behind a dropped item is read, told or not')
rc, o, st, _ = drop_of('g2', os.path.join(W, 'x/kernel/srv/a'))
r(rc == 1 and st == 'queued' and 'attention rm g2' in o, 'drop keeps an item whose asker is under kernel/srv/')
A.host.talk_cancel = lambda ids: (1, 'no message waiting')
rc, o, st, _ = drop_of('g3', gone, src={'kind': 'talk', 'ids': ['m5']})
r(rc == 1 and st == 'queued', 'drop keeps a spoken round whose cancel is refused, asker or no asker')
del A.host.talk_cancel
A.host.mail_send = lambda **k: ('unsure', 'no reply')
rc, o, st, _ = drop_of('g4', gone)
r(rc == 1 and st == 'queued' and 'may have arrived' in o, 'drop keeps an item whose letter may have arrived')
del A.host.mail_send
A.host.sending = True
r(call('drop', 'u2', 'no')[0] == 0 and A.store.get('u2')['state'] == 'dropped', 'drop drops a proxied ask')
A.host.sending = False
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
A.host.parked = {'m1'}
rc, o = call('forward', 'talk', stdin=json.dumps({'ids': ['m1']}).encode())
r(rc == 0 and any((x.get('src') or {}).get('kind') == 'talk' for x in A.store.all()), 'forward talk with a broken standard queues the round')
os.remove(os.path.join(A.folder, 'standard.json'))      # the replies below are read with the shipped one
A.store.state['next'] = 20      # past the ids mk() wrote by hand
def arrive(*ns):
    call('forward', 'mail', stdin=json.dumps({'letters': [{'n': n} for n in ns]}).encode())
    return [A.store.get(A.store.state['mail'].get(str(n))) for n in ns]
def reply(n, re_, frm='/x/asker'):
    A.host.rows[n] = {'from': frm, 'title': 'and what about b?', 'text': '', 're': re_, 'topic': None}
    return arrive(n)[0]
asks = lambda: attention_queue.counts(A.store)['asks']
import attention_queue
before = asks()
it = reply(31, 30)
r((it['type'], it['level'], it['state'], it['doc']['title']) == ('notify', 'normal', 'queued', 'and what about b?'),
  'a reply from the asker, a question too, is a queued notify of level normal')
r(asks() == before and 31 not in A.host.seen, 'it is not counted as an ask and its letter is unread')
r(reply(32, 30, '/x/other')['type'] == 'ask', 'a reply from someone else to a letter attention sent is an ask')
call('next', '--via', 'terminal', '--more', '-j')
it = A.store.get(it['id'])
r(31 in A.host.seen and it['state'] == 'shown' and it.get('ended'), 'next shows the notice and marks its letter read')
call('later', it['id'])
A.sweep()
r(A.store.get(it['id'])['state'] == 'queued', 'a notice put off stays queued although its letter is read')
it = reply(33, 30)
A.host.seen.add(33)
A.sweep()
it = A.store.get(it['id'])
r(it['state'] == 'shown' and it.get('ended'), 'a notice whose letter was read in the mailbox is shown and ended')
A.host.sending = True
def answered(words):
    n = len(A.host.sent)
    call('answer', 'a1', words)
    return A.host.sent[n]['text']
mk('a1', state='queued', proxy=None)
more = ('[added by attention] A reply to this letter reaches the user only as a notice, with nothing to answer. To ask anything more, '
        f'also the confirmation above, send a new ask instead: aos req {root} attention ask --from <your root>, or the tool user_ask.')
import butlerwrap
tail = butlerwrap.parts()[1]
for words, name in (('yes', 'an answer'), ('no, yes', 'a correction')):
    text = answered(words)
    r(text.count('[added by attention]') == 1 and text.endswith(tail + '\n\n' + more), name + ' letter ends with the tail, then the sentence once')
mk('a2', state='queued', proxy=None)
call('drop', 'a2', 'no')
r(A.host.sent[-1]['extra']['attention'] == 'dropped' and '[added by' not in A.host.sent[-1]['text'], 'a dropped letter has no such sentence')
r(reply(34, 100 + len(A.host.sent))['type'] == 'notify', 'a reply to a dropped letter is a notice too')
# with a butler that runs
b = os.path.join(W, 'butler'); os.makedirs(b)
open(os.path.join(b, 'state'), 'w').write('running\n')
json.dump({'butler': b, 'copies': os.path.join(W, 'copies.jsonl')}, open(os.path.join(A.folder, 'conf.json'), 'w'))
it = reply(35, 30)
r(it is not None and it['type'] == 'notify' and not it.get('unscreened') and '35' not in A.store.state['held'],
  'with a running butler a reply is not held and not unscreened')
mk('a3', state='queued', proxy=None, **{'from': b})
A.store.state['sent']['40'] = 'a3'
r(reply(41, 40, b)['type'] == 'notify', "the butler's own reply is a notice")
with open(os.path.join(W, 'copies.jsonl'), 'w') as fh:
    fh.write(json.dumps({'copy': 50, 'orig': 35, 'from': '/x/asker'}) + '\n')
A.host.rows[51] = {'from': b, 'title': '[note] they ask about b', 'text': '', 're': 50, 'topic': 'butler'}
arrive(51)
r(A.store.get(it['id'])['state'] == 'replaced', "the butler's note about its copy takes a queued notice's place")
os.remove(os.path.join(A.folder, 'conf.json'))

import attention_lang
import attention_queue

for run, units in (('/p', 0), ('.env', 0), ('$HOME', 0), ('hello', 1), ('hello,', 1), ('done.', 1), ('Note:', 1), ('(see', 1), ('e.g.', 0)):
    r(attention_lang.other_units(run) == units, f'other_units({run!r}) counts {units}')

noted = {'id': 'a1', 'level': 'normal', 'cost': {'chars': 1}, 'notes': ['words']}
plain = {'id': 'a2', 'level': 'normal', 'cost': {'chars': 2}, 'notes': []}
r(attention_queue.order([noted, plain]) == [plain, noted], 'a shorter noted item goes behind an unnoted item of the same level')
# a letter that may have arrived, and a correction that fails
import attention_host, attention_user, agentmail, mailput, runpy
tries = []
A.host.mail_send = lambda **k: (tries.append(k), ('unsure', 'did not answer within 20 s'))[1]
mk('s1', state='queued', proxy=None, src={'kind': 'mail', 'n': 7})
rc, o = call('answer', 's1', 'x')
r(rc == 1 and 'may have arrived' in o and 'not delivered' not in o and A.store.get('s1')['state'] == 'queued' and len(tries) == 1,
  'D1 an unsure letter keeps the item, says it may have arrived, sends once')
rc, o2 = call('drop', 's1')
r(rc == 1 and 'may have arrived' in o2 and A.store.get('s1')['state'] == 'queued', 'D1 an unsure drop says the same')
told = Buf(); import contextlib
with contextlib.redirect_stdout(told):
    runpy.run_path(os.path.join(H, 'lib/agent/attention/me'))['tell'](A.std(), o)
r('may have arrived' in told.s and 'still in the queue' in told.s and not told.s.startswith('error'), "D1 me says it in the standard's words")
import threading
class Agent(agentmail.MailMixin):
    proc, stopping, cv, up = os.path.join(W, 'me'), False, threading.Condition(), threading.Event()
    mail = {'next': 1, 'box': []}
    def mail_take_spool(self): return []
    def mail_event(self, rows): pass
Agent.up.set()
agentmail.deliver = lambda to, data: mailput.Put(124, 'no answer', 'unsure')
r(attention_host.Host(Agent()).mail_send('t', 'x', 'attention', to='/x/asker')[0] == 'unsure', 'D1 the host tells unsure from the mail code')
A.host.mail_send = lambda **k: (None, 'no')
mk('s2', state='answered', proxy=None, answer={'text': 'a'})
rc, o = call('answer', 's2', 'b')
r(rc == 1 and 'the earlier answer stands' in o and 'still waiting' not in o, 'D1 a failed correction says the first answer stands')
del A.host.mail_send
# no letter can be sent, but a listen is waiting: it gets the words, so this is not a failure
import threading
A.host.sending = False
A.closed = False      # the fake host's stopping() closed it at once; a listen must wait here
mk('w1', state='queued', proxy=None)
r(call('answer', 'w1', 'x')[0] == 1 and A.store.get('w1')['state'] == 'queued', 'D1 an answer with no letter and no listen is refused')
got = []
th = threading.Thread(target=lambda: got.append(call('listen', '-t', '20', 'w1'))); th.start()
for i in range(100):
    if A.waiting['w1']: break
    time.sleep(0.05)
rc, o = call('answer', 'w1', 'yes')
th.join(30)
r(rc == 0 and 'a waiting listen' in o and got == [(0, 'yes\n')], 'D1 a waiting listen counts as delivery')
A.host.stopping = lambda: False
# an answered item whose round is parked again: the answer goes once more, then the item comes back
def talk(): call('forward', 'talk', stdin=json.dumps({'ids': ['m9']}).encode()); return A.store.get(A.store.state['talk']['m9'])
it = talk(); A.end(it, 'answered'); it['answer'] = {'text': 'w'}; A.store.put(it); A.host.parked.add('m9')
r(talk()['state'] == 'answered', 'D4 a late parked event does not reopen an item')
A.sweep()
r(A.host.words == ['w'] and A.store.get(it['id'])['state'] == 'answered', 'D4 a parked round of an answered item gets the answer again')
A.sweep()
got = A.store.get(it['id'])
r(A.host.words == ['w'] and got['state'] == 'queued' and not got.get('answer') and not got.get('redelivered'),
  'D4 parked again after that, the item is back in the queue')
A.sweep()
r(A.store.get(it['id'])['state'] == 'queued', 'D4 a round with no outcome yet keeps its item')
A.host.parked.discard('m9')
line = os.path.join(A.folder, 'line')
if os.path.exists(line): os.remove(line)
A.host.outcomes['m9'] = 'answered'; A.sweep()
r(os.path.exists(line), 'D3 a round ended as answered is announced')
r(A.store.get(it['id'])['state'] == 'answered' and talk()['state'] == 'answered', 'D4 a round with an answer ends its item')
A.end(it, 'answered'); it.update(state='queued'); A.store.put(it)
A.host.outcomes['m9'] = 'cancelled'; A.sweep()
r(A.store.get(it['id'])['state'] == 'dropped', 'D3 a cancelled round ends its item as dropped')
import humandesk
real, humandesk.pending = humandesk.pending, lambda desk, mid: 'm1'
try:
    got = humandesk.drop(os.path.join(W, 'desk'), ['m1'], lambda i: (0, ''))
except OSError as e:
    got = e
r(got == (0, ''), 'D5 a desk entry gone meanwhile is no error')
humandesk.pending = real
# used readings are judged including the item; a root of its own, so the ledger starts empty
root2 = os.path.join(W, 'node2'); os.makedirs(root2)
B = C.Attention(Host(root2))
def put(frm, title, *argv, mode=(), text='one two three'):
    o = Buf()
    rc = B.call([*mode, 'ask', '--from', frm, *argv], io.BytesIO(json.dumps({'title': title, 'text': text}).encode()), o)
    return rc, o.s
def limit(cost, frm, mx, then):
    with open(os.path.join(B.folder, 'limits.json'), 'w') as fh:
        json.dump([{'cost': cost, 'who': frm, 'per': 'day', 'max': mx, 'then': then}], fh)
def warns(frm): return [x for x in B.store.day() if x.get('ev') == 'warn' and x.get('from') == frm]
limit('high', '/x/h', 0, 'warn')
r(put('/x/h', 'h1', '--level', 'high')[0] == 3 and [(x['limit'], x['used']) for x in warns('/x/h')] == [(1, 1)],
  'high max 0 warn: the first high ask warns')
limit('asks', '/x/n', 1, 'refuse')
r(put('/x/n', 'n1')[0] == 3 and put('/x/n', 'n2', mode=('check',))[0] == 5 and put('/x/n', 'n2')[0] == 5,
  'asks max 1: the first is taken, check and the second call are blocked')
n = json.loads(put('/x/c', 'c0', mode=('check',))[1].split('\n')[0][5:])['chars']
limit('chars_used', '/x/c', 2 * n, 'refuse')
r(n > 0 and put('/x/c', 'c1')[0] == 3 and put('/x/c', 'c2', mode=('check',))[0] == 3 and put('/x/c', 'c2')[0] == 3,
  'chars_used: an item that brings the sum exactly to max is taken, check says so')
limit('chars_used', '/x/c', 3 * n - 1, 'refuse')
r(put('/x/c', 'c3', mode=('check',))[0] == 5 and put('/x/c', 'c3')[0] == 5, 'chars_used: one above max is blocked, check says so')
limit('asks', '/x/n', 1, 'refuse')
o1, o2 = put('/x/s', 's1'), None
limit('asks', '/x/s', 1, 'refuse')
o2 = put('/x/s', 's1')
r(o2[0] == 3 and o1[1].split()[-1] == o2[1].split()[-1], 'the same ask sent again at a full limit gets its first id')
B.close()
A.close()
# parked rounds: the import, one item a round, what is outside
root3 = os.path.join(W, 'node3'); os.makedirs(root3)
class Rounds(Host):
    groups, gone, said = [], set(), {}
    desk = os.path.join(W, 'desk3')
    def stopping(self): return self.stop
    def talk_round(self, ids):
        if 'm9' in ids: raise ValueError('broken')
        return [{'from': '/x/asker', 'text': self.said.get(i, 'say ' + i)} for i in ids]
os.makedirs(os.path.join(Rounds.desk, 'pending'))
def park(*groups):
    Rounds.groups = [list(g) for g in groups]
    for g in groups: open(os.path.join(Rounds.desk, 'pending', '+'.join(g) + '.json'), 'w').write('{}')
h = Rounds(root3); h.stop = True
D = C.Attention(h)
def on(*argv, stdin=b''):
    o = Buf(); rc = D.call(list(argv), io.BytesIO(stdin), o); return rc, o.s
items = lambda: [(x['state'], x['src']['ids']) for x in D.store.all()]
park(['m9'], ['m1', 'm2'])
h.stop = False; D.sweep()
r(items() == [] and 'talk_in' not in D.store.state, 'no import before the agent is up')
h.ready = True; D.sweep(); D.sweep()
r(items() == [('queued', ['m1', 'm2'])] and 'talk_in' in D.store.state, 'the import takes each round once, a broken one does not stop it')
park(['m2'])
on('forward', 'talk', stdin=b'{"ids": ["m2"]}')
r(items() == [('queued', ['m1', 'm2'])], 'a round with shared messages only makes no second item')
u = D.store.all()[0]
on('next', '--via', 'terminal')
park(['m2', 'm3'])
on('forward', 'talk', stdin=b'{"ids": ["m2", "m3"]}')
r(items() == [('queued', ['m1', 'm2', 'm3'])] and 'say m3' in D.store.all()[0]['doc']['text'], 'a new message extends the item and queues it again')
r(on('get', 'm3')[1].startswith(f'id: {u["id"]}\n'), 'get finds the item of a waiting message')
h.gone = {'m3'}
r(on('get', 'm3')[0] == 1, 'get with a cancelled message finds nothing')
on('rm', u['id'])
del D.store.state['talk_in']; D.sweep()
r([s for s, _ in items()] == ['withdrawn'], 'the import does not bring back a withdrawn round')
st = on('status')[1].splitlines()
r(st[-1] == 'outside the queue: 1 spoken rounds: m2+m3' and not st[0].startswith('outside'), 'status names what is outside, not first')
r(json.loads(on('next', '--via', 'terminal', '-j')[1])['outside'] == [['m2', 'm3']], 'next -j has the key outside')
said = lambda: [x['ids'] for x in D.store.day() if x.get('ev') == 'outside']
r(said() == [], 'no ledger line for a round just gone outside')
D.outside_since['m2+m3'] -= 61; D.sweep(); D.sweep()
r(said() == [['m2', 'm3']], 'after 60 s the ledger says outside, once')
D.close()
# the words of a round come from the parked group, whatever the desk file is called
class Held:
    proc, cv, up = os.path.join(W, 'held'), threading.Condition(), threading.Event()
    parked = [{'ids': ['m2'], 'entries': {'m2': {'role': 'user', 'text': 'kept words', 'from': '/x/a'}}}]
r(attention_host.Host(Held()).talk_round(['m2']) == [{'text': 'kept words', 'from': '/x/a'}], 'a shortened round keeps its words')
# a node that lost its messages numbers them from the start: attention forgets what was not given out
root4 = os.path.join(W, 'node4'); os.makedirs(root4)
def start(top, parked=()):
    h = Host(root4); h.top, h.stop = top, True; h.parked = set(parked); h.ready = True; h.sent, h.words, h.outcomes = [], [], {}
    h.rows, h.seen, h.sending = {}, set(), True
    h.stopping = lambda: h.stop
    a = C.Attention(h); h.stop = False
    return h, a
def on(a, *argv, stdin=b''):
    o = Buf(); rc = a.call(list(argv), io.BytesIO(stdin), o); return rc, o.s
def snap(a):
    out = {}
    for d in ('', 'items', 'ledger'):
        for f in sorted(os.listdir(os.path.join(a.folder, d))):
            p = os.path.join(a.folder, d, f)
            if os.path.isfile(p) and f != 'line': out[p] = open(p, 'rb').read()
    return out
def letter(h, a, n, title):
    h.rows[n] = {'from': '/x/sender', 'title': title, 'text': '', 're': None, 'topic': None}
    on(a, 'forward', 'mail', stdin=json.dumps({'letters': [{'n': n}]}).encode())
    return a.store.get(a.store.state['mail'].get(str(n)) or '')
def spoken(a, i): on(a, 'forward', 'talk', stdin=json.dumps({'ids': [i]}).encode()); return a.store.get(a.store.state['talk'][i])
h, a = start((10**6, 10**6))
h.parked = {'m1'}; old = spoken(a, 'm1')
a.end(old, 'answered'); old['answer'] = {'text': 'old answer'}; a.store.put(old)
h.parked = {'m2'}; waits = spoken(a, 'm2')
h.parked = {'m3'}; low = spoken(a, 'm3')
low7 = letter(h, a, 7, 'the old seven')
low2 = letter(h, a, 2, 'two')
a.store.state['sent'].update({'2': 'u1', '9': 'u1'}); a.store.state['held']['8'] = S.ts()
a.store.put(dict(low2, id='u90', src={'kind': 'note', 'n': 9, 'orig': 2}, copy=8, state='withdrawn'))
a.store.save_state(); a.close()
before = snap(a)
h, a = start((10**6, 10**6)); a.close()
r(snap(a) == before, 'numbers not lower: state, items and ledger are byte-equal')
h, a = start((3, 5), ['m3']); a.close()
it, n9 = a.store.get(low['id']), a.store.get('u90')
r(it['src']['ids'] == ['m3'] and sorted(a.store.state['talk']) == ['m1', 'm2', 'm3'] and a.store.get(low2['id'])['src']['n'] == 2,
  'partial: numbers the node has keep their links')
r(a.store.state['mail'] == {'2': low2['id']} and list(a.store.state['sent']) == ['2'] and not a.store.state['held']
  and n9['src'] == {'kind': 'note', 'n': None, 'orig': 2, 'old_n': 9} and n9['copy'] is None, 'partial: higher numbers go')
h, a = start((0, 0), ['m1'])
r(a.store.state.get('renumbered') and [x for x in a.store.day() if x['ev'] == 'renumbered'], 'forgetting is written down')
r([a.store.get(x['id'])['state'] for x in (waits, low)] == ['dropped'] * 2 and a.store.get(waits['id'])['src']['old_ids'] == ['m2'],
  'an open item of a round that is gone ends as dropped')
a.sweep()
new = spoken(a, 'm1')
r(h.words == [] and new['id'] != old['id'] and new['state'] == 'queued', 'a new m1 gets its own item and not the old answer')
h.seen.clear()
seven = letter(h, a, 7, 'the new seven')
r(seven is not None and seven['id'] != low7['id'], 'a new letter with an old number becomes an item')
on(a, 'answer', low7['id'], 'yes')
r(len(h.sent) == 1 and h.sent[0]['re'] is None and h.sent[0]['to'] == '/x/sender' and 7 not in h.seen,
  'answering the old letter\'s item sends a letter of its own to the sender')
import attention_fwd
rec = os.path.join(W, 'copies4.jsonl')
with open(rec, 'w') as fh:
    for at, who in (('2000-01-01T00:00:00Z', 'stale'), ('2999-01-01T00:00:00Z', 'a'), ('2999-01-02T00:00:00Z', 'b')):
        fh.write(json.dumps({'at': at, 'copy': 4, 'orig': 3, 'from': who}) + '\n')
    fh.write(json.dumps({'at': '2000-01-01T00:00:00Z', 'copy': 6, 'orig': 5}) + '\n')
r(attention_fwd.copy_row(a, {'copies': rec}, 'orig', 3)['from'] == 'b' and attention_fwd.copy_row(a, {'copies': rec}, 'copy', 6) is None,
  'the copy record: rows from before are skipped, the newest wins')
a.close()
PY
out=$(python3 -I "$W/t.py" "$H" "$W" 2>&1)
printf '%s\n' "$out" | while IFS= read -r l; do :; done
while IFS= read -r l; do
  case "$l" in PASS*) pass=$((pass+1)); echo "$l";; FAIL*) fail=$((fail+1)); echo "$l";; *) echo "  $l";; esac
done <<< "$out"
finish
