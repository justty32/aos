#!/usr/bin/env bash
# box.sh: harness ns-box: out here, nothing inside a shut-in instance (ns/list.json) picks the program aos runs or the socket it connects; eca open -a through aos call.
# Part 1, no kernel: a fake tree <work>/k (P with the record, Q without, I inside P) served by a small server. Part 2 (needs bwrap): a kernel at <work>/r, two ecas, a stub claude.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init ns-box "$1" "$2"
rm -rf "$W"; mkdir -p "$W/stub" "$W/work"; W=$(realpath "$W")
SRV= R= TM=aosbox$$
bye() {   # end what this harness started, and only that
  [ -n "$SRV" ] && kill "$SRV" 2>/dev/null; tmux -L $TM kill-server 2>/dev/null; rm -f "${TMUX_TMPDIR:-/tmp}/tmux-$(id -u)/$TM"
  [ -n "$R" ] && { aos req "$R/kernel/procs/plain" eca close; aos-shutdown "$R"; } >/dev/null 2>&1
}
trap bye EXIT
ok() { if [ "$2" = 0 ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; printf '%s\n' "$3" | sed 's/^/  | /'; fi; }
# f NAME RC|nz|any TEXT CMD...: the exit code, TEXT in the output ('' any), and no forged program ran
f() {
  local n=$1 want=$2 text=$3 got rc bad=0; shift 3
  rm -f "$W/mark"; got=$("$@" 2>&1); rc=$?
  case $want in any) ;; nz) [ $rc != 0 ] || bad=1;; *) [ $rc = "$want" ] || bad=1;; esac
  [ -z "$text" ] || printf '%s' "$got" | grep -qF -- "$text" || bad=1
  [ ! -e "$W/mark" ] || bad=1
  ok "$n" $bad "want rc=$want text=$text; got rc=$rc marker=$([ -e "$W/mark" ] && echo RAN || echo no)
$got"
}
in_() { local d=$1; shift; (cd "$d" && "$@"); }

# ---- part 1: the fake tree ----
K=$W/k/kernel/procs; P=$K/P; Q=$K/Q; I=$P/kernel/procs/I
LONG=$P/kernel/procs/$(printf 'x%.0s' $(seq 90))
mkdir -p "$P/ns" "$Q" "$I" "$LONG"; echo '{}' > "$P/ns/list.json"
clean() {   # clean X: X's programs as the install puts them, nothing forged
  rm -rf "$1/.exec" "$1/.aosm" "$1/meta.json" "$1/evil" "$1/m.json" "$1/eca" "$1/agent"; mkdir -p "$1/eca" "$1/agent/mail"
  python3 -c 'import sys; h, x = sys.argv[1:]; sys.path.insert(0, h + "/lib/base"); import aos_mt
aos_mt.place_stub(x + "/eca", h + "/lib/agent/eca/eca-attach"); aos_mt.place_stub(x + "/agent/mail", h + "/lib/agent/mail/mail-exec")' "$H" "$1"
}
evil() { rm -f "$1"; printf '#!/bin/sh\n: > "%s/mark"\necho FORGED\n' "$W" > "$1"; chmod +x "$1"; }
map() { printf '{"mapping": {"%s": "%s"}}\n' "$2" "$3" > "$1"; }   # map META KEY PATH
for x in "$P" "$Q" "$I" "$LONG"; do clean "$x" || echo "ns-box: place_stub failed"; done
python3 "$HERE/box-srv.py" "$H" "$W" "P=$P" "Q=$Q" "I=$I" "L=$LONG" > "$W/srv.log" 2>&1 &
SRV=$!
for _ in $(seq 50); do [ -s "$W/port" ] && break; sleep 0.1; done
[ -s "$W/port" ] || { ok server-up 1 "$(cat "$W/srv.log")"; finish; exit 1; }
said() { echo "the other eca words are requests: aos req $1 eca help x"; }   # only the install's eca-attach says this, with the root it found

# the install's program is reached, from out here, by path and from inside the folder
reach() {   # reach TAG X-AS-TYPED X-REAL
  f "$1-call" 2 "$(said "$3")" aos call "$2" eca help x
  f "$1-exec" 2 "$(said "$3")" aos exec "$2" eca help x
  f "$1-call-cwd" 2 "$(said "$3")" in_ "$2" aos call eca help x
  f "$1-exec-cwd" 2 "$(said "$3")" in_ "$2" aos exec eca help x
}
reach P "$P" "$P"; reach Q "$Q" "$Q"; reach I "$I" "$I"
for x in P Q I; do d=${!x}
  f $x-peek-call 0 "$x got eca peek status" aos call "$d" eca peek status
  t $x-peek-same 0 "$(aos req "$d" eca peek status 2>&1)" "" aos call "$d" eca peek status
done
evil "$Q/.exec"; f Q-own-exec-and-sock 2 "answers both ways" aos call "$Q" hello; rm "$Q/.exec"

