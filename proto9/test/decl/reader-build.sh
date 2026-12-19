#!/usr/bin/env bash
# reader-build.sh: build the fixture objects and interface files of the reader harnesses under the folder given (wiped first). usage: reader-build.sh <work folder>
set -eu
W=$1
case "$W" in "$HOME/aos/scratch/"*) ;; *) echo "reader-build: $W is not under ~/aos/scratch/" >&2; exit 2;; esac
rm -rf "$W"; mkdir -p "$W"; cd "$W"
mk() { mkdir -p "$(dirname "$1")"; printf '%s\n' "$2" > "$1"; }      # mk <path> <content>
# interfaces under AOS_IFACE_DEFS ($W/spec) and the fake home's iface ($W/home/iface)
mk spec/req/decl.json '{"decl": 1, "calls": {"req help": {"usage": "help [word...]", "help": "spec req"}}}'
mk spec/ext/decl.json '{"decl": 1, "from": "ext", "include": ["aos-spec/req"],
 "calls": {".": {"help": "ext itself"}, "req": {"help": "what this level carries"}, "req ls": {"help": "list"},
 "req add": {"usage": "add <name>"}}}'
mk spec/mark/decl.json '{"decl": 1, "calls": {}}'
mk spec/ops/decl.json '{"decl": 1, "calls": {"read": {"help": "the procs"}, "req x": {"help": "x"}}}'
mk spec/agentif.json '{"decl": 1, "include": [{"path": "aos-spec/ext", "at": "agent"}], "calls": {"req say": {"help": "say"}}}'
mk spec/nodecl/readme.md 'a folder without decl.json'
mk home/iface/req/decl.json '{"decl": 1, "calls": {"req help": {"help": "home req"}}}'
mk home/iface/onlyhome/decl.json '{"decl": 1, "calls": {"req onlyhome": {"help": "only in the home"}}}'
# plain files the objects include
mk lib/common.json '{"a": {"b": {"decl": 1, "calls": {"req ab": {"help": "from a/b"}}}}, "n": 5}'
mk lib/bad.json 'not json {'
mk lib/rel/decl.json '{"decl": 1, "calls": {"req rel": {"help": "relative"}}}'
mk lib/loop1.json '{"decl": 1, "include": ["loop2.json"], "calls": {"req one": {"help": "1"}}}'
mk lib/loop2.json '{"decl": 1, "include": ["loop1.json"], "calls": {"req two": {"help": "2"}}}'
mk lib/b1.json '{"decl": 1, "include": ["aos-spec/req"], "calls": {"req b1": {"help": "b1"}}}'
mk lib/b2.json '{"decl": 1, "include": ["aos-spec/req"], "calls": {"req b2": {"help": "b2"}}}'
mk lib/u1.json '{"decl": 1, "calls": {"req k": {"help": "one"}, "req eq": {"help": "same", "changes": false}}}'
mk lib/u2.json '{"decl": 1, "calls": {"req k": {"help": "two"}, "req eq": {"changes": false, "help": "same"}}}'
mk lib/plain.txt 'a plain file'
# objects: a folder with a .decl (file or folder)
mk o/str/.decl '{"decl": 1, "include": ["aos-spec/req"], "calls": {}}'
mk o/obj/.decl '{"decl": 1, "include": [{"path": "aos-spec/ext", "at": "agent", "other": 1}], "calls": {}}'
mk o/nest/.decl '{"decl": 1, "include": [{"path": "aos-spec/agentif.json", "at": "x"}], "calls": {}}'
mk o/rel/.decl '{"decl": 1, "include": ["../../lib/rel"], "calls": {}}'
mk o/home/.decl '{"decl": 1, "include": ["$AOS_HOME/iface/onlyhome"], "calls": {}}'
mk o/specorder/.decl '{"decl": 1, "include": ["aos-spec/req", "aos-spec/onlyhome"], "calls": {}}'
mk o/abs/.decl "{\"decl\": 1, \"include\": [\"$W/lib/rel\"], \"calls\": {}}"
mk o/keys/.decl '{"decl": 1, "include": ["../../lib/common.json/a/b"], "calls": {}}'
mk o/unres/.decl '{"decl": 1, "include": ["../../lib/none.json", "../../lib/bad.json", "../../lib/common.json/a/zz",
 "../../lib/common.json/n", "aos-spec/nodecl", "$AOS_HOME/iface/onlyhome"], "calls": {"req own": {"help": "own"}}}'
