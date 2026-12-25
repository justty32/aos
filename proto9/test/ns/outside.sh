#!/usr/bin/env bash
# outside.sh: harness ns-outside: a file system mounted outside after the start, and the kernel keyrings of what started the proc.
# Needs no root: it runs itself again under `outside.py world` (a user and mount namespace and keyrings of its own),
# boots a kernel there at <work>/r; each program writes its results in a folder the list lets it write.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init ns-outside "$1" "$2"
if [ -z "$NSOUT_WORLD" ] || [ "$(cat "$NSOUT_WORLD/userns" 2>/dev/null)" != "$(readlink /proc/self/ns/user)" ]; then
  rm -rf "$W"; mkdir -p "$W/world"
  exec python3 -I "$HERE/outside.py" world "$W/world" "$HERE/outside.sh" "$@"
fi
D=$NSOUT_WORLD; W=$(realpath "$W"); R=$W/r
trap 'timeout 20 aos-shutdown "$R" >/dev/null 2>&1' EXIT
if ! out=$(timeout 30 aos-boot "$R" 2>&1); then echo "FAIL boot"; echo "$out" | sed 's/^/  | /'; echo "$NAME: 0 pass, 1 fail"; exit 1; fi

ok() { if [ "$2" = 1 ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; [ -n "$3" ] && printf '%s\n' "$3" | sed 's/^/  | /'; fi; }
waitfor() { local i; for i in $(seq 100); do [ -e "$1" ] && return 0; sleep 0.1; done; return 1; }
val() { cat "$1" 2>/dev/null; }      # the content of a result file ('' when it is not there)
asked=0
ask() {   # ask mount|umount PATH: a tmpfs, done by the world this runs in
  asked=$((asked+1)); echo "$1 $2" > "$D/ask.new"; mv "$D/ask.new" "$D/ask-$asked"
  if waitfor "$D/did-$asked" && [ "$(val "$D/did-$asked")" = 0 ]; then return 0; fi
  ok "world-$1" 0 "$2: errno $(val "$D/did-$asked")"; return 1
}
run() {   # run NAME LIST BODY: start the folder NAME shut in by LIST; its .exec runs BODY (bash)
  mkdir -p "$W/$1"; echo "$2" > "$W/$1.json"
  printf '#!/usr/bin/env bash\n%s\n' "$3" > "$W/$1/.exec"; chmod +x "$W/$1/.exec"
  timeout 20 aos req "$R" kernel exec --name "$1" --log "$1.log" --ns "$W/$1.json" "$W/$1" 2>&1
}
stop() { timeout 20 aos req "$R" kernel kill "$1" >/dev/null 2>&1; }
log() { val "$R/kernel/procs/$1/$1.log"; }
waitgo='for i in $(seq 200); do [ -e "$O/go" ] && break; sleep 0.05; done'

# 1. rest hidden: ro/pre and elsewhere (not in the list) are mounted before the start; ro/post and rw/post after it
RO=$W/m/ro; RW=$W/m/rw; O=$RW/out; E=$W/m/elsewhere; mkdir -p "$RO/pre" "$RO/post" "$RW/post" "$O" "$E"
ask mount "$RO/pre" && echo PRE > "$RO/pre/mark"
ask mount "$E"
body="O='$O'; echo y > \"\$O/up\"; $waitgo
cat '$RO/pre/mark' > \"\$O/pre.mark\"
echo x 2>/dev/null > '$RO/pre/f'; echo \$? > \"\$O/pre.rc\"
echo x 2>/dev/null > '$RO/post/f'; echo \$? > \"\$O/ropost.rc\"
echo x 2>/dev/null > '$RW/post/f'; echo \$? > \"\$O/rwpost.rc\"
id -u > \"\$O/uid\"
bwrap --unshare-pid --ro-bind / / --dev /dev --proc /proc true 2> \"\$O/bw.err\"; echo \$? > \"\$O/bw.rc\"
trap 'echo y > \"\$O/term\"; exit 0' TERM
echo y > \"\$O/done\"
while :; do sleep 0.2; done"
LIST="{\"fs\":{\"rest\":\"hidden\",\"ro\":[\"sys\",\"$RO\"],\"rw\":[\"$RW\"]},\"net\":\"off\"}"
started=$(run m1 "$LIST" "$body")
if waitfor "$O/up"; then
  ask mount "$RO/post"; ask mount "$RW/post"
  before=$(grep -c " $E " /proc/self/mountinfo); ask umount "$E"
  held=$(for f in /proc/[0-9]*/mountinfo; do grep -q " $E " "$f" 2>/dev/null && echo "$f $(val "${f%info}/../comm")"; done)
  echo y > "$O/go"
  if waitfor "$O/done"; then
    ok mounts-ro-mounted-before-is-read-only $([ "$(val "$O/pre.mark")" = PRE ] && [ "$(val "$O/pre.rc")" != 0 ] && [ ! -e "$RO/pre/f" ] && echo 1 || echo 0)
    ok mounts-ro-mounted-later-cannot-be-written $([ "$(val "$O/ropost.rc")" != 0 ] && [ ! -e "$RO/post/f" ] && echo 1 || echo 0) \
      "write inside: rc=$(val "$O/ropost.rc"); in the mount outside: $(ls "$RO/post")"
    seen=$(ls "$RW/post"); ask umount "$RW/post"; under=$(ls "$RW/post")
    ok mounts-rw-mounted-later-is-not-the-outside-one $([ "$(val "$O/rwpost.rc")" = 0 ] && [ -z "$seen" ] && [ "$under" = f ] && echo 1 || echo 0) \
      "write inside: rc=$(val "$O/rwpost.rc"); in the mount outside: '$seen'; in the folder under it: '$under'"
    ok mounts-unmounted-outside-is-not-held-by-the-box $([ "$before" = 1 ] && [ -z "$held" ] && echo 1 || echo 0) "mounted before: $before; still in: $held"
    ok mounts-box-in-a-box-starts $([ "$(val "$O/bw.rc")" = 0 ] && echo 1 || echo 0) "rc=$(val "$O/bw.rc") $(val "$O/bw.err")"
    uid=$(val "$O/uid"); stop m1
    ok mounts-same-uid-and-kill-sends-sigterm $([ "$uid" = "$(id -u)" ] && waitfor "$O/term" && echo 1 || echo 0) "uid inside $uid, outside $(id -u)"
  else ok mounts-program-finished 0 "$(log m1)"; fi
else ok mounts-program-started 0 "$started
$(log m1)"; fi
stop m1

# 2. rest ro: what is mounted outside later is seen inside
RO=$W/n/ro; RW=$W/n/rw; O=$RW/out; mkdir -p "$RO/post" "$O"
body="O='$O'; echo y > \"\$O/up\"; $waitgo
cat '$RO/post/mark' > \"\$O/mark\" 2>/dev/null
echo y > \"\$O/done\"; exec sleep 300"
started=$(run m2 "{\"fs\":{\"rest\":\"ro\",\"ro\":[\"sys\",\"$RO\"],\"rw\":[\"$RW\"]},\"net\":\"off\"}" "$body")
if waitfor "$O/up"; then
  ask mount "$RO/post" && echo LATER > "$RO/post/mark"
  echo y > "$O/go"; waitfor "$O/done"
  ok mounts-rest-ro-later-mount-is-seen $([ "$(val "$O/mark")" = LATER ] && echo 1 || echo 0) "$(log m2)"
else ok mounts-rest-ro-program-started 0 "$started
$(log m2)"; fi
stop m2

# 3. keyrings: the keys are those of this world's own session, user and user session keyrings
if [ ! -e "$D/keys.json" ]; then echo "NOTE key cases skipped: no syscall numbers for $(uname -m) (no PASS counted)"; finish; exit; fi
RO=$W/k/ro; RW=$W/k/rw; mkdir -p "$RO" "$RW"; cp "$HERE/outside.py" "$D/keys.json" "$RO/"
got=$(timeout 10 python3 -I "$RO/outside.py" keys "$RO/keys.json" 2>&1)
ok keys-control-not-shut-in-reaches-them $(grep -qx session-read=reached <<<"$got" && grep -qx user-linked=reached <<<"$got" \
  && grep -qx usersession-linked=reached <<<"$got" && grep -qx own=ok <<<"$got" && echo 1 || echo 0) "$got"
trykeys() {   # trykeys NAME MORE: run `outside.py keys` shut in by rest hidden and MORE; sets got (empty when it did not finish)
  local O=$RW/$1; mkdir -p "$O"
  started=$(run "$1" "{\"fs\":{\"rest\":\"hidden\",\"ro\":[\"sys\",\"$RO\"],\"rw\":[\"$RW\"]},\"net\":\"off\"$2}" \
    "python3 -I '$RO/outside.py' keys '$RO/keys.json' > '$O/keys' 2>&1; echo y > '$O/done'; exec sleep 300")
  got=; if waitfor "$O/done"; then got=$(val "$O/keys"); else started="$started
$(log "$1")"; fi
  stop "$1"
}
trykeys k1 ''
ok keys-hidden-reaches-no-keyring-of-what-started-it $([ "$(grep -cE '^(session|user|usersession)-[a-z]+=errno [0-9]+$' <<<"$got")" = 6 ] && echo 1 || echo 0) "${got:-$started}"
trykeys k2 ',"ipc":"shared"'
ok keys-ipc-shared-not-the-session-keyring $([ "$(grep -cE '^session-(read|update)=errno [0-9]+$' <<<"$got")" = 2 ] && grep -qx own=ok <<<"$got" && echo 1 || echo 0) "${got:-$started}"
finish
