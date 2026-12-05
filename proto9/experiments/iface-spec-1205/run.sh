#!/bin/bash
# Draft 12-05: check every example interface against meta.schema.json, then try the put-together kernel-a02 / x01 on small object trees.
cd "$(dirname "$0")" || exit 2
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
REPO=$(git rev-parse --show-toplevel 2>/dev/null) && export PATH="$REPO/proto8/bin:$PATH"   # aos-directive
c(){ printf '$ check %s\n' "$1"; python3 -B check.py "$1" < /dev/null 2>&1 | sed "s|$PWD/||; s/^/  /"; echo "  -> ${PIPESTATUS[0]}"; }
for f in ex/iface/*.schema.json ex/bad/*.schema.json; do c "$f"; done

W=$(mktemp -d "${TMPDIR:-/tmp}/iface-spec-XXXXXX") || exit 2
trap 'rm -rf "$W"' EXIT
python3 -B check.py --print ex/iface/kernel-a02.schema.json > "$W/kernel-a02.json"
python3 -B check.py --print ex/iface/kernel-x01.schema.json > "$W/kernel-x01.json"
# object trees: K fits a02; K1 has only exec; Kjunk has a file in procs/; Kfile has procs as a file; Knox has procs_ctl without x
O=$W/obj
k(){ mkdir -p "$O/$1" && : > "$O/$1/exec" && chmod 755 "$O/$1/exec"; }
procs(){ for p in alice bob; do mkdir -p "$O/$1/procs/$p" && : > "$O/$1/procs/$p/ctl" && chmod 600 "$O/$1/procs/$p/ctl" && : > "$O/$1/procs/$p/state"; done; }   # proc-a01: ctl, state (seg. 60)
for o in K Kjunk Knox; do k $o; procs $o; done; k K1; k Kfile
for o in K Kjunk Kfile; do : > "$O/$o/procs_ctl"; chmod 755 "$O/$o/procs_ctl"; done
: > "$O/Knox/procs_ctl"; chmod 644 "$O/Knox/procs_ctl"; : > "$O/Kjunk/procs/junk"; : > "$O/Kfile/procs"
echo; echo '# kernel-a02 and kernel-x01 put together, then checked against object trees (fits.py)'
for o in K K1 Kjunk Kfile Knox; do
  for i in kernel-a02 kernel-x01; do
    printf '$ fits obj/%s %s\n' "$o" "$i"
    python3 -B fits.py "$O/$o" "$W/$i.json" < /dev/null 2>&1 | sed "s|$W/||g; s/^/  /"; echo "  -> ${PIPESTATUS[0]}"
  done
done