mk o/loop/.decl '{"decl": 1, "include": ["../../lib/loop1.json"], "calls": {}}'
mk o/self/.decl '{"decl": 1, "include": [".decl"], "calls": {"req me": {"help": "me"}}}'
mk o/diamond/.decl '{"decl": 1, "include": ["../../lib/b1.json", "../../lib/b2.json"], "calls": {}}'
mk o/mark/.decl '{"decl": 1, "include": ["aos-spec/mark"], "calls": {}}'
mk o/eqfiles/.decl/a.json '{"decl": 1, "calls": {"req same": {"help": "s", "changes": true}}}'
mk o/eqfiles/.decl/b.json '{"decl": 1, "calls": {"req same": {"changes": true, "help": "s"}}}'
mk o/uneqinc/.decl '{"decl": 1, "include": ["../../lib/u1.json", "../../lib/u2.json"], "calls": {}}'
mk o/uneqown/.decl '{"decl": 1, "include": ["../../lib/u1.json", "../../lib/u2.json"], "calls": {"req k": {"help": "mine"}}}'
mk o/uneqfiles/.decl/a.json '{"decl": 1, "calls": {"req k": {"help": "a"}}}'
mk o/uneqfiles/.decl/b.json '{"decl": 1, "calls": {"req k": {"help": "b"}}}'
mk o/overlay/.decl '{"decl": 1, "include": [{"path": "aos-spec/ext", "at": "agent"}],
 "calls": {"req agent ls": {"usage": "ls [-j]"}, "req agent add": {"help": "own add"},
 "req agent": {"help": "replaced", "changes": false}}}'
mk o/ops/.decl '{"decl": 1, "calls": {"read": {"help": "read me"}, "wstat": {"help": "rename me"}, "stat x": {"help": "stat x"},
 "req read": {"help": "a word read"}, "frob": {"help": "not looked at"}}}'
mk o/opsonly/.decl '{"decl": 1, "calls": {"read": {"help": "r"}, "stat": {"help": "s"}}}'
mk o/opsat/.decl '{"decl": 1, "include": [{"path": "aos-spec/ops", "at": "m"}], "calls": {}}'
mk o/opsnoat/.decl '{"decl": 1, "include": ["aos-spec/ops"], "calls": {}}'
mk o/opsnest/.decl '{"decl": 1, "include": [{"path": "../../lib/opsmid.json", "at": "m"}], "calls": {}}'
mk lib/opsmid.json '{"decl": 1, "include": ["aos-spec/ops"], "calls": {}}'
mk o/wrong1/.decl '{"decl": 1, "include": "aos-spec/req", "calls": {"req own": {"help": "own"}}}'
mk o/wrong2/.decl '{"decl": 1, "include": [5, {"at": "x"}, {"path": "aos-spec/req", "at": " bad"}, "", {"path": "aos-spec/req", "at": ""}, "aos-spec/mark"], "calls": {"req own": {"help": "own"}}}'
mk o/none/.decl '{"decl": 1, "calls": {"req own": {"help": "own"}}}'
mkdir -p o/nodecl
mk o/claims/.decl/a.json '{"decl": 1, "include": ["../../../lib/b1.json", {"path": "aos-spec/ext", "at": "agent"}, "aos-spec/mark"], "calls": {}}'
mk o/claims/.decl/b.json '{"decl": 1, "include": ["aos-spec/mark", "$AOS_HOME/iface/onlyhome", "../../../lib/none.json"], "calls": {}}'
