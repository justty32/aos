#!/usr/bin/env bash
# hide.sh: harness ns-hide: a proc shut in cannot rename or remove a folder on the way to a hidden path, so `hide` still holds at the next start.
# Boots a kernel of its own at <work>/r; each program writes its results as files in a folder the list lets it write, then sleeps.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init ns-hide "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
W=$(realpath "$W"); R=$W/r
FS='"ro":["sys"]'      # what a box needs to run bash
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT
if ! out=$(aos-boot "$R" 2>&1); then echo "FAIL boot"; echo "$out" | sed 's/^/  | /'; echo "$NAME: 0 pass, 1 fail"; exit 1; fi

ok() { if [ "$2" = 1 ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; [ -n "$3" ] && printf '%s\n' "$3" | sed 's/^/  | /'; fi; }
waitfor() { local i; for i in $(seq 100); do [ -e "$1" ] && return 0; sleep 0.1; done; return 1; }
val() { cat "$1" 2>/dev/null; }      # the content of a result file ('' when it is not there)
run() {   # run NAME LIST BODY: start the folder NAME shut in by LIST; its .exec counts its runs in $O/n and then runs BODY (bash)
  mkdir -p "$W/$1"; echo "$2" > "$W/$1.json"
  printf '#!/usr/bin/env bash\nn=$(( $(cat "%s/n" 2>/dev/null || echo 0) + 1 )); echo $n > "%s/n"\n%s\necho y > "%s/done$n"; exec sleep 300\n' "$O" "$O" "$3" "$O" > "$W/$1/.exec"
  chmod +x "$W/$1/.exec"
  aos req "$R" kernel exec --name "$1" --log "$1.log" --ns "$W/$1.json" "$W/$1" 2>&1
}
again() {   # again NAME: kill and start it again (a second run)
  aos req "$R" kernel kill "$1" >/dev/null 2>&1; aos req "$R" kernel start "$1" 2>&1
}

# 1. rest hidden (the default with fs), rw work3, hide work3/d/secret; control: e is not on the way, so it can be renamed
O=$W/work3/out; mkdir -p "$O" "$W/work3/d" "$W/work3/e"; echo MARKER-HIDDEN > "$W/work3/d/secret"
run h1 "{\"fs\":{$FS,\"rw\":[\"$W/work3\"],\"hide\":[\"$W/work3/d/secret\"]}}" "
mv '$W/work3/d' '$W/work3/d2' 2>/dev/null; echo \$? > '$O/mv.rc'
cat '$W/work3/d/secret' >/dev/null 2>&1; echo \$? > '$O/cat1.rc'
mv '$W/work3/e' '$W/work3/e2' 2>/dev/null; echo \$? > '$O/ctl.rc'
if [ \$n = 2 ]; then
  for p in d/secret d2/secret; do cat '$W/work3'/\$p > '$O'/c2.\${p%%/*} 2>/dev/null; echo \$? > '$O'/c2.\${p%%/*}.rc; done
  ls '$W/work3' > '$O/ls2'
fi" >/dev/null
if waitfor "$O/done1"; then
  ok "hidden-mv-of-folder-above-hidden-path-fails (rc=$(val "$O/mv.rc"))" $([ "$(val "$O/mv.rc")" != 0 ] && [ -n "$(val "$O/mv.rc")" ] && echo 1 || echo 0)
  ok "hidden-cat-hidden-fails" $([ "$(val "$O/cat1.rc")" != 0 ] && [ -n "$(val "$O/cat1.rc")" ] && echo 1 || echo 0)
  ok "hidden-control-folder-not-on-the-way-renamed" $([ "$(val "$O/ctl.rc")" = 0 ] && [ -d "$W/work3/e2" ] && echo 1 || echo 0)
  again h1 >/dev/null
  if waitfor "$O/done2"; then
    ok "hidden-run2-no-name-shows-the-secret" $([ -z "$(cat "$O"/c2.d "$O"/c2.d2 2>/dev/null)" ] && [ "$(val "$O/c2.d.rc")" != 0 ] && [ "$(val "$O/c2.d2.rc")" != 0 ] && echo 1 || echo 0) "$(cat "$O"/c2.* 2>&1)"
    ok "hidden-run2-ls-still-shows-d" $(grep -qx d "$O/ls2" 2>/dev/null && ! grep -qx d2 "$O/ls2" && echo 1 || echo 0) "$(val "$O/ls2")"
  else ok hidden-run2-ran 0 "$(val "$R/kernel/procs/h1/h1.log")"; fi
else ok hidden-run1-ran 0 "$(val "$R/kernel/procs/h1/h1.log")"; fi
aos req "$R" kernel kill h1 >/dev/null 2>&1

# 2. rest open, no rw list, hide t/a/b/secret: neither t/a nor t/a/b can be renamed; the sibling t/sib can
T=$W/t; O=$T/out; mkdir -p "$O" "$T/a/b" "$T/sib"; echo MARKER-HIDDEN > "$T/a/b/secret"
run h2 "{\"fs\":{\"rest\":\"open\",\"hide\":[\"$T/a/b/secret\"]}}" "
mv '$T/a' '$T/a2' 2>/dev/null; echo \$? > '$O/mva.rc'
mv '$T/a/b' '$T/a/b2' 2>/dev/null; echo \$? > '$O/mvb.rc'
mv '$T/sib' '$T/sib2' 2>/dev/null; echo \$? > '$O/mvs.rc'" >/dev/null
if waitfor "$O/done1"; then
  ok "open-mv-of-a-fails (rc=$(val "$O/mva.rc"))" $([ "$(val "$O/mva.rc")" != 0 ] && [ -n "$(val "$O/mva.rc")" ] && [ -d "$T/a" ] && echo 1 || echo 0)
  ok "open-mv-of-a-b-fails (rc=$(val "$O/mvb.rc"))" $([ "$(val "$O/mvb.rc")" != 0 ] && [ -n "$(val "$O/mvb.rc")" ] && [ -d "$T/a/b" ] && echo 1 || echo 0)
  ok "open-control-sibling-renamed" $([ "$(val "$O/mvs.rc")" = 0 ] && [ -d "$T/sib2" ] && echo 1 || echo 0)
else ok open-run1-ran 0 "$(val "$R/kernel/procs/h2/h2.log")"; fi
aos req "$R" kernel kill h2 >/dev/null 2>&1
finish
