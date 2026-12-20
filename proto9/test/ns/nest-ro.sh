#!/usr/bin/env bash
# nest-ro.sh: harness ns-nest-ro: a kernel shut in under a kernel (rest "ro", or "hidden" given what it needs) still starts a proc with `exec --ns`.
# Boots a kernel of its own at <work>/r, starts the kernel folder under it shut in, then asks that inner kernel to start a program.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init ns-nest-ro "$1" "$2"
rm -rf "$W"; mkdir -p "$W/d/prog"
W=$(realpath "$W"); R=$W/r; D=$W/d
trap 'aos req "$R" kernel kill nest-ro >/dev/null 2>&1; aos req "$R" kernel kill nest-hidden >/dev/null 2>&1; aos-shutdown "$R" >/dev/null 2>&1' EXIT
cat > "$D/prog/.exec" <<'SH'
#!/bin/sh
echo started > "$AOS_PROC_SELF/started"
exec sleep 300
SH
chmod +x "$D/prog/.exec"
echo '{"fs":{}}' > "$D/in.json"
echo '{"fs":{"rest":"ro"}}' > "$W/ro.json"
echo '{"fs":{"rest":"hidden","ro":["/usr","'"$D"'"]}}' > "$W/hidden.json"   # /usr: python3 and bwrap; $D: what the inner kernel is asked to read
if ! out=$(aos-boot "$R" 2>&1); then echo "FAIL boot"; echo "$out" | sed 's/^/  | /'; fail=1; echo "$NAME: 0 pass, 1 fail"; exit 1; fi

nest() {   # nest NAME LIST: the inner kernel shut in by LIST must start prog, which writes `started`
  local n=$1 out rc i got= inner; inner=$R/kernel/procs/$n
  out=$(aos req "$R" kernel exec --log inner.log --name "$n" --ns "$W/$2" "$H/src/kernel" 2>&1); rc=$?
  if [ "$rc" = 0 ]; then
    for i in $(seq 50); do aos req "$inner" kernel ls >/dev/null 2>&1 && break; sleep 0.1; done
    out=$(aos req "$inner" kernel exec --name p --ns "$D/in.json" "$D/prog" 2>&1); rc=$?
    for i in $(seq 50); do [ "$rc" = 0 ] && [ "$(cat "$inner/kernel/procs/p/started" 2>/dev/null)" = started ] && break; [ "$rc" = 0 ] || break; sleep 0.1; done
    got=$(cat "$inner/kernel/procs/p/started" 2>/dev/null)
  fi
  if [ "$rc" = 0 ] && [ "$got" = started ]; then pass=$((pass+1)); echo "PASS $n"
  else fail=$((fail+1)); echo "FAIL $n"; printf '  exec rc=%s\n%s\n%s\n  started file: %s\n' "$rc" "$out" "$(cat "$inner/inner.log" 2>/dev/null)" "$got" | sed 's/^/  | /'; fi
  aos req "$inner" kernel kill p >/dev/null 2>&1
  aos req "$R" kernel kill "$n" >/dev/null 2>&1
  for i in $(seq 50); do [ -S "$inner/.sock" ] || break; sleep 0.1; done
}
nest nest-ro ro.json
nest nest-hidden hidden.json
finish
