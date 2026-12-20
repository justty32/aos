#!/usr/bin/env bash
# exec-link.sh: harness ns-exec-link: `kernel exec --ns` of a source folder whose .exec is a link (or goes through links) starts.
# Boots a kernel of its own at <work>/r; every start must run the script and must not be given the folder the link leads out of.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init ns-exec-link "$1" "$2"
rm -rf "$W"; mkdir -p "$W/elsewhere" "$W/real/bin"
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT
cat > "$W/elsewhere/prog.sh" <<SH
#!/bin/sh
echo started > "\$AOS_PROC_SELF/started"
[ -e "$W/elsewhere/secret" ] && echo seen >> "\$AOS_PROC_SELF/started"
exec sleep 300
SH
echo hidden > "$W/elsewhere/secret"
chmod +x "$W/elsewhere/prog.sh"
cp -p "$W/elsewhere/prog.sh" "$W/real/bin/prog.sh"
ln -s "$W/real" "$W/dirlink"
mkdir "$W/plain" "$W/rel" "$W/abs" "$W/chain" "$W/two"
cp -p "$W/elsewhere/prog.sh" "$W/plain/.exec"
ln -s ../elsewhere/prog.sh "$W/rel/.exec"
ln -s "$W/elsewhere/prog.sh" "$W/abs/.exec"
ln -s "$W/dirlink/bin/prog.sh" "$W/chain/.exec"
ln -s ../rel/.exec "$W/two/.exec"
echo '{"fs":{},"net":"off","ps":"own"}' > "$W/ns.json"
if ! out=$(aos-boot "$R" 2>&1); then echo "FAIL boot"; echo "$out" | sed 's/^/  | /'; fail=1; echo "$NAME: 0 pass, 1 fail"; exit 1; fi

check() {   # check NAME: exec the source folder, wait for its `started` file
  local n=$1 f="$R/kernel/procs/$1/started" out rc i got=
  out=$(aos req "$R" kernel exec --log "$n.log" --ns "$W/ns.json" "$W/$n" 2>&1); rc=$?
  for i in $(seq 50); do [ "$rc" = 0 ] && [ "$(cat "$f" 2>/dev/null)" = started ] && break; [ "$rc" = 0 ] || break; sleep 0.1; done
  got=$(cat "$f" 2>/dev/null)
  if [ "$rc" = 0 ] && [ "$got" = started ]; then pass=$((pass+1)); echo "PASS $n"
  else fail=$((fail+1)); echo "FAIL $n"; printf '  exec rc=%s\n%s\n%s\n  started file: %s\n' "$rc" "$out" "$(cat "$R/kernel/procs/$n/$n.log" 2>/dev/null)" "$got" | sed 's/^/  | /'; fi
  aos req "$R" kernel kill "$n" >/dev/null 2>&1
}
for n in plain rel abs chain two; do check "$n"; done
finish
