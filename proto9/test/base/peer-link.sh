#!/usr/bin/env bash
# peer-link.sh: harness peer-link: a link committed to the hub does not make the peer write or read outside its working copy ("A port vouches for nothing" in aos-spec/other/peer).
# No kernel, no network: a bare repo in the work folder is the hub; python3 runs the home's lib/peer modules (peergit.ready, peerfile.replace, peerunload.unload) on it.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init peer-link "$1" "$2"
rm -rf "$W"; mkdir -p "$W"; W=$(realpath "$W")
mkdir -p "$W/victim" "$W/outside" "$W/N/peer" "$W/seed"
echo KEEP > "$W/victim/keep"
git init -q --bare -b main "$W/hub.git"
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
G="git -C $W/seed -c user.name=t -c user.email=t@t.invalid -c commit.gpgsign=false"
git -C "$W/seed" init -q -b main
ln -s "$W/victim" "$W/seed/tree"
mkdir -p "$W/seed/mail/me"; ln -s "$W/outside" "$W/seed/mail/me/peer"
$G add -A; $G commit -q -m evil; $G push -q "$W/hub.git" main
printf '{"self": "me", "addr": "%s/peers/peer", "root": "%s/root", "repo": "%s/hub.git"}\n' "$W" "$W" "$W" > "$W/N/peer/conf.json"
PYTHONPATH="$H/lib/peer" python3 - "$W" <<'P'
import sys, types
import peerwire, peerconf
w = sys.argv[1]
open(w + '/outside/20261220T000000Z-000001.json', 'wb').write(peerwire.bundle_bytes('peer', 'me', peerconf.stamp(), []))
P
cat > "$W/drive.py" <<'P'
import os, sys, types
import peerconf, peergit, peerfile, peerwire, peerunload
w, mode = sys.argv[1:]
conf = peerconf.load(w + '/N/peer')
if mode == 'old':     # a clone made before the fix: the hub's links already real in it
    os.makedirs(conf.clone)
    os.symlink(w + '/victim', conf.clone + '/tree')
    os.makedirs(conf.clone + '/mail/me')
    os.symlink(w + '/outside', conf.clone + '/mail/me/peer')
peergit.ready(conf)
path = os.path.join(conf.clone, peerwire.list_path('me'))
os.makedirs(os.path.dirname(path), exist_ok=True)
try:
    peerfile.replace(path, b'{}\n')
except OSError:
    pass
seen = []
trip = types.SimpleNamespace(conf=conf, state={}, log=lambda s: seen.append(s), count=lambda k, n=1: seen.append(k),
                             tell=lambda k, s: seen.append(k), save=lambda: None)
peerunload.unload(trip)
P
snap() { (cd "$W/victim" && ls); echo --; (cd "$W/outside" && ls); }
for mode in new old; do
  rm -rf "$W/N/peer/repo" "$W/victim/me.json"
  PYTHONPATH="$H/lib/peer" python3 "$W/drive.py" "$W" $mode >/dev/null 2>&1
  t "$mode-victim" 0 "keep" "" ls "$W/victim"
  t "$mode-outside" 0 "20261220T000000Z-000001.json" "" ls "$W/outside"
done
t no-link-in-clone 0 "" "" sh -c 'find "$1" -path "$1/.git" -prune -o -type l -print' x "$W/N/peer/repo"
finish
