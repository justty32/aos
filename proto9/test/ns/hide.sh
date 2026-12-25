#!/usr/bin/env bash
# hide.sh: harness ns-hide: `hide` holds under every name (links), and a proc shut in cannot rename a folder on the way to a hidden or read-only path or its instance.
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
run() {   # run NAME LIST BODY [CWD]: start the folder NAME shut in by LIST; its .exec counts its runs in $O/n and then runs BODY (bash)
  mkdir -p "$W/$1"; echo "$2" > "$W/$1.json"
  printf '#!/usr/bin/env bash\nn=$(( $(cat "%s/n" 2>/dev/null || echo 0) + 1 )); echo $n > "%s/n"\n%s\necho y > "%s/done$n"; exec sleep 300\n' "$O" "$O" "$3" "$O" > "$W/$1/.exec"
  chmod +x "$W/$1/.exec"
  aos req "$R" kernel exec --name "$1" --log "$1.log" --ns "$W/$1.json" ${4:+--cwd "$4"} "$W/$1" 2>&1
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
    ok "hidden-run2-no-name-shows-the-secret" $([ -z "$(cat "$O"/c2.d "$O"/c2.d2 2>/dev/null)" ] \
      && [ "$(val "$O/c2.d.rc")" != 0 ] && [ "$(val "$O/c2.d2.rc")" != 0 ] && echo 1 || echo 0) "$(cat "$O"/c2.* 2>&1)"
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

# 3-8. names through links, and the kernel's own folders. See: "PASS" wants every listed key to be its value in $O/r
R=$(realpath "$R"); echo '{}' > "$R/kernel/ns.json"      # a shared list, to have something of the kernel to look for
SEE='see() { if [ -e "$2" ]; then echo "$1=seen"; else echo "$1=no"; fi >> "$O/r"; }'
look() {   # look NAME CASE WANT... : wait for the program, then each WANT ("key=value") must be a line of $O/r
  local n=$1 c=$2 w bad=; shift 2
  if ! waitfor "$O/done1"; then ok "$c" 0 "$(val "$R/kernel/procs/$n/$n.log"; echo "$started")"; return; fi
  for w in "$@"; do grep -qx "$w" "$O/r" 2>/dev/null || bad="$bad $w"; done
  ok "$c" $([ -z "$bad" ] && echo 1 || echo 0) "want:$bad; got: $(tr '\n' ' ' < "$O/r")"
  aos req "$R" kernel kill "$n" >/dev/null 2>&1
}
see() {   # see NAME KEY PATH ...: the body that says of each PATH whether it is there
  printf 'O=%q\n%s\n' "$O" "$SEE"; while [ $# -gt 0 ]; do printf 'see %q %q\n' "$1" "$2"; shift 2; done
  echo 'touch "$AOS_PROC_SELF/mine" && echo own=ok >> "$O/r"'
}

# 3. a listed link to the folder that holds the kernel, the kernel hidden by its real path (control: without "hide" it is seen)
L3=$W.lk3; rm -f "$L3"; ln -s "$W" "$L3"      # beside <work>, not inside the folder it leads to
for n in h3c h3; do
  O=$W/out/$n; mkdir -p "$O"; hide=; [ $n = h3 ] && hide=",\"hide\":[\"$R\"]"
  body="$(see ls "$L3/r/.sock" lj "$L3/r/kernel/ns.json" rs "$R/.sock" rj "$R/kernel/ns.json")"
  started=$(run $n "{\"fs\":{\"rest\":\"hidden\",\"ro\":[\"sys\",\"$L3\"],\"rw\":[\"$O\"]$hide}}" "$body")
  if [ $n = h3c ]; then look $n linked-folder-control-seen ls=seen lj=seen; else look $n linked-folder-hidden-under-both-names ls=no lj=no rs=no rj=no own=ok; fi
done

# 4. the cwd given through a link, a hidden folder inside its real folder
mkdir -p "$W/real4/sec"; echo MARKER > "$W/real4/sec/secret"; echo plain > "$W/real4/plain"; ln -s "$W/real4" "$W/lk4"
O=$W/out/h4; mkdir -p "$O"
started=$(run h4 "{\"fs\":{$FS,\"rw\":[\"$O\"],\"hide\":[\"$W/real4/sec\"]}}" "$(see lp "$W/lk4/plain" l "$W/lk4/sec/secret" r "$W/real4/sec/secret" c sec/secret)" "$W/lk4")
look h4 linked-cwd-hidden-under-both-names lp=seen l=no r=no c=no

# 5. a listed link to a file under a hidden folder: the hide of another list file (here the shared one) holds; in the same file the link is a child given back
mkdir -p "$W/sec5"; echo MARKER > "$W/sec5/f"; echo OTHER > "$W/sec5/g"; ln -s "$W/sec5/f" "$W/lk5"
for n in h5 h5s; do
  O=$W/out/$n; mkdir -p "$O"; hide=",\"hide\":[\"$W/sec5\"]"; want=yes
  if [ $n = h5 ]; then echo "{\"fs\":{\"rest\":\"hidden\"$hide}}" > "$R/kernel/ns.json"; hide=; want=no; fi
  body="$(see g "$W/sec5/g")
grep -qs MARKER '$W/lk5' '$W/sec5/f' && echo read=yes >> '$O/r' || echo read=no >> '$O/r'"
  started=$(run $n "{\"fs\":{\"rest\":\"hidden\",\"ro\":[\"sys\",\"$W/lk5\"],\"rw\":[\"$O\"]$hide}}" "$body")
  look $n link-into-hidden-folder-$([ $n = h5 ] && echo other-file-not-given || echo same-file-given-back) read=$want g=no
  echo '{}' > "$R/kernel/ns.json"
done

# 6. the kernel's folder given writable: no folder on the way to the instance can be renamed (one that moves is moved back)
O=$W/out/h6; mkdir -p "$O"
body="for p in '$R/kernel/procs' '$R/kernel' '$R'; do
  if mv -T \"\$p\" \"\$p.moved\" 2>/dev/null; then mv -T \"\$p.moved\" \"\$p\"; echo \"moved=\$p\" >> '$O/r'; fi
done
echo tried=\$n >> '$O/r'"
started=$(run h6 "{\"fs\":{\"rest\":\"hidden\",\"ro\":[\"sys\"],\"rw\":[\"$R\",\"$O\"]}}" "$body")
if waitfor "$O/done1"; then
  ok kernel-rw-nothing-on-the-way-renamed $(grep -q '^moved=' "$O/r" && echo 0 || echo 1) "$(val "$O/r")"
  out=$(again h6)
  if waitfor "$O/done2"; then ok kernel-rw-starts-again $(grep -qx tried=2 "$O/r" && ! grep -q '^moved=' "$O/r" && echo 1 || echo 0) "$(val "$O/r")"
  else ok kernel-rw-starts-again 0 "$out"; fi
else ok kernel-rw-nothing-on-the-way-renamed 0 "$started"; fi
aos req "$R" kernel kill h6 >/dev/null 2>&1

# 7. control: in a plain rw folder a file is still renamed from one subfolder to another (os.rename: no copy on EXDEV)
O=$W/out/h7; mkdir -p "$O" "$W/w7/a" "$W/w7/b"; echo x > "$W/w7/a/f"
started=$(run h7 "{\"fs\":{$FS,\"rw\":[\"$W/w7\",\"$O\"]}}" "python3 -I -c 'import os; os.rename(\"$W/w7/a/f\", \"$W/w7/b/f\")' && echo ren=ok >> '$O/r'")
look h7 control-rename-between-subfolders ren=ok

# 8. rest open, "hide" names the kernel through a link
ln -s "$R" "$W/lk8"; O=$W/out/h8; mkdir -p "$O"
started=$(run h8 "{\"fs\":{\"rest\":\"open\",\"hide\":[\"$W/lk8\"]}}" "$(see ls "$W/lk8/.sock" lj "$W/lk8/kernel/ns.json" rs "$R/.sock" rj "$R/kernel/ns.json")")
look h8 hide-by-link-blocks-the-kernel ls=no lj=no rs=no rj=no own=ok
rm -f "$R/kernel/ns.json"

# 9-10. "ro" below something writable (an rw folder; the cwd): no folder on the way to it is renamed, so it holds after a restart
for n in h9 h10; do
  O=$W/out/$n; D=$W/$n.d; mkdir -p "$O" "$D/a/b"; echo original > "$D/a/b/ref"
  rw="\"$O\",\"$D\""; cwd=; what=rw; [ $n = h10 ] && { rw="\"$O\""; cwd=$D; what=cwd; }
  started=$(run $n "{\"fs\":{\"ro\":[\"sys\",\"$D/a/b\"],\"rw\":[$rw]}}" "
if mv '$D/a' '$D/x' 2>/dev/null; then echo mv=done >> '$O/r'; mkdir -p '$D/a/b'; touch '$D/a/b/ref'; else echo mv=fails >> '$O/r'; fi
if (echo changed > '$D/a/b/ref') 2>/dev/null; then echo w\$n=done >> '$O/r'; else echo w\$n=fails >> '$O/r'; fi" "$cwd")
  if waitfor "$O/done1"; then
    out=$(again $n)
    if waitfor "$O/done2"; then
      ok ro-below-$what-holds-after-restart $(grep -qx mv=fails "$O/r" && ! grep -q '=done' "$O/r" && grep -qx w2=fails "$O/r" \
        && [ "$(val "$D/a/b/ref")" = original ] && [ ! -e "$D/x" ] && echo 1 || echo 0) "$(val "$O/r"; ls "$D"; val "$D/a/b/ref")"
    else ok ro-below-$what-holds-after-restart 0 "$out"; fi
  else ok ro-below-$what-holds-after-restart 0 "$(val "$R/kernel/procs/$n/$n.log"; echo "$started")"; fi
  aos req "$R" kernel kill $n >/dev/null 2>&1
done

# 11. the source folder in a writable cwd: its .exec is read only, no folder above it is renamed
O=$W/out/h11; C=$W/c11; mkdir -p "$O" "$C/s/src"; echo "{\"fs\":{$FS,\"rw\":[\"$O\"]}}" > "$W/h11.json"
printf '#!/usr/bin/env bash\nif mv %q %q 2>/dev/null; then echo mv=done; else echo mv=fails; fi >> %q\ntouch %q\nexec sleep 300\n' \
  "$C/s" "$C/t" "$O/r" "$O/done1" > "$C/s/src/.exec"
chmod +x "$C/s/src/.exec"
started=$(aos req "$R" kernel exec --name h11 --log h11.log --ns "$W/h11.json" --cwd "$C" "$C/s/src" 2>&1)
look h11 source-folder-in-cwd-not-moved mv=fails
ok source-folder-still-there $([ -f "$C/s/src/.exec" ] && [ ! -e "$C/t" ] && echo 1 || echo 0) "$(ls "$C")"

# 12. a git tree rw and the cwd, two folders deep in it ro: work beside them goes on, the folders above them stay
O=$W/out/h12; T=$W/t12; mkdir -p "$O" "$T/wf/source" "$T/thinking/user"
echo s > "$T/wf/source/s"; echo u > "$T/thinking/user/u"; GIT_CONFIG_GLOBAL=/dev/null git -C "$T" init -q
body="export GIT_CONFIG_GLOBAL=/dev/null
t() { local k=\$1; shift; if \"\$@\" >/dev/null 2>&1; then echo \$k=ok; else echo \$k=fails; fi >> '$O/r'; }
ren() { python3 -I -c 'import os, sys; os.rename(sys.argv[1], sys.argv[2])' \"\$@\"; }
cd '$T'
t create eval 'echo 1 > wf/a && echo 1 > x && echo 1 > thinking/n && mkdir wf/dir x.d'
t edit eval 'echo 2 >> wf/a && echo 2 >> x && echo 2 >> thinking/n'
t renfile eval 'ren wf/a wf/b && ren x y && ren thinking/n thinking/m'
t rendir eval 'ren wf/dir wf/dir2 && ren x.d y.d'
t across mv wf/b thinking/b
t add git add -A
t commit git -c user.name=t -c user.email=t@example.invalid commit -q -m t
t mvwf mv wf wf2
t mvth mv thinking th2
t src eval 'echo no > wf/source/new'"
started=$(run h12 "{\"fs\":{\"rest\":\"ro\",\"rw\":[\"$T\",\"$O\"],\"ro\":[\"$T/wf/source\",\"$T/thinking/user\"]}}" "$body" "$T")
look h12 tree-with-ro-folders-still-works create=ok edit=ok renfile=ok rendir=ok across=ok add=ok commit=ok mvwf=fails mvth=fails src=fails
finish
