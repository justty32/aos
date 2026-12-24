#!/usr/bin/env bash
# list-links.sh: part of harness ns-list, sourced by list.sh (not run by itself): a read-only cwd with rest "open", "/" listed, devices and terminals
# named where they are refused, and names through links.

# ---- a cwd named "ro" whose entry another file's hide beat is read only with rest "open" too
six s7-open a6-open-cwd-ro-beaten-by-hide "$C" no "{\"fs\":{\"rest\":\"open\",\"ro\":[\"$C\"]}}" "{\"fs\":{\"rest\":\"open\",\"hide\":[\"$C\"]}}"

# ---- "/" listed with rest hidden: the box's own /dev and /proc, no /sys
ln -sfn / "$W/rootl"; init1=$(tr '\0' ',' < /proc/1/cmdline)
i=0
for root in / "$W/rootl"; do
  i=$((i+1))
  start sl$i "[ \"\$(tr '\\0' ',' < /proc/1/cmdline)\" = '$init1' ] && say init machine || say init own; see cg /sys/fs/cgroup; say sys \"\$(ls /sys 2>/dev/null | wc -l)\"; wr null /dev/null" \
    "{\"fs\":{\"ro\":[\"$root\"],\"rw\":[\"@O@\"]}}"
  look sl$i "a8-root-listed-$i-own-dev-proc-no-sys" init=own cg=no sys=0 null=ok; end sl$i
done

# ---- a device named in "ro" is refused for every rest; terminals with rest ro too
if [ -n "$DEV" ]; then
  for rest in ro open; do
    refused d8-$rest "a5-device-in-ro-refused-rest-$rest" '"fs"."ro"|list it in "rw"' "{\"fs\":{\"rest\":\"$rest\",\"ro\":[$SYS,\"$DEV\"]}}"
  done
fi
i=0
for c in 'ro|/dev/ptmx' 'rw|/dev/ptmx' 'ro|/dev/pts/ptmx' 'rw|/dev/pts/ptmx'; do
  k=${c%%|*}; p=${c#*|}; i=$((i+1))
  refused pt$i "a5-rest-ro-terminals-refused $k $p" "\"fs\".\"$k\"|terminals" "{\"fs\":{\"rest\":\"ro\",\"$k\":[\"$p\"]}}"
done
start pt9 "say started yes" "{\"fs\":{\"rest\":\"open\",\"rw\":[\"/dev/ptmx\"]}}"; look pt9 a5-rest-open-ptmx-as-today started=yes; end pt9

# ---- names through links: an absolute one, a relative one, one link to another
L=$W/lk; mkdir -p "$L/real/dir/sec/in" "$L/box"
echo MARK-R > "$L/real/dir/f"; echo MARK-IN > "$L/real/dir/sec/in/f"; echo MARK-SIB > "$L/real/dir/sec/sib"
ln -sfn "$L/real" "$L/abs"; ln -sfn real "$L/rel"; ln -sfn "$L/abs" "$L/two"; ln -sfn "$L/real" "$L/box/inner"
for rest in hidden ro open; do
  start ln-$rest "rd a '$L/abs/dir/f'; rd r '$L/rel/dir/f'; rd t '$L/two/dir/f'; rd real '$L/real/dir/f'" \
    "{\"fs\":{\"rest\":\"$rest\",\"ro\":[$SYS,\"$L/abs\",\"$L/rel\",\"$L/two\"],\"rw\":[\"@O@\"]}}"
  look ln-$rest "f6-$rest-listed-links" a=MARK-R r=MARK-R t=MARK-R real=MARK-R; end ln-$rest
  for k in abs rel two; do
    rm -f "$L/real/dir/new"
    CWD=$L/$k/dir start cw-$rest-$k "rd c f; wr cw new; rd n '$L/$k/dir/f'" "{\"fs\":{\"rest\":\"$rest\",\"ro\":[$SYS],\"rw\":[\"@O@\"]}}"
    look cw-$rest-$k "f6-$rest-cwd-by-$k-link" c=MARK-R cw=ok n=MARK-R; end cw-$rest-$k
  done
  rm -f "$L/real/dir/new"
  BODY="rd a '$L/abs/dir/sec/in/f'; rd real '$L/real/dir/sec/in/f'; rd sa '$L/abs/dir/sec/sib'; rd st '$L/two/dir/sec/sib'; rd sr '$L/real/dir/sec/sib'"
  start hl-$rest "$BODY" "{\"fs\":{\"rest\":\"$rest\",\"ro\":[$SYS,\"$L/abs\",\"$L/two\",\"$L/real/dir/sec/in\"],\"rw\":[\"@O@\"],\"hide\":[\"$L/real/dir/sec\"]}}"
  look hl-$rest "f6-$rest-hidden-under-a-link-holds-under-every-name" a=MARK-IN real=MARK-IN sa=NO st=NO sr=NO; end hl-$rest
done
start ib "rd v '$L/box/inner/dir/f'" "{\"fs\":{\"ro\":[$SYS,\"$L/box\",\"$L/box/inner\"],\"rw\":[\"@O@\"]}}"
look ib f6-hidden-link-inside-a-listed-folder v=MARK-R; end ib

# ---- more than one name: what is placed at a real path holds under every written name of it that is not there as a link inside
A=$W/un; mkdir -p "$A" "$L/more/sub"; echo RO > "$L/more/ro"; echo MARK-SEC > "$L/more/sub/sec"; echo MARK-K > "$L/more/sub/k"
ln -sfn "$L/more" "$A/m"; ln -sfn "$R" "$A/up"; ln -sfn / "$A/root"; ln -sfn "$L/more/sub" "$L/more/ln"; ln -sfn "$L/real/dir" "$L/more/sub/ln2"; ln -sfn loopb "$L/loopa"; ln -sfn loopa "$L/loopb"
start nm1 "wr a '$A/m/ro'; wr b '$L/more/ro'; wr c '$A/m/new'; rd s '$A/m/sub/sec'; rd k '$A/m/sub/k'" \
  "{\"fs\":{\"ro\":[$SYS,\"$L/more/ro\",\"$L/more/sub/k\"],\"rw\":[\"@O@\",\"$A/m\"],\"hide\":[\"$L/more/sub\"]}}"
look nm1 names-ro-and-hide-hold-under-an-unseen-link a=no b=no c=ok s=NO k=MARK-K; end nm1
i=0
for how in rw cwd open; do
  i=$((i+1)); n=gd$i; Q=$A/up/kernel/procs/$n; CD=
  case $how in rw) f="\"rw\":[\"@O@\",\"$A/up\"]";; cwd) f="\"rw\":[\"@O@\"]"; CD=$A/up;; open)
    f="\"rest\":\"open\",\"rw\":[\"$A/up\",\"@O@\"],\"hide\":[\"$A\"]";; esac
  CWD=$CD start $n \
    "try p test -d '$Q'; wr l '$Q/ns/list.json'; try m rm -f '$Q/agent/mail/.exec'; try v mv '$Q/ns' '$Q/ns2'; try w mv '$Q' '$Q.2'" \
    "{\"fs\":{\"ro\":[$SYS],$f}}"
  look $n "names-instance-guards-hold-by-another-name-$how" p=ok l=no m=no v=no w=no; end $n
