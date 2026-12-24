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
