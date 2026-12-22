#!/usr/bin/env bash
# p-cut.sh checks what a kernel does at its start with a rename a cut-off kernel left half done.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init cut "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
R=$W/r
K=$R/kernel/procs/k1
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT

chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq "$2"; then
    pass=$((pass+1)); echo "PASS $1"
  else
    fail=$((fail+1)); echo "FAIL $1"
    printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'
  fi
}

bad_setup() {
  fail=$((fail+1)); echo "FAIL $1"
  sed 's/^/  | /' "$W/setup"
  finish
  exit 1
}

wait_for() {   # wait_for SECONDS CMD...
  local end=$((SECONDS + $1)); shift
  until "$@"; do
    (( SECONDS < end )) || return 1
    sleep 0.1
  done
}

status() { aos req "$1" kernel ls -l | awk -F'\t' -v id="$2" '$1 == id {print $2}'; }

cat >"$W/long" <<'SH'
#!/bin/sh
exec sleep 300
SH
chmod +x "$W/long"
aos-boot "$R" >"$W/setup" 2>&1 || bad_setup boot
aos req "$R" kernel exec --name k1 --log log.txt "$H/src/kernel" >"$W/setup" 2>&1 || bad_setup exec-k1
wait_for 5 test -S "$K/kernel/.sock" || bad_setup k1-socket

# The state a cut between "rename the root" and "write the registry" leaves.
aos req "$K" kernel exec --stopped --staging --name draft "$W/long" >"$W/setup" 2>&1 || bad_setup exec-draft
aos req "$R" kernel kill k1 >"$W/setup" 2>&1 || bad_setup kill-k1
mv "$K/kernel/procs/draft" "$K/kernel/procs/ready"
printf '{"from": "draft", "to": "ready"}' >"$K/kernel/rename.json"
aos req "$R" kernel start k1 >"$W/setup" 2>&1 || bad_setup start-k1
wait_for 5 test -S "$K/kernel/.sock" || bad_setup k1-socket-again
chk rename-finished '^stopped$' "$(status "$K" ready)"
out=$(aos req "$K" kernel start ready 2>&1)
chk rename-published '^0:$' "$?:$out"

finish
