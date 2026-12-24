#!/usr/bin/env bash
# peer-served.sh: harness peer-served: "include" and "exclude" in a port's conf.json keep agents off the hub ("Agents left out" in aos-spec/other/peer).
# No kernel, no network: plain folders are the root and the ports; python3 runs the home's lib/peer modules on them (no git: the working copy is a folder).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init peer-served "$1" "$2"
rm -rf "$W"; mkdir -p "$W"; W=$(realpath "$W")
R=$W/root
for a in a a/kernel/procs/b ab c p; do mkdir -p "$R/kernel/procs/$a/agent/mail/door/spool"; done
mkdir -p "$W/peers/m3/peer"
# m2: the port under test, its agent is the proc p of the root; m3: a second port of the same machine
mkdir -p "$R/kernel/procs/p/peer"; ln -s "$R/kernel/procs/p" "$W/peers/m2"
conf() {   # conf PORT [more keys, each led by ", "] [repo] [branch]
  printf '{"self": "me", "addr": "%s/peers/%s", "root": "%s", "repo": "%s", "branch": "%s"%s}\n' \
    "$W" "$1" "$R" "${3:-hub}" "${4:-main}" "$2" > "$W/peers/$1/peer/conf.json"
}
cat > "$W/drive.py" <<'P'
import json, os, sys, types
import peeraddr, peerconf, peersync, peerstub, peertrip, peerunload, peerload, peerview, peerwire

w, mode = sys.argv[1:3]
port = sys.argv[3] if len(sys.argv) > 3 else 'm2'
folder = f'{w}/peers/{port}/peer'


def refused(e):
    print('refused', str(e).startswith(f'{w}/peers/m3/peer/conf.json'), 'nothing is sent' in str(e))


def real(rel):
    return peeraddr.real_of(w + '/root', rel)


def trip_of(conf):
    """A real Trip whose failure letters are written down instead of sent (no kernel runs)."""
    trip, sent = peertrip.Trip(conf), []
    trip.mail = lambda to, title, text, re=None, note='report': sent.append((to, title))
    return trip, sent


def left(path):
    return len([n for n in os.listdir(path) if not n.startswith('.')])


if mode == 'bad':
    try:
        peerconf.load(folder)
        print('taken')
    except peerconf.ConfError as e:
        print('refused', str(e).startswith(f'{folder}/conf.json: "{sys.argv[4]}" must be a list'))
    sys.exit()
conf = peerconf.load(folder)
if mode == 'list':      # what the port would publish: peersync's own writing of the list
    try:
        trip = peertrip.Trip(conf)
    except peerconf.ConfError as e:
        refused(e)
        sys.exit()
    peersync._own_list(trip)
    raw, _ = peerwire.read_list(os.path.join(conf.clone, peerwire.list_path('me')))
    print(' '.join(peerwire.parse_list(raw, 'me')[0]))
elif mode == 'run':     # a whole sync stops before the hub is touched, and frees the lock
    try:
        peersync.run(conf, {})
        print('ran')
    except peerconf.ConfError:
        fd = peerconf.take_lock(conf)
        print('told', 'm3/peer/conf.json' in peerconf.load_state(conf).get('conf_told', ''))
        print('raised', fd is not None, not os.path.exists(conf.path('phase')))
elif mode == 'status':
    line = peerview.status(conf)[-1]
    print(line.split(' (')[0] if 'cannot' in line else line)
elif mode == 'in':
    trip, sent = trip_of(conf)
    at = os.path.join(conf.clone, peerwire.mail_dir('me', 'm2'))
    os.makedirs(at)
    letters = [{'id': i, 'from': 'm2/root/x', 'to': 'me/root/' + rel, 'at': peerconf.stamp(), 'title': 't'}
               for i, rel in enumerate(['a', 'a/zz', 'ab'], 1)]
    bundle = os.path.join(at, '20261224T000000Z-000001.json')
    with open(bundle, 'wb') as f:
        f.write(peerwire.bundle_bytes('m2', 'me', peerconf.stamp(), letters))
    peerunload.unload(trip)
    for to, title in sent:
        print(to == f'{w}/peers/m2/root/x', title)
    print('a', left(real('a') + '/agent/mail/door/spool'), 'ab', left(real('ab') + '/agent/mail/door/spool'))
    print('bundle', os.path.exists(bundle), 'counts', trip.counts.get('bounced'), trip.counts.get('received'))
    with open(conf.path('log')) as f:
        log = f.read()
    print('log', f'"exclude" in {folder}/conf.json leaves out me/root/a\n' in log)
