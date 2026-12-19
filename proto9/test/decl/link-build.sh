#!/usr/bin/env bash
# link-build.sh: build the fixture objects and interface files of link-fixtures.sh under the folder given (wiped first). usage: link-build.sh <work folder>
set -eu
W=$1
case "$W" in "$HOME/aos/scratch/"*) ;; *) echo "link-build: $W is not under ~/aos/scratch/" >&2; exit 2;; esac
rm -rf "$W"; mkdir -p "$W"; cd "$W"
mk() { mkdir -p "$(dirname "$1")"; printf '%s\n' "$2" > "$1"; }      # mk <path> <content>
mx() { mk "$1" '#!/bin/sh'; chmod +x "$1"; }                         # mx <path>: an executable that does nothing
# interfaces under AOS_IFACE_DEFS ($W/spec); the fake home is empty
mkdir -p home
mk spec/req/decl.json '{"decl": 1, "calls": {"req help": {"usage": "help [word...]", "help": "the words"}}}'
mk spec/fine/decl.json '{"decl": 1, "include": ["aos-spec/req"], "calls": {"req ls": {"help": "list the things"}}}'
mk spec/unres/decl.json '{"decl": 1, "include": ["aos-spec/req", {"path": "aos-spec/nope", "at": "a b"}], "calls": {"req ls": {"help": "l"}}}'
mk spec/u1/decl.json '{"decl": 1, "calls": {"req k": {"help": "one"}, "stat": {"help": "same"}}}'
mk spec/u2/decl.json '{"decl": 1, "calls": {"req k": {"help": "two"}, "stat": {"help": "same"}}}'
mk spec/clash/decl.json '{"decl": 1, "include": ["aos-spec/u1", "aos-spec/u2"], "calls": {}}'
mk spec/common.json '{"a": {"b": {"decl": 1, "calls": {"req ab": {"help": "from a/b"}}}}}'
mk spec/piece/decl.json '{"decl": 1, "include": ["aos-spec/common.json/a/b", "aos-spec/common.json/a/zz"], "calls": {}}'
mk spec/lvl/decl.json '{"decl": 1, "calls": {"req ls": {"help": "list the things"}, "req stats": {"help": "counts"}}}'
mk spec/opsif/decl.json '{"decl": 1, "calls": {"stat": {"help": "s"}, "req x": {"help": "x"}}}'
# objects
mk o/unres/.decl '{"decl": 1, "include": ["aos-spec/nope", {"path": "../../lib/none.json", "at": "m"}], "calls": {"read": {"help": "r"}}}'
mx o/unres/.ls
mk o/unresonly/.decl '{"decl": 1, "include": ["aos-spec/nope"], "calls": {}}'
mk o/clashinc/.decl '{"decl": 1, "include": ["aos-spec/u1", "aos-spec/u2"], "calls": {"stat": {"help": "s"}}}'
mx o/clashinc/.stat
mk o/clashat/.decl '{"decl": 1, "include": [{"path": "aos-spec/clash", "at": "m"}], "calls": {"stat": {"help": "s"}}}'
mx o/clashat/.stat
mk o/clashown/.decl '{"decl": 1, "include": ["aos-spec/u1", "aos-spec/u2"], "calls": {"req k": {"help": "mine"}, "stat": {}}}'
mx o/clashown/.stat
mk o/clashfiles/.decl/a.json '{"decl": 1, "calls": {"stat": {"help": "a"}, "read": {"help": "r"}}}'
mk o/clashfiles/.decl/b.json '{"decl": 1, "calls": {"stat": {"help": "b"}}}'
mx o/clashfiles/.ls
mk o/opok/.decl '{"decl": 1, "calls": {"stat": {"help": "s"}, "read": {"help": "r"}, "write": {}, "create x": {"help": "c"}, "remove": {}, "wstat": {}}}'
mx o/opok/.stat; mx o/opok/.read; mx o/opok/.write; mx o/opok/.create; mx o/opok/.remove; mx o/opok/.wstat
mk o/opok/.ls 'not executable: .read after it is used'
mk o/opmissing/.decl '{"decl": 1, "calls": {"read": {}, "create x": {"help": "c"}, "remove": {}}}'
mk o/opnoexec/.decl '{"decl": 1, "calls": {"wstat": {"help": "w"}, "read": {}}}'
mk o/opnoexec/.wstat 'not executable'
mk o/opnoexec/.ls 'not executable'
mk o/opinc/.decl '{"decl": 1, "include": ["aos-spec/opsif"], "calls": {}}'
mk o/live/.decl '{"decl": 1, "include": ["aos-spec/lvl", {"path": "aos-spec/lvl", "at": "box"}], "calls": {"req rm": {"usage": "rm <name>", "help": "take one off"}}}'
mk o/nolive/.decl '{"decl": 1, "include": ["aos-spec/lvl"], "calls": {"stat": {}}}'
mk o/execnone/.decl '{"decl": 1, "calls": {"exec": {"help": "run me"}}}'
mk o/execok/.decl '{"decl": 1, "calls": {"exec": {"help": "run me"}}}'
mx o/execok/.exec
mk o/liveok/.decl '{"decl": 1, "calls": {"req ls": {"help": "list the things"}}}'
