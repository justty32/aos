#!/usr/bin/env bash
# p-empty-words.sh checks that an empty word, or one starting with "-", is not taken as a root or a name: refused, nothing made, sent or started.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init empty-words "$1" "$2"
rm -rf "$W"; mkdir -p "$W/cwd" "$W/home" "$W/f" || exit 1
export HOME=$W/home      # a wrong program never reaches the real ~/aos (W was checked against it by init)
cd "$W/cwd" || exit 1

cleanup() {   # stops a kernel a failing case left there
  local k
  for k in "$W/k" "$W/boot" "$W/home/aos/run/root"; do
    if [ -d "$k/kernel" ]; then timeout -k 1 30 aos-shutdown "$k" >"$W/shutdown.out" 2>&1; fi
  done
}
trap cleanup EXIT

ok() { pass=$((pass+1)); echo "PASS $1"; }
no() { fail=$((fail+1)); echo "FAIL $1"; }
check() {   # check NAME RC SUBSTRING CMD...: exit RC, SUBSTRING in stdout or stderr ('-': unchecked), nothing new in the cwd
  local name=$1 want=$2 text=$3 rc extra
  shift 3
  timeout -k 1 10 "$@" >"$W/$name.out" 2>&1; rc=$?
  extra=$(ls -A)
  if [ "$rc" = "$want" ] && [ -z "$extra" ] && { [ "$text" = - ] || grep -Fq -- "$text" "$W/$name.out"; }; then
    ok "$name"
  else
    no "$name"
    printf '  want exit %s; got %s\n  cwd entries: %s\n' "$want" "$rc" "${extra:-none}"
    sed 's/^/  output: /' "$W/$name.out"
  fi
  if [ -n "$extra" ]; then find . -mindepth 1 -maxdepth 1 -exec rm -rf -- {} +; fi
}
gone() { if [ ! -e "$2" ] && [ ! -L "$2" ]; then ok "$1"; else no "$1"; echo "  made $2"; rm -rf -- "$2"; fi; }

dot='write . for the current folder'
check req-empty 2 "$dot" aos req '' x
check call-empty 2 "$dot" aos call '' x

printf 'keep' >"$W/f/old"
check write-option-old 2 'unknown option --append' aos write --append "$W/f/old" <<<new
if [ "$(cat "$W/f/old")" = keep ]; then ok write-option-kept; else no write-option-kept; fi
check write-option-missing 2 'nothing written' aos write --append "$W/f/missing" <<<new
gone write-option-not-made "$W/f/missing"
timeout -k 1 10 aos write -- -f <<<dash >"$W/write-dash.out" 2>&1      # still works
if [ "$(cat ./-f 2>/dev/null)" = dash ]; then ok write-dash-path; else no write-dash-path; fi
rm -f ./-f

check fork-empty 2 'K is empty' aos-fork '' p n --apply
check webchat-llm-empty 2 '<W> is empty' aos-webchat-llm '' </dev/null
# no kernel root there, so the old program stops too and mounts nothing: the message tells them apart
check p9ft-empty 2 'MOUNTPOINT is empty' "$H/lib/p9ft/p9ft" --root "$W/noroot" ''
check p9ft-ctl-empty 2 'MOUNTPOINT is empty' "$H/lib/p9ft/p9ft" --ctl '' view
# --model=human passes the model check, so it can stand where the desk goes
check human-llm-desk 2 '--desk needs a value' "$H/lib/llm/human-llm" --mode park --desk --model=human \
  <<<'{"round":[{"id":"a","text":"t"}]}'
check mail-copy-topic 2 'usage: mail_copy' "$H/lib/agent/butler/mail_copy" /butler --help </dev/null

check kernel-log-dash 2 'does not start with "-"' aos-kernel --log --help "$W/k"
if [ -d "$W/k/kernel" ]; then cleanup; fi
gone kernel-log-dash-nothing "$W/k"
check boot-log-dash 2 '--log takes a file name' aos-boot --log --help "$W/boot"      # still works
if [ -d "$W/boot/kernel" ]; then cleanup; fi
gone boot-log-dash-nothing "$W/boot"

check quotes-root-empty 0 - python3 -I -B - "$HERE/../../tool/quotes/lib" "$W/q" <<'P'
import os
import sys

sys.path.insert(0, sys.argv[1])
from aos_quotes import store

root = sys.argv[2]
os.makedirs(os.path.join(root, store.PARTS))
open(os.path.join(root, store.ENTRY), 'w').close()
os.environ['QUOTES_ROOT'] = root
assert store.find_root(None) == root
try:
    store.find_root('')
except store.QuotesError as e:
    assert e.code == 'RootMissing', e.code
else:
    raise SystemExit('an empty --root was taken')
P

check peer-hold-dash 0 - python3 -I -B - "$H/lib/peer/peer" <<'P'
import importlib.util
import sys
from importlib.machinery import SourceFileLoader

loader = SourceFileLoader('peer_prog', sys.argv[1])
peer = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
loader.exec_module(peer)
for argv in (['hold', '--help'], ['hold', '30m', '--help']):
    code, lines = peer.hold_or_go(None, argv, {})      # None: a refusal does not touch conf
    assert code == peer.BAD and len(lines) == 1 and 'not a time or a reason' in lines[0], (code, lines)
P
finish