elif mode == 'out':
    trip, sent = trip_of(conf)
    peerstub.make(conf.stubs, 'x', trip.mail_exec)
    spool = os.path.join(conf.stubs, 'x', 'agent', 'mail', 'door', 'spool')
    for i, (who, reply) in enumerate([('a/b', None), ('c', 'a'), ('p', None), ('c', None)], 1):
        letter = {'id': i, 'from': real(who), 'to': f'{w}/peers/m2/root/x', 'at': peerconf.stamp(), 'title': 't'}
        if reply:
            letter['reply_to'] = real(reply)
        with open(os.path.join(spool, str(i)), 'w') as f:
            json.dump(letter, f)
    cargo = peerload.gather(trip)
    print('loaded', ' '.join(c[3]['from'] for c in cargo))
    for to, title in sent:
        print(to.replace(w, 'W'), title.replace(w, 'W'))
    print('in the stub', ' '.join(sorted(n for n in os.listdir(spool) if not n.startswith('.'))))
P
run() { PYTHONPATH="$H/lib/peer" PYTHONDONTWRITEBYTECODE=1 python3 "$W/drive.py" "$W" "$@"; }

conf m3 '' other
conf m2 ''
t no-keys 0 "a a/b ab c p" "" run list
conf m2 ', "exclude": ["a"]'
t exclude 0 "ab c p" "" run list
conf m2 ', "include": ["a"]'
t include 0 "a a/b p" "" run list
conf m2 ', "include": ["a"], "exclude": ["a/b"]'
t exclude-wins 0 "a p" "" run list
conf m2 ', "include": []'
t include-nothing 0 "p" "" run list

conf m2 ''
conf m3 ', "exclude": ["c"]'
t sibling-counts 0 "a a/b ab p" "" run list
conf m3 ', "exclude": ["c"]' other
t other-repo 0 "a a/b ab c p" "" run list
conf m3 ', "exclude": ["c"]' hub side
t other-branch 0 "a a/b ab c p" "" run list
conf m2 ', "exclude": ["ab"]'
conf m3 ', "exclude": ["c"]'
t same-list-m2 0 "a a/b p" "" run list m2
t same-list-m3 0 "a a/b p" "" run list m3

conf m2 ''
echo '{' > "$W/peers/m3/peer/conf.json"
t sibling-broken 0 "refused True True" "" run list
t sibling-broken-lock 0 "told True
raised True True" "" run run
t status-cannot 0 "agents shown: cannot say" "" run status
conf m3 ', "exclude": ["/c"]'
t sibling-bad-list 0 "refused True True" "" run list
conf m3 ', "exclude": ["/c"]' other
t other-hub-bad-list 0 "a a/b ab c p" "" run list

n=0
for bad in 'include "a"' 'include null' 'exclude ["/a"]' 'exclude ["a/"]' 'exclude [1]'; do
  n=$((n+1)); key=${bad%% *}
  conf m2 ", \"$key\": ${bad#* }"
  t "bad-value-$n" 0 "refused True" "" run bad m2 "$key"
done

conf m2 ', "exclude": ["a"]'
t status 0 "agents shown: 3 of 5" "" run status
no="this port takes no letters for that address"
t letters-in 0 "True not delivered to me/root/a: $no
True not delivered to me/root/a/zz: $no
a 0 ab 1
bundle False counts 2 1
log True" "" run in

rm -rf "$W/peers/m2/root"
conf m2 ', "exclude": ["a", "p"]'
why="is an agent this port leaves out (\"exclude\" in W/peers/m2/peer/conf.json)"
t letters-out 0 "loaded me/root/p me/root/c
W/root/kernel/procs/a/kernel/procs/b not carried to m2: \"from\" $why
W/root/kernel/procs/c not carried to m2: \"reply_to\" $why
in the stub 3 4" "" run out
finish
