#!/usr/bin/env bash
# p-install-dest.sh checks that install refuses a destination with white space in its path before it makes anything.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init install-dest "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
rm -rf "$W"; mkdir -p "$W/in side"
I=$(realpath "$(dirname "$(realpath "$0")")/../../install/install")
made() { find "$W" ! -name ".err" | sort; }      # .err: t's own
refused() {   # refused NAME DEST SHOWN: exit 2, one line, and $W is as it was
  local before; before=$(made)
  t "$1" 2 "error: install: $3 has white space in it; AOS_HOME cannot (\"AOS_HOME\" in aos-spec/base)" '' timeout 60 "$I" "$2"
  t "$1-makes-nothing" 0 "$before" '' made
}
refused space "$W/a b" "$W/a b"
refused space-above "$W/new dir/deep/home" "$W/new dir/deep/home"
refused tab "$W/a	b" "$W/a	b"
cd "$W/in side" || exit 1
refused relative-in-space home "$W/in side/home"
# a path that only passes by such a name on its way is fine
t dots-out 0 '' '' eval 'timeout 100 "$I" "../in side/../home" >"$W/out" 2>&1; [ $? -le 3 ] && [ -x "$W/home/bin/aos-boot" ]'
cd /; rm -rf "$W/home"
finish
