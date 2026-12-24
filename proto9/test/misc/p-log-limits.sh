#!/usr/bin/env bash
# p-log-limits.sh checks "Log limits" in aos-spec/proc/kernel/log: log_max and log_keep in K/kernel/conf.json.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init log-limits "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
rm -rf "$W"; mkdir -p "$W"
R=$W/r
cleanup() { aos-shutdown "$R" >/dev/null 2>&1; }
trap cleanup EXIT
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
printf '#!/bin/sh\nexec sleep 300\n' >"$W/long"; chmod +x "$W/long"
conf() { printf '%s\n' "$1" >"$R/kernel/conf.json"; }
fill() {   # fill FILE BYTES: lines of 10 bytes
  python3 -I -c 'import sys; open(sys.argv[1], "w").write("filler-99\n" * (int(sys.argv[2]) // 10))' "$1" "$2"
}
size() { stat -c %s "$1"; }
kept() { grep -c '^filler' "$1"; }
L=$R/kernel/procs/p1/log.txt
again() {   # again BYTES: stop p1, give its log that many bytes of old lines, start it
  aos req "$R" kernel kill p1 >/dev/null 2>&1; fill "$L" "$1"; aos req "$R" kernel start p1 >"$W/start" 2>&1
}

mkdir -p "$R/kernel"; conf '{"log_max": 2000, "log_keep": 500}'; fill "$R/k.txt" 3000
aos-boot --log k.txt "$R" >"$W/setup" 2>&1 || { sed 's/^/  | /' "$W/setup"; echo "log-limits: 0 pass, 1 fail"; exit 1; }
chk kernel-own-cut '^49$' "$(kept "$R/k.txt")"
aos req "$R" kernel exec --log log.txt --name p1 "$W/long" >"$W/setup" 2>&1
again 1990
chk under-max-kept '^199$' "$(kept "$L")"
again 3000
chk over-max-cut '^49$' "$(kept "$L")"
chk separator-after '^.* kernel: starting .*long$' "$(tail -n 1 "$L")"
conf '{"log_max": 0}'; again 2000000
chk zero-never-cuts '^200000$' "$(kept "$L")"
conf '{"log_max": 100, "log_keep": 9000}'; again 3000
chk keep-capped-at-max '^9$' "$(kept "$L")"
conf '{"log_max": "big"}'; again 1100000
chk wrong-value-default '^65[0-9][0-9]$' "$(kept "$L")"
chk wrong-value-said '"log_max" is "big"' "$(grep -v ^filler "$R/k.txt" | grep log_max)"
rm "$R/kernel/conf.json"; again 1100000
chk no-file-default '^65[0-9][0-9]$' "$(kept "$L")"
finish
