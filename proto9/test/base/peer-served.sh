#!/usr/bin/env bash
# peer-served.sh: harness peer-served: a port shows the agents its conf.json lists in "expose" and no other ("Agents shown" in aos-spec/other/peer).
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
import json, os, sys
import peeraddr, peerconf, peerexpose, peersync, peerstub, peertrip, peerunload, peerload, peerview, peerwire

w, mode = sys.argv[1:3]
port = sys.argv[3] if len(sys.argv) > 3 else 'm2'
folder = f'{w}/peers/{port}/peer'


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
        print('refused', str(e).startswith(f'{folder}/conf.json: "expose" must be a list'))
    sys.exit()
conf = peerconf.load(folder)
if mode == 'list':      # what a sync publishes: peersync's own writing of the list; twice, so what is said once shows
    for _ in range(2):
        trip = peertrip.Trip(conf)
        peersync._own_list(trip)
        trip.save()
    raw, _ = peerwire.read_list(os.path.join(conf.clone, peerwire.list_path('me')))
    print(' '.join(peerwire.parse_list(raw, 'me')[0]))
elif mode == 'log':     # the log's lines without their time; then the log is taken away
    if os.path.exists(conf.path('log')):
        with open(conf.path('log')) as f:
            print(''.join(x.split(' peer: ', 1)[1] for x in f).replace(w, 'W'), end='')
        os.unlink(conf.path('log'))
elif mode == 'status':
    print(peerview.status(conf)[-1].replace(w, 'W'))
elif mode == 'expose':
    code, lines = peerexpose.words(conf, sys.argv[4:])
    print('\n'.join([str(code)] + lines).replace(w, 'W'))
elif mode == 'in':
    trip, sent = trip_of(conf)
    at = os.path.join(conf.clone, peerwire.mail_dir('me', 'm2'))
    os.makedirs(at)
    letters = [{'id': i, 'from': 'm2/root/x', 'to': 'me/root/' + rel, 'at': peerconf.stamp(), 'title': 't'}
               for i, rel in enumerate(['a', 'a/zz', 'ab', 'late'], 1)]
    bundle = os.path.join(at, '20261224T000000Z-000001.json')
    with open(bundle, 'wb') as f:
        f.write(peerwire.bundle_bytes('m2', 'me', peerconf.stamp(), letters))
    peerunload.unload(trip)
    for to, title in sent:
        print(to == f'{w}/peers/m2/root/x', title)
    print('a', left(real('a') + '/agent/mail/door/spool'), 'ab', left(real('ab') + '/agent/mail/door/spool'))
    print('bundle', os.path.exists(bundle), 'counts', trip.counts.get('bounced'), trip.counts.get('received'))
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

ex() {   # ex ROOT... -> the "expose" key of a conf
  local s=''; for a in "$@"; do s="$s${s:+, }\"$a\""; done; printf ', "expose": [%s]' "$s"
}
P=$R/kernel/procs; A=$P/a; B=$A/kernel/procs/b
conf m3 '' other

conf m2 ''
t no-key 0 "p" "" run list
conf m2 "$(ex)"
t empty-list 0 "p" "" run list
conf m2 "$(ex "$A")"
t only-what-is-listed 0 "a p" "" run list
mkdir -p "$P/late/agent/mail/door/spool" "$A/kernel/procs/late/agent/mail/door/spool"
t no-tree-walk 0 "a p" "" run list
conf m2 "$(ex "$A" "$P/late")"
t registered-now 0 "a late p" "" run list

mkdir -p "$P/kern"; rm -f "$P/p/peer/log"
conf m2 "$(ex "$B" "$P/gone" "$P/kern" "$A/")"
not="W/root/kernel/procs/gone (nobody is at that address), W/root/kernel/procs/kern (no mailbox there (not an agent)), W/root/kernel/procs/a/ (not an agent root under W/root)"
t missing-skipped 0 "a/b p" "" run list
t missing-said-once 0 "not published: $not" "" run log
t status 0 "exposed: 1; not published: $not" "" run status

conf m2 "$(ex "$A")"
conf m3 "$(ex "$P/c")"
t same-hub-m2 0 "a c p" "" run list m2
t same-hub-m3 0 "a c p" "" run list m3
conf m3 "$(ex "$P/c")" hub side
t other-branch 0 "a p" "" run list
conf m3 "$(ex "$P/c")" other
t other-repo 0 "a p" "" run list
conf m2 "$(ex "$A" "$P/ab")"
echo '{' > "$W/peers/m3/peer/conf.json"; rm -f "$P/p/peer/log"
t other-broken-list-stays 0 "a p" "" run list
stays="the list of me stays as it is, because another port may share it and its settings cannot be used"
t other-broken-said-once 0 "for the port's agent: $stays: W/peers/m3/peer/conf.json is not JSON (JSONDecodeError)" "" run log
conf m3 "$(ex "$P/c")"

n=0
for bad in '"a"' null '[1]'; do
  n=$((n+1)); conf m2 ", \"expose\": $bad"
  t "bad-value-$n" 0 "refused True" "" run bad
done

conf m2 ''; c=W/peers/m2/peer/conf.json
t words-add 0 "0
added W/root/kernel/procs/ab to \"expose\" of $c; the next sync publishes it" "" run expose m2 add "$P/ab/"
t words-ls 0 "0
W/root/kernel/procs/ab	shown" "" run expose m2 ls
t words-publish 0 "ab c p" "" run list
t words-rm 0 "0
took W/root/kernel/procs/ab out of \"expose\" of $c; the next sync takes it off the list, unless another port on this hub shows it" \
  "" run expose m2 rm "$P/ab"
t words-gone 0 "c p" "" run list

conf m2 "$(ex "$P/ab" "$P/c")"
no="this port takes no letters for that address"
t letters-in 0 "True not delivered to me/root/a: $no
True not delivered to me/root/a/zz: $no
True not delivered to me/root/late: $no
a 0 ab 1
bundle False counts 3 1" "" run in

rm -rf "$W/peers/m2/root"
why="is an agent this port does not show (not in \"expose\" of $c)"
t letters-out 0 "loaded me/root/p me/root/c
W/root/kernel/procs/a/kernel/procs/b not carried to m2: \"from\" $why
W/root/kernel/procs/c not carried to m2: \"reply_to\" $why
in the stub 3 4" "" run out
finish
