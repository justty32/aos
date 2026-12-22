#!/usr/bin/env bash
# env-default.sh: harness ns-env-default: a proc shut in by a list without "env" gets only the default names, not the kernel's whole env; a list with "env" gets only those; with rest "ro" a session bus outside /run/user is still covered.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init ns-env-default "$1" "$2"
rm -rf "$W"; mkdir -p "$W/d/prog"
W=$(realpath "$W"); R=$W/r; D=$W/d
trap 'aos req "$R" kernel kill dflt >/dev/null 2>&1; aos req "$R" kernel kill listed >/dev/null 2>&1; aos-shutdown "$R" >/dev/null 2>&1' EXIT
cat > "$D/prog/.exec" <<'SH'
#!/bin/sh
/usr/bin/env > "$AOS_PROC_SELF/env"
exec /bin/sleep 300
SH
chmod +x "$D/prog/.exec"
echo '{"fs":{}}' > "$W/none.json"
echo '{"fs":{},"env":["NS_ENV_SECRET"]}' > "$W/listed.json"
echo '{"fs":{"rest":"ro"}}' > "$W/ro.json"
mkdir -p "$D/bus"
cat > "$D/bus/.exec" <<'SH'
#!/bin/sh
[ -S "$(cat "$AOS_KERNEL/../bus-path")" ] && echo bus=seen > "$AOS_PROC_SELF/env" || echo bus=covered > "$AOS_PROC_SELF/env"
exec /bin/sleep 300
SH
chmod +x "$D/bus/.exec"
echo "$W/bus.sock" > "$W/bus-path"
python3 -c 'import socket, sys; socket.socket(socket.AF_UNIX).bind(sys.argv[1])' "$W/bus.sock"
export DBUS_SESSION_BUS_ADDRESS=unix:path=$W/bus.sock
if ! out=$(NS_ENV_SECRET=s3cret LANG=C.UTF-8 LC_TIME=C AOS_ENV_PROBE=yes aos-boot "$R" 2>&1); then
  echo "FAIL boot"; echo "$out" | sed 's/^/  | /'; fail=1; echo "$NAME: 0 pass, 1 fail"; exit 1
fi

run_ns() {   # run_ns NAME LIST [TARGET]: print the environment captured by the proc
  local file=$R/kernel/procs/$1/env i
  aos req "$R" kernel exec --name "$1" --ns "$W/$2" "$D/${3:-prog}" >/dev/null 2>&1 || return 1
  for i in $(seq 50); do
    [ ! -s "$file" ] || break
    sleep 0.1
  done
  [ -s "$file" ] && cat "$file"
}

check() {
  local name=$1 env=$2
  shift 2
  if "$@" <<< "$env"; then
    pass=$((pass+1)); echo "PASS $name"
  else
    fail=$((fail+1)); echo "FAIL $name"
    printf '%s\n' "$env" | sed -n 's/^\([A-Za-z_][A-Za-z_0-9]*\)=.*/  | \1/p'
  fi
}

dflt_keeps() {
  local env pattern
  env=$(cat)
  for pattern in '^PATH=' '^HOME=' '^LANG=C\.UTF-8$' '^LC_TIME=C$' '^AOS_HOME=' '^AOS_ENV_PROBE=yes$' '^AOS_PROC_SELF='; do
    grep -q "$pattern" <<< "$env" || return 1
  done
}

dflt_drops() {
  local env
  env=$(cat)
  [ -n "$env" ] && ! grep -q '^NS_ENV_SECRET=' <<< "$env"
}

listed_only() {
  local env
  env=$(cat)
  grep -qx 'NS_ENV_SECRET=s3cret' <<< "$env" && grep -q '^AOS_PROC_SELF=' <<< "$env" &&
    ! grep -Eq '^(PATH|AOS_ENV_PROBE)=' <<< "$env"
}

dflt=$(run_ns dflt none.json)
check dflt-keeps "$dflt" dflt_keeps
check dflt-drops "$dflt" dflt_drops
listed=$(run_ns listed listed.json)
check listed-only "$listed" listed_only
bus=$(run_ns bus ro.json bus)
check ro-covers-bus "$bus" grep -qx bus=covered
for i in dflt listed bus; do aos req "$R" kernel kill "$i" >/dev/null 2>&1; done
finish
