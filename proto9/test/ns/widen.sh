#!/usr/bin/env bash
# widen.sh: harness ns-widen: a proc shut in cannot widen its own namespace through its list file or a link it made.
# Boots a kernel of its own at <work>/r; each case starts a program (writes `started`) and must start, or be refused with nothing started.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init ns-widen "$1" "$2"
rm -rf "$W"; mkdir -p "$W/prog" "$W/lists"
W=$(realpath "$W"); R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT
printf '#!/bin/sh\necho started > "$AOS_PROC_SELF/started"\nexec sleep 300\n' > "$W/prog/.exec"; chmod +x "$W/prog/.exec"
if ! out=$(aos-boot "$R" 2>&1); then echo "FAIL boot"; echo "$out" | sed 's/^/  | /'; fail=1; echo "$NAME: 0 pass, 1 fail"; exit 1; fi

go() {   # go NAME LIST CWD [START]: exec (or `start` the stopped NAME), wait a moment; sets rc, out, got (the started file)
  local n=$1 i; rm -f "$R/kernel/procs/$n/started" 2>/dev/null
  if [ -n "$4" ]; then out=$(aos req "$R" kernel start "$n" 2>&1); rc=$?
  else out=$(aos req "$R" kernel exec --name "$n" --ns "$2" --cwd "$3" "$W/prog" 2>&1); rc=$?; fi
  for i in $(seq 30); do [ "$rc" = 0 ] && [ -e "$R/kernel/procs/$n/started" ] && break; [ "$rc" = 0 ] || break; sleep 0.1; done
  got=$(cat "$R/kernel/procs/$n/started" 2>/dev/null)
}
ok() {   # ok NAME: started
  if [ "$rc" = 0 ] && [ "$got" = started ]; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1 (rc=$rc)"; echo "$out" | sed 's/^/  | /'; fi
}
refused() {   # refused NAME WORDS: non-zero, one line, WORDS in it, no proc left, nothing started
  local lines; lines=$(printf '%s\n' "$out" | wc -l)
  if [ "$rc" != 0 ] && [ "$lines" = 1 ] && [ -z "$got" ] && printf '%s' "$out" | grep -q -- "$2" && ! aos req "$R" kernel ls 2>&1 | grep -qw "$1.*running"; then
    pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1 (rc=$rc, $lines lines)"; echo "$out" | sed 's/^/  | /'; fi
}
down() { aos req "$R" kernel kill "$1" >/dev/null 2>&1; }

# control: a list with an rw path and a cwd, kept elsewhere
mkdir -p "$W/w0/cwd"; echo '{"fs":{"rw":["'"$W"'/w0"],"ro":["/usr"]}}' > "$W/lists/ok.json"
go ctl "$W/lists/ok.json" "$W/w0/cwd"; ok control; down ctl

# N3: the list file under an rw path, then under the cwd
mkdir -p "$W/w1"; echo '{"fs":{"rw":["'"$W"'/w1"]}}' > "$W/w1/l.json"
go n3rw "$W/w1/l.json" "$W/w1"; refused n3rw 'list file'
mkdir -p "$W/w1b/c"; echo '{"fs":{"rw":["'"$W"'/w0"]}}' > "$W/w1b/c/l.json"
go n3cwd "$W/w1b/c/l.json" "$W/w1b/c"; refused n3cwd 'list file'

# N2: a folder on the way to the cwd, under the rw path, is swapped for a link at the next start
mkdir -p "$W/w2/sub/wr" "$W/out/wr"; echo '{"fs":{"rw":["'"$W"'/w2"]}}' > "$W/lists/w2.json"
go n2 "$W/lists/w2.json" "$W/w2/sub/wr"; ok n2-first; down n2
mv "$W/w2/sub" "$W/w2/sub.orig"; ln -s "$W/out" "$W/w2/sub"
go n2 "" "" start; refused n2 'link'
# a link above the cwd and outside every writable path is still followed
mkdir -p "$W/real/wr"; ln -s "$W/real" "$W/lnk"
go n2above "$W/lists/ok.json" "$W/lnk/wr"; ok n2-link-above-cwd; down n2above

finish
