# srv_life.sh: part of srv.sh: the links over a shutdown and boot, the decl checks, the mounted view, a proc shut in.
out=$(aos-shutdown "$R" 2>&1) || die shutdown "$out"
out=$(aos-boot "$R" 2>&1) || die boot-again "$out"
for r in eca-kernel api-proxy api-local; do up "$S/$r"; done
t boot-check 0 "ok	api-local	$N/api-local	by hand
ok	api-proxy	$N/api-proxy	by hand
ok	eca-kernel	$N/eca-kernel	by hand" '' "$TOOL" --root "$R" check
for sp in kernel portable; do
  out=$(timeout 120 "$DECL_CHECK" "$R" --spec "$H/spec/proc/$sp" 2>&1); rc=$?
  eq "decl-$sp-exit" 0 "$rc"
  chk "decl-$sp-fits" '^summary	fits	' "$out"
  [ "$rc" = 0 ] || printf '%s\n' "$out" | sed 's/^/  | /'
done

if command -v fusermount3 >/dev/null && [ -e /dev/fuse ]; then
  out=$(timeout 60 aos-mount "$R" "$W/mnt" 2>&1) || die mount "$out"
  chk mount-procs '^yes$' "$([ -d "$W/mnt/llms/api-proxy" ] && echo yes || find "$W/mnt" -maxdepth 2)"
  M=$W/mnt/@${PLACE##*/}
  chk mount-srv-listed "^@${PLACE##*/}\$" "$(ls -A "$W/mnt" 2>&1)"
  eq mount-srv-link "$R/$PLACE/api-proxy" "$(readlink "$M/api-proxy" 2>&1)"
  eq mount-srv-real "$R/$PLACE" "$(readlink "$M/@real" 2>&1)"
  eq mount-srv-names "$( (ls -A "$S"; echo @real) | LC_ALL=C sort)" "$(ls -A "$M" 2>&1 | LC_ALL=C sort)"
  chk mount-srv-answers '^running$' "$(A "$M/api-proxy" state)"
  eq mount-srv-top-only '' "$([ -d "$W/mnt/llms" ] || echo "no llms"; ls -d "$W/mnt/llms/@${PLACE##*/}" 2>/dev/null)"
  aos-unmount "$W/mnt" >/dev/null 2>&1; eq mount-unmounted 0 "$?"
else
  echo "note: mounted view not checked: no fusermount3 or /dev/fuse here"
fi

if command -v bwrap >/dev/null && bwrap --ro-bind / / true 2>/dev/null; then
  mkdir -p "$W/cli"
  cat >"$W/cli/.exec" <<EOS
#!/bin/sh
"$H/bin/aos" req "$S/api-proxy" state </dev/null >"\$AOS_PROC_SELF/got" 2>&1; echo "rc \$?" >>"\$AOS_PROC_SELF/got"
exec sleep 60
EOS
  chmod +x "$W/cli/.exec"
  shut() {   # shut NAME PATH...: start cli with a list of the system, the install and PATHs; its answer is in $got
    local n=$1; shift
    python3 -I -c 'import json,sys; print(json.dumps({"fs": {"rest": "hidden", "ro": sys.argv[1:]}}))' /usr /bin /lib /lib64 /etc "$H" "$@" >"$W/$n.json"
    out=$(A "$R" kernel exec --name "$n" --log log --ns "$W/$n.json" "$W/cli") || die "exec-$n" "$out"
    waitfor grep -q '^rc ' "$P/$n/got"; got=$(cat "$P/$n/got" 2>&1)
    A "$R" kernel kill "$n" >/dev/null
  }
  shut shut-link "$S/api-proxy/.sock"
  chk ns-through-link '^rc 0$' "$got"
  chk ns-answer '^running$' "$got"
  shut shut-without
  chk ns-without-link '^rc [1-9]' "$got"
else
  echo "note: a proc shut in not checked: bwrap does not work here"
fi
