#!/usr/bin/env bash
# list.sh: harness ns-list: what the paths of a list give inside a box: home/<rest>, devices, /tmp, a read-only cwd, a child given back under "hide"; more in list-links.sh.
# Boots a kernel of its own at <work>/r with HOME under <work>; each check reads what the program inside saw. Unit checks: list-unit.py.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init ns-list "$1" "$2"
rm -rf "$W"; mkdir -p "$W/home"
W=$(realpath "$W"); R=$W/r
TD=$(mktemp -d /tmp/aos-nslist.XXXXXX) || exit 2      # a folder of its own under /tmp, removed at the end
TAG=nslist$$
trap 'aos-shutdown "$R" >/dev/null 2>&1; rm -rf -- "$TD"' EXIT
if ! out=$(HOME=$W/home aos-boot "$R" 2>&1); then echo "FAIL boot"; echo "$out" | sed 's/^/  | /'; echo "$NAME: 0 pass, 1 fail"; exit 1; fi
R=$(realpath "$R")

ok() { if [ "$2" = 1 ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; [ -n "$3" ] && printf '%s\n' "$3" | sed 's/^/  | /'; fi; }
yes() { if "$@"; then echo 1; else echo 0; fi; }
# the helpers a program inside has: what it saw goes to $O/r as key=value lines
PRE='say() { echo "$1=$2" >> "$O/r"; }
see() { if [ -e "$2" ]; then say "$1" seen; else say "$1" no; fi; }
rd() { say "$1" "$(cat "$2" 2>/dev/null || echo NO)"; }
wr() { if ( echo w >> "$2" ) 2>/dev/null; then say "$1" ok; else say "$1" no; fi; }
dev() { if python3 -I -c "import os,sys; os.close(os.open(sys.argv[1], os.O_RDWR))" "$2" 2>/dev/null; then say "$1" ok; else say "$1" no; fi; }
try() { local k=$1; shift; if "$@" 2>/dev/null; then say "$k" ok; else say "$k" no; fi; }'
start() {   # start NAME BODY LIST...: the source folder $SRC (default $W/p/NAME) started with a --ns file per LIST; $O = $W/o/NAME. $CWD: --cwd
  local n=$1 body=$2 i=0 l src=${SRC:-$W/p/$1} a=(); shift 2
  O=$W/o/$n; mkdir -p "$O" "$src" "$W/l"; rm -f "$O/r" "$O/done"
  for l in "$@"; do i=$((i+1)); printf '%s\n' "${l//@O@/$O}" > "$W/l/$n.$i.json"; a+=(--ns "$W/l/$n.$i.json"); done
  printf '#!/usr/bin/env bash\nO=%q\n%s\n%s\necho y > "$O/done"; exec sleep 300\n' "$O" "$PRE" "$body" > "$src/.exec"; chmod +x "$src/.exec"
  started=$(aos req "$R" kernel exec --name "$n" --log "$n.log" "${a[@]}" ${CWD:+--cwd "$CWD"} "$src" 2>&1); src_rc=$?
}
finished() { local i; for i in $(seq 100); do [ -e "$W/o/$1/done" ] && return 0; [ "$src_rc" = 0 ] || return 1; sleep 0.1; done; return 1; }
look() {   # look NAME CASE WANT... : each WANT ("key=value") must be a line the program wrote
  local n=$1 c=$2 w bad=; shift 2
  if ! finished "$n"; then ok "$c" 0 "$started $(cat "$R/kernel/procs/$n/$n.log" 2>/dev/null)"; return; fi
  for w in "$@"; do grep -qx -- "$w" "$W/o/$n/r" 2>/dev/null || bad="$bad $w"; done
  ok "$c" "$(yes test -z "$bad")" "want:$bad; got: $(tr '\n' ' ' < "$W/o/$n/r")"
}
end() { aos req "$R" kernel kill "$1" >/dev/null 2>&1; }
refused() {   # refused NAME CASE WORDS LIST...: non-zero, every |-separated word of WORDS said, nothing started
  local n=$1 c=$2 words=$3 w bad=; shift 3
  start "$n" 'say ran yes' "$@"
  [ "$src_rc" != 0 ] || bad=started
  IFS='|' read -ra ws <<< "$words"
  for w in "${ws[@]}"; do printf '%s' "$started" | grep -qF -- "$w" || bad="$bad no:$w"; done
  [ ! -e "$W/o/$n/r" ] || bad="$bad ran"
  ok "$c" "$(yes test -z "$bad")" "$bad; said: $started"
  end "$n"
}
SYS='"sys"'

# ---- B10: home/<rest>
HM=$W/home; mkdir -p "$HM/x" "$HM/y"; echo MARK-X > "$HM/x/f"; echo MARK-Y > "$HM/y/f"
start b1 "rd x '$HM/x/f'; wr w '$HM/x/new'; see y '$HM/y/f'" "{\"fs\":{\"ro\":[$SYS],\"rw\":[\"home/x\",\"@O@\"]}}"
look b1 b10-home-rest-in-rw x=MARK-X w=ok y=no
ok b10-record-keeps-the-name "$(yes grep -q '"home/x"' "$R/kernel/procs/b1/ns/list.json")" "$(cat "$R/kernel/procs/b1/ns/list.json" 2>&1)"
end b1
start b2 "rd x '$HM/x/f'; rd y '$HM/y/f'" "{\"fs\":{\"rest\":\"ro\",\"rw\":[\"@O@\"],\"hide\":[\"home/y\"]}}"
look b2 b10-home-rest-in-hide x=MARK-X y=NO
end b2
refused b3 b10-home-dotdot-refused 'has ".." in it|"fs"."rw"' '{"fs":{"rw":["home/../x"]}}'

# ---- A5: a device named by itself
DEV=
for d in /dev/dxg /dev/kvm /dev/fuse; do
  python3 -I -c 'import os,sys,stat; assert stat.S_ISCHR(os.stat(sys.argv[1]).st_mode); os.close(os.open(sys.argv[1], os.O_RDWR))' "$d" 2>/dev/null && { DEV=$d; break; }
done
if [ -z "$DEV" ]; then echo "NOTE ns-list: no character device beside the box's own can be opened here; the device checks are skipped"
else
  ln -sfn "$DEV" "$W/devlink"
  start d1 "dev real '$DEV'" "{\"fs\":{\"ro\":[$SYS],\"rw\":[\"@O@\",\"$DEV\"]}}"; look d1 "a5-device-listed-opens ($DEV)" real=ok; end d1
  start d2 "see real '$DEV'" "{\"fs\":{\"ro\":[$SYS],\"rw\":[\"@O@\"]}}"; look d2 a5-device-not-listed-not-there real=no; end d2
  start d3 "dev real '$DEV'; dev link '$W/devlink'" "{\"fs\":{\"ro\":[$SYS],\"rw\":[\"@O@\",\"$W/devlink\"]}}"; look d3 a5-device-by-link-both-names real=ok link=ok; end d3
  start d4 "dev real '$DEV'" "{\"fs\":{\"rest\":\"ro\",\"rw\":[\"@O@\",\"$DEV\"]}}"; look d4 a5-device-rest-ro-opens real=ok; end d4
  start d5 "dev real '$DEV'; dev link '$W/devlink'" "{\"fs\":{\"rest\":\"open\",\"rw\":[\"$W/devlink\"]}}"; look d5 a5-device-rest-open-by-link real=ok link=ok; end d5
  refused d6 a5-device-in-ro-refused '"fs"."ro"|list it in "rw"' "{\"fs\":{\"ro\":[$SYS,\"$DEV\"]}}"
  refused d7 a5-device-in-ro-by-link-refused '"fs"."ro"|list it in "rw"' "{\"fs\":{\"ro\":[$SYS,\"$W/devlink\"]}}"
fi
ln -sfn /proc/version "$W/procl"; ln -sfn /sys/kernel "$W/sysl"
i=0
for c in '/dev|/dev itself' "/dev/disk|folder under /dev" '/dev/shm|under /dev' '/dev/pts/ptmx|terminals' '/dev/ptmx|terminals' \
  '/proc|/proc' '/sys/kernel|/sys' "$W/procl|/proc" "$W/sysl|/sys" '/dev/log|not a device'; do
  p=${c%%|*}; word=${c#*|}; i=$((i+1))
  [ -e "$p" ] || { echo "NOTE ns-list: $p is not here"; continue; }
  refused n$i "a5-refused $p" "\"fs\".\"rw\"|$word" "{\"fs\":{\"ro\":[$SYS],\"rw\":[\"$p\"]}}"
done

# ---- A8: /tmp
mkdir -p "$TD/d" "$TD/c" "$TD/other"; echo MARK-D > "$TD/d/f"; echo MARK-F > "$TD/file"; echo MARK-O > "$TD/other/f"; echo MARK-C > "$TD/c/f"
BODY="rd d '$TD/d/f'; rd f '$TD/file'; rd c f; wr cw newc; rd other '$TD/other/f'; wr tmp /tmp/$TAG; rd self \"\$0\" >/dev/null"
for rest in hidden ro; do
  rm -f "$TD/c/newc"
  SRC=$TD/p-$rest CWD=$TD/c start t-$rest "$BODY" "{\"fs\":{\"rest\":\"$rest\",\"ro\":[$SYS,\"$TD/d\",\"$TD/file\"],\"rw\":[\"@O@\"]}}"
  look t-$rest "a8-$rest-listed-cwd-program-below-tmp" d=MARK-D f=MARK-F c=MARK-C cw=ok other=NO tmp=ok
  ok "a8-$rest-tmp-is-private" "$(yes test ! -e "/tmp/$TAG")"
  end t-$rest
  refused tl-$rest "a8-$rest-tmp-listed-rw-refused" '"fs"."rw"|temp folder|below' "{\"fs\":{\"rest\":\"$rest\",\"ro\":[$SYS],\"rw\":[\"/tmp\"]}}"
  refused tr-$rest "a8-$rest-tmp-listed-ro-refused" '"fs"."ro"|temp folder|below' "{\"fs\":{\"rest\":\"$rest\",\"ro\":[$SYS,\"/tmp\"]}}"
  ln -sfn /tmp "$W/tmpl"
  refused tk-$rest "a8-$rest-tmp-by-link-refused" '"fs"."ro"|temp folder|below' "{\"fs\":{\"rest\":\"$rest\",\"ro\":[$SYS,\"$W/tmpl\"]}}"
  CWD=/tmp start tc-$rest "wr tmp /tmp/$TAG; rd other '$TD/other/f'" "{\"fs\":{\"rest\":\"$rest\",\"ro\":[$SYS],\"rw\":[\"@O@\"]}}"
  look tc-$rest "a8-$rest-cwd-tmp-starts-private" tmp=ok other=NO; end tc-$rest
done
ln -sfn "$TD/d" "$TD/dl"
start t3 "rd l '$TD/dl/f'; rd d '$TD/d/f'" "{\"fs\":{\"rest\":\"ro\",\"rw\":[\"@O@\"],\"ro\":[\"$TD/dl\"]}}"; look t3 a8-ro-listed-link-below-tmp l=MARK-D d=MARK-D; end t3
start t4 "rd other '$TD/other/f'" "{\"fs\":{\"rest\":\"open\",\"rw\":[\"/tmp\"]}}"; look t4 a8-open-with-tmp-listed-as-outside other=MARK-O; end t4
start t5 "wr tmp /tmp/$TAG; rd other '$TD/other/f'; rd d '$TD/d/f'" "{\"fs\":{\"rest\":\"ro\",\"rw\":[\"@O@\"],\"ro\":[\"$TD/d\"],\"hide\":[\"/tmp\"]}}"
look t5 a8-ro-hide-tmp-private-tmp-writable tmp=ok other=NO d=MARK-D
ok a8-ro-hide-tmp-outside-untouched "$(yes test ! -e "/tmp/$TAG")"; end t5
start t6 "rd root '$TD/other/f'; wr tmp /tmp/$TAG" "{\"fs\":{\"rest\":\"hidden\",\"ro\":[\"/\"],\"rw\":[\"@O@\"]}}"
look t6 a8-root-listed-tmp-still-private root=NO tmp=ok; end t6

# ---- A6: a cwd listed "ro"
C=$W/c6; mkdir -p "$C"; ln -sfn "$C" "$W/lc"
six() {   # six NAME CASE CWD WANT LIST...: may the program write in its cwd
  local n=$1 c=$2 cwd=$3 want=$4; shift 4
  CWD=$cwd start "$n" 'wr cw f6; see own "$AOS_PROC_SELF"; wr mine "$AOS_PROC_SELF/mine"' "$@"
  look "$n" "$c" "cw=$want" mine=ok; end "$n"
}
for rest in hidden ro; do
  six s1-$rest "a6-$rest-cwd-ro-is-read-only" "$C" no "{\"fs\":{\"rest\":\"$rest\",\"ro\":[$SYS,\"$C\"],\"rw\":[\"@O@\"]}}"
  six s2-$rest "a6-$rest-cwd-ro-named-by-link" "$C" no "{\"fs\":{\"rest\":\"$rest\",\"ro\":[$SYS,\"$W/lc\"],\"rw\":[\"@O@\"]}}"
  six s3-$rest "a6-$rest-cwd-by-link-named-real" "$W/lc" no "{\"fs\":{\"rest\":\"$rest\",\"ro\":[$SYS,\"$C\"],\"rw\":[\"@O@\"]}}"
  six s4-$rest "a6-$rest-cwd-ro-and-rw-writable" "$C" ok "{\"fs\":{\"rest\":\"$rest\",\"ro\":[$SYS,\"$C\"],\"rw\":[\"@O@\",\"$C\"]}}"
  six s5-$rest "a6-$rest-cwd-not-listed-writable" "$C" ok "{\"fs\":{\"rest\":\"$rest\",\"ro\":[$SYS],\"rw\":[\"@O@\"]}}"
  six s6-$rest "a6-$rest-cwd-ro-beaten-by-hide" "$C" no "{\"fs\":{\"rest\":\"$rest\",\"ro\":[$SYS,\"$C\"],\"rw\":[\"@O@\"]}}" "{\"fs\":{\"rest\":\"$rest\",\"hide\":[\"$C\"]}}"
done

# ---- A7: a child given back under "hide"
h=$W/h7; mkdir -p "$h/in"; echo MARK-IN > "$h/in/f"; echo MARK-SIB > "$h/sib"
LS="say ls \"\$(ls '$h' 2>/dev/null | tr '\n' ,)\""
SEEIN="rd in '$h/in/f'; rd sib '$h/sib'; wr w '$h/in/new'; case \$(ls '$h' 2>/dev/null) in *sib*) say lssib yes;; *) say lssib no;; esac"
start a1 "$SEEIN" "{\"fs\":{\"ro\":[$SYS,\"$h/in\"],\"rw\":[\"@O@\"],\"hide\":[\"$h\"]}}"; look a1 a7-ro-child-given-back in=MARK-IN sib=NO w=no lssib=no; end a1
start a2 "$SEEIN" "{\"fs\":{\"ro\":[$SYS],\"rw\":[\"@O@\",\"$h/in\"],\"hide\":[\"$h\"]}}"; look a2 a7-rw-child-given-back in=MARK-IN sib=NO w=ok lssib=no; end a2
for rest in ro open; do
  start a3-$rest "$SEEIN" "{\"fs\":{\"rest\":\"$rest\",\"rw\":[\"@O@\",\"$h/in\"],\"hide\":[\"$h\"]}}"
  look a3-$rest "a7-$rest-child-given-back" in=MARK-IN sib=NO w=ok lssib=no; end a3-$rest
done
a=$W/n; mkdir -p "$a/b/c/d"; echo A > "$a/fa"; echo B > "$a/b/fb"; echo C > "$a/b/c/fc"; echo D > "$a/b/c/d/fd"
start a4 "rd a '$a/fa'; rd b '$a/b/fb'; rd c '$a/b/c/fc'; rd d '$a/b/c/d/fd'; wr wb '$a/b/new'; wr wd '$a/b/c/d/new'" \
  "{\"fs\":{\"ro\":[$SYS,\"$a/b\"],\"rw\":[\"@O@\",\"$a/b/c/d\"],\"hide\":[\"$a\",\"$a/b/c\"]}}"
look a4 a7-four-levels a=NO b=B c=NO d=D wb=no wd=ok; end a4

HIDE="{\"fs\":{\"hide\":[\"$h\"]}}"
GIVE="{\"fs\":{\"ro\":[$SYS,\"$h/in\"],\"rw\":[\"@O@\"],\"hide\":[\"$h\"]}}"
PLAIN="{\"fs\":{\"ro\":[$SYS],\"rw\":[\"@O@\"],\"hide\":[\"$h\"]}}"
shared() { printf '%s\n' "$1" > "$R/kernel/ns.json"; }
shared "$HIDE"
start f1 "$SEEIN" "$GIVE"; look f1 a7-shared-hide-wins-over-the-ns-list in=NO sib=NO; end f1
rm -f "$R/kernel/ns.json"
start f2 "$SEEIN" "$GIVE" "$HIDE"; look f2 a7-other-file-hide-wins-order-1 in=NO sib=NO; end f2
start f3 "$SEEIN" "$HIDE" "$GIVE"; look f3 a7-other-file-hide-wins-order-2 in=NO sib=NO; end f3
shared "{\"fs\":{\"ro\":[\"$h/in\"],\"hide\":[\"$h\"]}}"
start f4 "$SEEIN" "$PLAIN"; look f4 a7-shared-gives-ns-list-hides-stays-hidden in=NO sib=NO; end f4
rm -f "$R/kernel/ns.json"
start f5 "$SEEIN" "$GIVE" "{\"fs\":{\"ro\":[$SYS]}}"; look f5 a7-silent-other-file-child-given in=MARK-IN sib=NO; end f5
start f6 "$SEEIN" "{\"fs\":{\"ro\":[$SYS]}}" "$GIVE"; look f6 a7-silent-other-file-child-given-order-2 in=MARK-IN sib=NO; end f6
ok a7-record-shows-the-given-child "$(yes grep -q "h7/in" "$R/kernel/procs/f5/ns/list.json")" "$(cat "$R/kernel/procs/f5/ns/list.json" 2>&1)"
ok a7-record-shows-no-beaten-entry "$(yes test -z "$(grep h7/in "$R/kernel/procs/f2/ns/list.json")")" "$(cat "$R/kernel/procs/f2/ns/list.json" 2>&1)"

# through links
ln -sfn "$h/in" "$W/lin"; ln -sfn "$h" "$W/lh"
start k1 "rd in '$W/lin/f'; rd real '$h/in/f'; rd sib '$h/sib'" "{\"fs\":{\"ro\":[$SYS,\"$W/lin\"],\"rw\":[\"@O@\"],\"hide\":[\"$h\"]}}"
look k1 a7-listed-link-to-the-child in=MARK-IN real=MARK-IN sib=NO; end k1
start k2 "rd real '$h/in/f'; rd sib '$h/sib'; rd lsib '$W/lh/sib'" "{\"fs\":{\"ro\":[$SYS,\"$h/in\"],\"rw\":[\"@O@\"],\"hide\":[\"$W/lh\"]}}"
look k2 a7-hide-by-link-child-given real=MARK-IN sib=NO lsib=NO; end k2
mkdir -p "$W/real9/sec/in"; echo MARK-IN > "$W/real9/sec/in/f"; echo MARK-SIB > "$W/real9/sec/sib"; ln -sfn "$W/real9" "$W/lk9"
for rest in hidden ro; do
  start k3-$rest "rd r '$W/real9/sec/in/f'; rd l '$W/lk9/sec/in/f'; rd rs '$W/real9/sec/sib'; rd ls '$W/lk9/sec/sib'" \
    "{\"fs\":{\"rest\":\"$rest\",\"ro\":[$SYS,\"$W/lk9\"],\"rw\":[\"@O@\",\"$W/real9/sec/in\"],\"hide\":[\"$W/real9/sec\"]}}"
  look k3-$rest "a7-$rest-hidden-inside-a-linked-folder-child-under-both-names" r=MARK-IN l=MARK-IN rs=NO ls=NO; end k3-$rest
done

# hostile: the folder above the hidden one is writable
g=$W/h9; mkdir -p "$g/up/h/in"; echo MARK-IN > "$g/up/h/in/f"; echo MARK-SIB > "$g/up/h/sib"
ATTACK="try mvh mv -T '$g/up/h' '$g/up/h2'; try mvup mv -T '$g/up' '$g/up2'; try mvin mv -T '$g/up/h/in' '$g/up/h/in2'
try um1 umount '$g/up/h'; try um2 umount '$g/up/h/in'; wr wh '$g/up/h/new'
for p in up/h up/h2 up2/h up2/h2; do cat '$g'/\$p/sib; done 2>/dev/null | grep -q MARK-SIB && say sib seen || say sib no
rd in '$g/up/h/in/f'"
start x1 "$ATTACK" "{\"fs\":{\"ro\":[$SYS],\"rw\":[\"@O@\",\"$g\",\"$g/up/h/in\"],\"hide\":[\"$g/up/h\"]}}"
look x1 a7-hostile-nothing-moves-nothing-seen mvh=no mvup=no mvin=no um1=no um2=no wh=no sib=no in=MARK-IN
ok a7-hostile-outside-as-it-was "$(yes test -f "$g/up/h/sib" -a -f "$g/up/h/in/f" -a ! -e "$g/up/h/new")"
end x1; rm -f "$W/o/x1/r" "$W/o/x1/done"
again=$(aos req "$R" kernel start x1 2>&1); src_rc=$?; started=$again
look x1 a7-hostile-after-kill-and-start mvh=no mvup=no sib=no in=MARK-IN; end x1

. "$HERE/list-links.sh"

# ---- unit checks
while IFS= read -r line; do
  case $line in
    'PASS '*) pass=$((pass+1)); echo "$line";;
    'FAIL '*) fail=$((fail+1)); echo "$line";;
    *) echo "  | $line";;
  esac
done < <(mkdir -p "$W/unit" && python3 "$HERE/list-unit.py" "$H" "$W/unit" 2>&1 || echo "FAIL unit-script-ran")
finish
