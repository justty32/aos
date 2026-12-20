#!/usr/bin/env bash
# blueprint-link.sh: harness blueprint-link: a blueprint build writes only in its temporary copy, even when the base holds a link to a folder outside it.
# No kernel: python3 runs make() of the repo's tool/blueprint (it is not installed) on a base whose agent/ is a link to an "outside" folder; the outside folder must stay as it was.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init blueprint-link "$1" "$2"
rm -rf "$W"; mkdir -p "$W"; W=$(realpath "$W")
mkdir -p "$W/out/agent/tools" "$W/base" "$W/src"
echo ORIG > "$W/out/agent/system.md"; echo OLD > "$W/out/agent/tools/old"; echo '{"ext":["a"]}' > "$W/out/agent/meta.json"
ln -s "$W/out/agent" "$W/base/agent"
before=$(cd "$W/out" && find . -type f -o -type l | sort | xargs sha256sum)
run() {   # run MODE: MODE=new makes the destination, MODE=again makes it twice (second time it is there and only compared)
  PYTHONPATH="$HERE/../../tool/blueprint" python3 - "$W" "$H" "$1" <<'P'
import os, sys
import aos_blueprint as b, aos_blueprint_src as s
w, h, mode = sys.argv[1:]
sp = b.src('mine', w + '/base', system='NEW\n', tools_rm=['old'], ext_add={'agent': ['zz']})
r = s.make(sp, h, w + '/src')
if mode == 'again':
    r = s.make(sp, h, w + '/src')
print(r[0])
P
}
t made 0 made "" run new
t same 0 same "" run again
after=$(cd "$W/out" && find . -type f -o -type l | sort | xargs sha256sum)
t outside-unchanged 0 yes "" sh -c 'test "$1" = "$2" && echo yes' x "$before" "$after"
t copy-is-real 0 "NEW" "" sh -c "cat '$W/src/mine/agent/system.md' | head -1; test ! -L '$W/src/mine/agent'"
t copy-drops-tool 1 "" "" test -e "$W/src/mine/agent/tools/old"
finish