done
refused rt names-unseen-link-to-root-refused 'link to /' "{\"fs\":{\"ro\":[$SYS,\"$A/root\"],\"hide\":[\"$A\"]}}" "{\"fs\":{}}"
start nh "rd a '$A/m/sub/ln2/f'; rd s '$A/m/sub/sec'" "{\"fs\":{\"ro\":[$SYS,\"$A/m\",\"$A/m/sub/ln2\"],\"rw\":[\"@O@\"],\"hide\":[\"$L/more/sub\"]}}"
look nh names-link-in-a-hidden-folder-of-an-unseen-link a=MARK-R s=NO; end nh
# what is always given (the system folders, the source folder) hides under its link names too
start ng "rd a /usr/lib/os-release; rd b /lib/os-release; rd up /etc/hostname" "{\"fs\":{\"rw\":[\"@O@\"],\"hide\":[\"/usr/lib/os-release\"]}}"
look ng names-hide-in-a-system-folder-by-its-link a=NO b=NO "up=$(cat /etc/hostname)"; end ng
mkdir -p "$L/srcreal"; echo MARK-KEY > "$L/srcreal/key"; ln -sfn "$L/srcreal" "$A/src"
i=0
for h in "$L/srcreal/key" "$A/src/key"; do for rest in hidden ro; do
  i=$((i+1)); SRC=$A/src start ns$i "say up yes; rd a '$A/src/key'; rd b '$L/srcreal/key'" "{\"fs\":{\"rest\":\"$rest\",\"rw\":[\"@O@\"],\"hide\":[\"$h\"]}}"
  look ns$i "names-hide-in-a-linked-source-folder-$i-$rest" up=yes a=NO b=NO; end ns$i
done; done
SD=$(mktemp -d /dev/shm/aos-nslist.XXXXXX) && { echo MARK-SHM > "$SD/sec"; echo MARK-OK > "$SD/ok"
CWD=$SD start sh "rd s '$SD/sec'; rd k '$SD/ok'" "{\"fs\":{\"rw\":[\"@O@\"],\"hide\":[\"$SD/sec\"]}}"; look sh hide-below-dev-shm s=NO k=MARK-OK; end sh; rm -rf -- "$SD"; }
start nl "rd a '$A/m/ln/k'; rd b '$L/more/sub/k'" "{\"fs\":{\"ro\":[$SYS,\"$A/m\",\"$A/m/ln\"],\"rw\":[\"@O@\"]}}"
look nl names-link-inside-an-unseen-link a=MARK-K b=MARK-K; end nl
start lo "say up yes" "{\"fs\":{\"ro\":[$SYS,\"$L\"],\"rw\":[\"@O@\"],\"hide\":[\"$L/loopa\"]}}"; look lo names-hidden-link-loop-starts up=yes; end lo
start sy "say up yes; see cg /sys/fs/cgroup" "{\"fs\":{\"ro\":[\"/\"],\"rw\":[\"@O@\"],\"hide\":[\"/sys/fs/cgroup\"]}}"; look sy root-listed-hide-in-sys-starts up=yes cg=no; end sy
start rr "say init \"\$(tr '\\0' ',' < /proc/1/cmdline)\"; wr null /dev/null" "{\"fs\":{\"rest\":\"ro\",\"ro\":[\"/\"],\"rw\":[\"@O@\"]},\"ps\":\"own\"}"
finished rr; R9=$W/o/rr/r
ok root-listed-rest-ro-own-dev-proc "$(yes eval 'grep -qx null=ok "$R9" && grep -q ^init= "$R9" && ! grep -qxF "init=$init1" "$R9"')" "$started $(cat "$R9")"
end rr
