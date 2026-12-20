#!/usr/bin/env bash
# tree-base.sh: the base fixture builder (line decl-base-1220): home, the installed $AOS_HOME as a path; base, base/req and base/ext reuse the core objects.
obj home "$H"
need home test -x "$H/bin/aos"
need home test -d "$H/iface/base"

# positive controls for the optional items of base/decl and base/ext/decl, on the core objects that carry them
need root sh -c 'aos req "$1" help | grep -q "^status"' x "${OBJ[root]}"
need root test -f "${OBJ[root]}/meta.json"
need root test -S "${OBJ[root]}/.sock"
need agent test -d "${OBJ[agent]}/agent"
need agent sh -c 'aos req "$1" ext ls | grep -qx agent' x "${OBJ[agent]}"