# one forgery at a time, on the instance with the record and on the one inside it
for x in P I; do d=${!x}
  for k in exec meta aosm; do
    case $k in
      exec) rm "$d/eca/meta.json"; evil "$d/eca/.exec";;      # the meta would win over .exec
      meta) evil "$d/eca/evil"; map "$d/eca/meta.json" .exec evil;;
      aosm) evil "$d/eca/evil"; map "$d/eca/m.json" .exec evil; echo '{"meta": "m.json"}' > "$d/eca/.aosm";;
    esac
    reach "$x-eca-$k" "$d" "$d"
    f "$x-eca-$k-help" 0 "open" aos help "$d" eca
    f "$x-eca-$k-which" 0 "$H/lib/agent/eca/eca-attach" aos which call "$d" eca help x
    clean "$d"
  done
  for k in exec meta aosm; do
    case $k in
      exec) evil "$d/.exec";;
      meta) evil "$d/evil"; map "$d/meta.json" .exec evil;;
      aosm) evil "$d/evil"; map "$d/m.json" .exec evil; echo '{"meta": "m.json"}' > "$d/.aosm";;
    esac
    reach "$x-own-$k" "$d" "$d"
    f "$x-own-$k-run" 126 "shut in a namespace" aos exec "$d"
    f "$x-own-$k-req" 0 "$x got zz" aos call "$d" zz
    f "$x-own-$k-help" any "" aos help "$d"
    f "$x-own-$k-help-eca" 0 "open" aos help "$d" eca
    clean "$d"
  done
  rm -rf "$d/eca"; evil "$d/eca"
  f "$x-eca-file-itself" 126 "shut in a namespace" aos exec "$d/eca" help x
  f "$x-eca-file-attached" nz "" aos exec "$d" eca help x
  f "$x-eca-file-call" any "" aos call "$d" eca help x
  f "$x-eca-file-help" any "" aos help "$d" eca
  rm "$d/eca"; clean "$d"
  evil "$d/evil"; map "$d/meta.json" .ls evil
  f "$x-ls-meta" 126 "shut in a namespace" aos ls "$d"
  clean "$d"
  f "$x-ls-plain" 0 "eca" aos ls "$d"
  rm "$d/agent/mail/meta.json"; evil "$d/agent/mail/.exec"
  f "$x-mail" 0 "" aos exec "$d/agent" mail help
  f "$x-mail-itself" 0 "" aos exec "$d/agent/mail" help
  clean "$d"
done

# the socket: only the instance's own
sockq() {   # sockq NAME: neither way reaches Q, both fail
  rm -f "$W/log.Q"
  f "$1-req" nz "" aos req "$P" eca peek status
  f "$1-call" nz "" aos call "$P" eca peek status
  sleep 0.2; [ ! -s "$W/log.Q" ]; ok "$1-Q-untouched" $? "Q got: $(cat "$W/log.Q" 2>/dev/null)"
}
mkdir -p "$W/V/P/eca"; ln -s "$P" "$W/V/P/@real"; ln -s "$P/.sock" "$W/V/P/.sock"; ln -s "$P/eca/.exec" "$W/V/P/eca/.exec"   # as aos-mount shows it
f view-peek 0 "P got eca peek status" aos call "$W/V/P" eca peek status
rm "$P/eca/meta.json"; evil "$P/eca/.exec"
reach view "$W/V/P" "$P"
clean "$P"
mv "$P/.sock" "$W/P.sock"
ln -s "$Q/.sock" "$P/.sock"; sockq sock-link
rm -f "$W/log.Q"; f view-sock-link nz "" aos req "$W/V/P" eca peek status
[ ! -s "$W/log.Q" ]; ok view-sock-link-Q-untouched $? "Q got: $(cat "$W/log.Q" 2>/dev/null)"
rm "$P/.sock"; echo "tcp 127.0.0.1:$(cat "$W/port") tok" > "$P/.sock"; sockq sock-pointer
rm "$P/.sock"; map "$P/meta.json" .sock "$Q/.sock"; sockq sock-meta
mv "$W/P.sock" "$P/.sock"; rm -f "$W/log.Q"
f sock-meta-ignored 0 "P got eca peek status" aos req "$P" eca peek status
[ ! -s "$W/log.Q" ]; ok sock-meta-ignored-Q-untouched $? "Q got: $(cat "$W/log.Q" 2>/dev/null)"
clean "$P"
[ "${#LONG}" -gt 108 ]; ok long-is-long $? "$LONG"
f sock-long-req 0 "L got eca peek status" aos req "$LONG" eca peek status
f sock-long-call 0 "L got eca peek status" aos call "$LONG" eca peek status

# control: with the record gone the forged things are used again, so the checks above could see it
rm "$P/ns/list.json" "$P/eca/meta.json"; evil "$P/eca/.exec"; rm -f "$W/mark"
aos exec "$P" eca help x >/dev/null 2>&1
[ -e "$W/mark" ]; ok control-forged-runs $? "the forged eca/.exec did not run without ns/list.json"
clean "$P"; mv "$P/.sock" "$W/P.sock"; ln -s "$Q/.sock" "$P/.sock"
f control-link-followed 0 "Q got eca peek status" aos req "$P" eca peek status
kill "$SRV" 2>/dev/null; SRV=

. "$HERE/box-links.sh"
. "$HERE/box-live.sh"
