#!/bin/bash
# tests/static.sh: checks of aos-fits that need no kernel. Builds its objects in a temp dir (removed at exit), then compares exit code and stdout.
for v in $(env | sed -n 's/^\(AOS_[A-Za-z0-9_]*\)=.*/\1/p'); do unset "$v"; done
ME=$(cd "$(dirname "$0")/.." && pwd) || exit 2
W=$(mktemp -d "${TMPDIR:-/tmp}/iface-tree-static-XXXXXX") || exit 2
trap 'chmod -R u+rwX "$W"; rm -rf "$W"' EXIT
cd "$W" || exit 2
# the tests name the interfaces by relative paths (iface/..., iface.json#..., ../../iface/... in links): link them in
ln -s "$ME/iface" iface && ln -s "$ME/iface.json" iface.json && mkdir obj || exit 2
F=$ME/aos-fits; OWN=iface/procs-a01/.aos/.meta/call; pass=0; fail=0

t() {  # t <description> <expected exit> <expected stdout> <command...>
  local d=$1 xe=$2 xo=$3; shift 3
  local out; out=$(timeout 5 "$@" 2>/dev/null); local e=$?
  if [ "$e" = "$xe" ] && [ "$out" = "$xo" ]; then pass=$((pass+1)); echo "ok   $d"
  else fail=$((fail+1)); echo "FAIL $d  (exit $e, wanted $xe; stdout: $(printf %q "$out"), wanted: $(printf %q "$xo"))"; fi
}

echo "== a pure object: members directly on it"
mkdir -p obj/k/procs/p1/.aos obj/empty && : > obj/k/exec && : > obj/k/procs_ctl && ln -s /proc/1 obj/k/procs/p1/.aos/proc
t "pure kernel fits kernel-a01"                 0 "" $F obj/k kernel-a01
t "pure kernel fits kernel-a02"                 0 "" $F obj/k kernel-a02
t "its roster cell fits proc-a01"               0 "" $F obj/k/procs/p1 proc-a01
t "same answer from the JSON interface"         0 "" $F obj/k iface.json#/kernel-a02
t "a kernel is not an agent"                    1 ".aos: missing" $F obj/k agent-a01
mkdir -p obj/only-exec && : > obj/only-exec/exec
t "only exec: fits a01"                         0 "" $F obj/only-exec kernel-a01
t "only exec: not a02, one line per member"     1 $'procs: missing\nprocs_ctl: missing' $F obj/only-exec kernel-a02
mkdir -p obj/noexec/procs && : > obj/noexec/procs_ctl
t "no exec: not a02 (a02 links a01's exec leaf into its own tree)" 1 "exec: missing" $F obj/noexec kernel-a02
mkdir -p obj/a02-text-only/.aos && cp iface/kernel-a02/procs_ctl.aif obj/a02-text-only/ && ln -s ../../iface/procs-a01 obj/a02-text-only/procs
echo "First fit kernel-a01." > obj/a02-text-only/.aos/description
t "... but an a02 that only SAYS 'first fit kernel-a01' in its text does not ask for exec" 0 "" $F obj/noexec obj/a02-text-only
mkdir -p obj/dead/.aos && ln -s /proc/4999999 obj/dead/.aos/proc
t "a broken .aos/proc does not fit proc-a01"    1 ".aos/proc: missing" $F obj/dead proc-a01
mkdir -p obj/agent/.aos/.meta && : > obj/agent/.aos/.meta/call
t "a folder with .aos/.meta/call fits agent-a01" 0 "" $F obj/agent agent-a01

echo "== a plain folder made to be a kernel: the interface names its table (kernel-a01/.aos/table = kernel)"
mkdir -p obj/plain/src obj/plain/.aos/kernel && echo hi > obj/plain/README.md && ln -s ../../../k/exec obj/plain/.aos/kernel/exec
t "plain folder with .aos/kernel/exec fits kernel-a01"         0 "" $F obj/plain kernel-a01
t "... also by address: the table name travels with the tree (folder, JSON file, JSON member)" 0 "" sh -c "$F obj/plain iface/kernel-a01 && $F obj/plain iface/kernel-a01.json && $F obj/plain iface.json#/kernel-a01"
t "... only exec in the table: not kernel-a02 (the same table, two members short)" 1 $'.aos/kernel/procs: missing\n.aos/kernel/procs_ctl: missing' $F obj/plain kernel-a02
t "... same lines from the JSON kernel-a02 (one file, and a member of iface.json)" 0 "" sh -c "test \"\$($F obj/plain iface/kernel-a02.json)\" = \"\$($F obj/plain kernel-a02)\" && test \"\$($F obj/plain iface.json#/kernel-a02)\" = \"\$($F obj/plain kernel-a02)\""
mkdir -p obj/plain2/.aos/kernel/procs && : > obj/plain2/.aos/kernel/exec && : > obj/plain2/.aos/kernel/procs_ctl
t "one table .aos/kernel/ with all three: fits both a01 and a02, nothing placed twice" 0 "" sh -c "$F obj/plain2 kernel-a01 && $F obj/plain2 kernel-a02"
t "... the same through the JSON interfaces"                   0 "" sh -c "$F obj/plain2 iface/kernel-a02.json && $F obj/plain2 iface.json#/kernel-a02 && $F obj/plain2 iface/kernel-a01.json"
mkdir -p obj/full/.aos/kernel-a01 && : > obj/full/.aos/kernel-a01/exec
t "only a full-name folder .aos/kernel-a01/exec: not a table (looked for on the object: exec: missing)" 1 "exec: missing" $F obj/full kernel-a01
mkdir -p obj/halfclaim/.aos/kernel && : > obj/halfclaim/exec
t "placed .aos/kernel but empty: step 1 wins, no fall-through to the object" 1 ".aos/kernel/exec: missing" $F obj/halfclaim kernel-a01
mkdir -p obj/ktab/.aos && ln -s ../../k obj/ktab/.aos/kernel
t ".aos/kernel is a link to a real kernel folder: fits a01 and a02" 0 "" sh -c "$F obj/ktab kernel-a01 && $F obj/ktab kernel-a02"
mkdir -p obj/self/.aos && : > obj/self/exec && ln -s .. obj/self/.aos/kernel
t "a pure object may place a link back to itself (an optional claim)" 0 "" $F obj/self kernel-a01
mkdir -p obj/semi/.aos/kernel obj/semi/procs && : > obj/semi/exec && : > obj/semi/procs_ctl && : > obj/semi/.aos/kernel/exec
t "KNOWN: members on top, .aos/kernel/ holds only exec (like aos-daemon): placed means placed, not a02" 1 $'.aos/kernel/procs: missing\n.aos/kernel/procs_ctl: missing' $F obj/semi kernel-a02
mkdir -p obj/dl/.aos && : > obj/dl/exec && ln -s /nonexistent-$$ obj/dl/.aos/kernel
t "KNOWN: a dangling .aos/kernel counts as not placed (back to the object)" 0 "" $F obj/dl kernel-a01
mkdir -p obj/ws/.aos obj/P/.aos && ln -s /proc/1 obj/P/.aos/proc && ln -s ../../P obj/ws/.aos/proc
t "KNOWN: a workspace whose .aos/proc links to a proc's folder (not /proc/<PID>) fits proc-a01: the literal place exists" 0 "" $F obj/ws proc-a01
mkdir -p obj/ws2/.aos/agent/.aos/.meta && : > obj/ws2/.aos/agent/.aos/.meta/call
t "literal parts never go through a table: .aos/agent/.aos/.meta/call does not make an agent" 1 ".aos/.meta: missing" $F obj/ws2 agent-a01

echo "== no table name, no table"
mkdir -p obj/i-notab obj/ktonly/.aos/kernel && : > obj/i-notab/exec.aif && : > obj/ktonly/.aos/kernel/exec
t "an interface with exec and no table name: .aos/kernel/ is not looked at" 1 "exec: missing" $F obj/ktonly obj/i-notab
t "... the same object fits kernel-a01 (which names its table)" 0 "" $F obj/ktonly kernel-a01
mkdir -p obj/i-proc-a02/.aos/.aos obj/cell/.aos && : > obj/i-proc-a02/.aos/.aos/proc.aif && : > obj/i-proc-a02/ctl.aif && : > obj/i-proc-a02/state.aif
ln -s /proc/1 obj/cell/.aos/proc && : > obj/cell/ctl && : > obj/cell/state
t "a proc (ctl, state, .aos/proc -> /proc/1) fits a proc-kind interface (ctl, state + literal .aos/proc, no table)" 0 "" $F obj/cell obj/i-proc-a02
mkdir -p obj/i-proc-b && : > obj/i-proc-b/ctl.aif && : > obj/i-proc-b/state.aif
t "... and one without the literal .aos/proc: .aos/proc is never a table unless an interface says so" 0 "" $F obj/cell obj/i-proc-b
mkdir -p obj/i-tproc/.aos && cp obj/i-proc-b/*.aif obj/i-tproc/ && echo proc > obj/i-tproc/.aos/table
t "KNOWN: an author who names the table proc gets the proc's .aos/proc (-> /proc/1) as the table" 1 $'.aos/proc/ctl: missing\n.aos/proc/state: missing' $F obj/cell obj/i-tproc
mkdir -p obj/i-tdesc/.aos obj/odesc/.aos && : > obj/i-tdesc/len.aif && echo description > obj/i-tdesc/.aos/table && echo text > obj/odesc/.aos/description && : > obj/odesc/len
t "KNOWN: ... named description: an object's .aos/description (a text file) is taken for the table" 1 ".aos/description/len: missing" $F obj/odesc obj/i-tdesc

echo "== the table name: one plain name; anything else is a broken interface (2)"
tn() {  # tn <dir> <content, printf format>: an interface with exec.aif whose .aos/table holds the content
  mkdir -p "$1/.aos" && : > "$1/exec.aif" && printf "$2" > "$1/.aos/table"
}
tn obj/tn-ws '  kernel \n\n'
t "spaces around it and trailing newlines do not count"        0 "" $F obj/plain obj/tn-ws
tn obj/tn-empty ''; tn obj/tn-blank ' \n'; tn obj/tn-dot '.\n'; tn obj/tn-dotdot '..\n'; tn obj/tn-slash 'a/b\n'; tn obj/tn-two 'kernel\nagent\n'; tn obj/tn-aos '.aos\n'
for b in empty blank dot dotdot slash two aos; do t "a bad table name ($b): 2" 2 "" $F obj/plain obj/tn-$b; done
mkdir -p obj/tn-dir/.aos/table && : > obj/tn-dir/exec.aif
t "a table that is a folder, not text: 2"                      2 "" $F obj/plain obj/tn-dir
mkdir -p obj/tn-aif/.aos && : > obj/tn-aif/exec.aif && echo kernel > obj/tn-aif/.aos/table.aif
t "... .aos/table.aif counts as .aos/table (the .aif rule)"    0 "" $F obj/plain obj/tn-aif
echo '{ "n": { ".aos": { "table": 5 }, "exec": "x" }, "s": { ".aos": { "table": "kernel" }, "exec": "x" } }' > obj/tn.json
t "JSON: a number: 2; a string: used"                          0 "" sh -c "$F obj/plain obj/tn.json#/n; [ \$? = 2 ] && $F obj/plain obj/tn.json#/s"
mkdir -p obj/i-nest/sub/.aos obj/o-nest/sub obj/o-nest2/sub/.aos/kernel && echo kernel > obj/i-nest/sub/.aos/table && : > obj/i-nest/sub/x.aif
: > obj/o-nest/sub/x && : > obj/o-nest2/sub/.aos/kernel/x
t "a nested node's table is not read: sub/x is looked for on sub" 0 "" $F obj/o-nest obj/i-nest
t "... even when sub/.aos/kernel/x is there"                   1 "sub/x: missing" $F obj/o-nest2 obj/i-nest

echo "== interface names"
t "an empty name: 2"                                         2 "" $F obj/k ""
t "'.' as a name: 2"                                          2 "" $F obj/k .
t "'..' as a name: 2"                                         2 "" $F obj/k ..
t "a third argument is a usage error now (the table name travels with the tree): 2" 2 "" $F obj/k iface/kernel-a01 kernel

echo "== what the layout cannot say, and an interface's own check (optional; nothing runs it by itself)"
mkdir -p obj/fake/procs && : > obj/fake/exec && : > obj/fake/procs_ctl && echo "not a proc" > obj/fake/procs/junk
t "a fake roster (procs/junk is a text file) fits kernel-a02 by layout" 0 "" $F obj/fake kernel-a02
mkdir -p obj/procsfile && : > obj/procsfile/exec && : > obj/procsfile/procs_ctl && : > obj/procsfile/procs
t "procs as a plain file fits kernel-a02 by layout (existence only)" 0 "" $F obj/procsfile kernel-a02
t "procs-a01 called with the real roster: 0"                  0 "" $OWN obj/k/procs
t "procs-a01 called with the fake roster: caught"             1 "junk: .aos: missing" $OWN obj/fake/procs
t "procs-a01 called with procs-as-a-file: caught"             1 "not a folder" $OWN obj/procsfile/procs
t "procs-a01 called through kernel-a02/procs (the same tree, linked): caught too" 1 "junk: .aos: missing" iface/kernel-a02/procs/.aos/.meta/call obj/fake/procs
t "procs-a01 called with the roster of a plain folder (.aos/kernel/procs, empty): 0" 0 "" $OWN obj/plain2/.aos/kernel/procs

echo "== .aif"
t "an interface tree written with .aif does not fit itself (a description is not the member)" 1 "exec: missing" $F iface/kernel-a01 kernel-a01
t "... nor does iface/proc-a01/.aos look like a proc any more" 1 ".aos/proc: missing" $F iface/proc-a01/.aos proc-a01
mkdir -p obj/aifobj && : > obj/aifobj/exec.aif
t "object side is not stripped: an object with only exec.aif has no exec" 1 "exec: missing" $F obj/aifobj kernel-a01
mkdir -p obj/i-notes obj/has-notes && : > obj/i-notes/notes.aif.aif && : > obj/has-notes/notes.aif
t "a member really named notes.aif: the interface writes notes.aif.aif" 0 "" $F obj/has-notes obj/i-notes
rm obj/has-notes/notes.aif && : > obj/has-notes/notes
t "... a plain notes does not satisfy it"                    1 "notes.aif: missing" $F obj/has-notes obj/i-notes
mkdir -p obj/i-both/m && : > obj/i-both/m.aif && : > obj/i-both/m/sub.aif && mkdir -p obj/o-both/m && : > obj/o-both/m/sub
t "m.aif next to m/ is one member m (text plus sub-members)" 0 "" $F obj/o-both obj/i-both
rm obj/o-both/m/sub
t "... and the sub-member is still asked for"                1 "m/sub: missing" $F obj/o-both obj/i-both
mkdir -p obj/i-dotfile obj/o-m && echo "this folder's own description, as the file .aos itself" > obj/i-dotfile/.aos && : > obj/i-dotfile/m.aif && : > obj/o-m/m
t "an interface node whose .aos is a plain text file: tolerated, members still asked for" 0 "" $F obj/o-m obj/i-dotfile
t "... (and still missing when the member is not there)"     1 "m: missing" $F obj/empty obj/i-dotfile
mkdir -p obj/i-typo/.aos/.aoss && : > obj/i-typo/.aos/.aoss/proc.aif
t "HOLE: a mistyped literal (.aos/.aoss/proc) asks for nothing; only a note on stderr" 0 "" $F obj/empty obj/i-typo
mkdir -p obj/i-broken obj/o-x && ln -s /nonexistent-$$ obj/i-broken/x.aif && : > obj/o-x/x
t "a dangling link inside an interface tree: exit 2 (a broken interface), not 'does not fit'" 2 "" $F obj/o-x obj/i-broken

echo "== an object's own declaration: .aos/decl written like an interface tree"
mkdir -p obj/d/.aos/decl obj/d/procs && : > obj/d/exec && : > obj/d/procs_ctl
ln -s ../../../../iface/kernel-a01/exec.aif obj/d/.aos/decl/exec.aif
ln -s ../../../../iface/procs-a01 obj/d/.aos/decl/procs
echo "exec it: kill, add as in kernel-a02; plus: K/procs_ctl list." > obj/d/.aos/decl/procs_ctl.aif
echo "read it: free-form notes of this kernel." > obj/d/.aos/decl/notes.aif
t "reality against its own claim: decl says notes, the object has none" 1 "notes: missing" $F obj/d obj/d/.aos/decl
: > obj/d/notes
t "... after adding notes"                                    0 "" $F obj/d obj/d/.aos/decl
t "claim against a standard (-i): the decl tree declares all of kernel-a02" 0 "" $F -i obj/d/.aos/decl kernel-a02
t "claim against a standard: it does not declare .aos/proc"   1 ".aos: missing" $F -i obj/d/.aos/decl proc-a01
mkdir -p obj/d3/.aos && : > obj/d3/exec && ln -s ../../../iface/kernel-a01 obj/d3/.aos/decl
t "the smallest decl: one link to a named tree"               0 "" $F obj/d3 obj/d3/.aos/decl
mkdir -p obj/k2/.aos obj/k2/procs && : > obj/k2/exec && ln -s ../../../iface/kernel-a02 obj/k2/.aos/decl
t "... a link to kernel-a02 on something without procs_ctl: reality does not match the claim" 1 "procs_ctl: missing" $F obj/k2 obj/k2/.aos/decl
mkdir -p obj/pd/.aos/kernel/procs obj/pd/.aos/decl/.aos && : > obj/pd/.aos/kernel/exec && : > obj/pd/.aos/kernel/procs_ctl && : > obj/pd/.aos/kernel/notes
for n in exec procs_ctl notes; do : > obj/pd/.aos/decl/$n.aif; done; mkdir obj/pd/.aos/decl/procs
t "a plain folder's decl without a table name: looked for on the folder itself" 1 $'exec: missing\nnotes: missing\nprocs: missing\nprocs_ctl: missing' $F obj/pd obj/pd/.aos/decl
echo kernel > obj/pd/.aos/decl/.aos/table
t "... with .aos/decl/.aos/table = kernel: checked against .aos/kernel/" 0 "" $F obj/pd obj/pd/.aos/decl
t "-i does not use or compare tables: that decl declares kernel-a02" 0 "" $F -i obj/pd/.aos/decl kernel-a02
echo other > obj/pd/.aos/decl/.aos/table
t "... still with another table name in the decl"             0 "" $F -i obj/pd/.aos/decl kernel-a02
mkdir -p obj/d2/.aos && echo "I fit kernel-a01. Nothing else to say." > obj/d2/.aos/decl
t "a decl that is one text file asks for nothing (exit 0, a note on stderr)" 0 "" $F obj/d2 obj/d2/.aos/decl
mkdir -p obj/dj/.aos obj/dj/procs && : > obj/dj/exec && : > obj/dj/procs_ctl
cat > obj/dj/.aos/decl.json <<'EOF'
{ ".aos": { "description": "a kernel with notes" },
  "exec": "exec it: same as kernel-a01.", "procs": {}, "procs_ctl": "exec it: same as kernel-a02.",
  "notes": "read it: free-form notes of this kernel." }
EOF
t "the same decl as one JSON file: reality against claim"     1 "notes: missing" $F obj/dj obj/dj/.aos/decl.json#
t "... and the JSON claim against the standard"               0 "" $F -i obj/dj/.aos/decl.json# kernel-a02
t "-i, tree against tree: kernel-a02 asks for everything kernel-a01 asks for" 0 "" $F -i iface/kernel-a02 kernel-a01
t "... but not the other way round"                           1 $'procs: missing\nprocs_ctl: missing' $F -i iface/kernel-a01 kernel-a02
t "... literal parts line up: proc-a01 against itself, agent-a01 against proc-a01" 1 ".aos/proc: missing" sh -c "$F -i iface/proc-a01 proc-a01 && $F -i iface/agent-a01 proc-a01"
t "an interface that is a single text file: anything fits, with the note" 0 "" $F obj/k iface/iface/aif-01.aif

echo "== JSON interfaces (objects are only paths)"
echo '{ "k": { "exec": "x", "procs_ctl": "x", "procs": {} } }' > obj/o.json
t "objects are only paths: FILE.json#/k as the object cannot be opened (2)" 2 "" $F obj/o.json#/k kernel-a02
t "... a .json file given as the object is just a file"       1 "exec: missing" $F obj/o.json kernel-a01
for o in k only-exec noexec plain plain2 halfclaim semi self ktab dl empty; do
  t "one interface, two ways: $o gets the same answer from iface/kernel-a0N/ and iface/kernel-a0N.json" 0 "" sh -c \
    "for n in 1 2; do a=\$($F obj/$o iface/kernel-a0\$n; echo \$?); b=\$($F obj/$o iface/kernel-a0\$n.json; echo \$?); [ \"\$a\" = \"\$b\" ] || exit 1; done"
done
t "-i across the two ways: folder a02 and JSON a02 ask for the same, both directions" 0 "" sh -c "$F -i iface/kernel-a02 iface/kernel-a02.json && $F -i iface/kernel-a02.json iface/kernel-a02"
t "-i, JSON against JSON: kernel-a02.json asks for everything kernel-a01.json asks for" 0 "" $F -i iface/kernel-a02.json iface/kernel-a01.json
t "... but not the other way round"                           1 $'procs: missing\nprocs_ctl: missing' $F -i iface/kernel-a01.json iface/kernel-a02.json
mkdir -p obj/prog/iface/x && cp "$ME/aos-fits" "$ME/fits.lua" obj/prog/ && cp iface/kernel-a0[12].json obj/prog/iface/
: > obj/prog/iface/x/a.aif && echo '{ "b": "x" }' > obj/prog/iface/x.json && echo '{ "c": "x" }' > obj/prog/iface/y.json && : > obj/prog/iface/y.aif
t "a bare name finds iface/<name>.json when there is no folder" 0 "" sh -c "obj/prog/aos-fits obj/k kernel-a02 && obj/prog/aos-fits obj/plain kernel-a01"
t "... same lines as the folder kernel-a02 by name"           0 "" sh -c "test \"\$(obj/prog/aos-fits obj/plain kernel-a02)\" = \"\$($F obj/plain kernel-a02)\""
t "a folder and a .json with one name: the folder wins"       1 "a: missing" obj/prog/aos-fits obj/empty x
t "a .json and a .aif with one name: the .json wins"          1 "c: missing" obj/prog/aos-fits obj/empty y
t "a name that is nowhere: 2"                                 2 "" obj/prog/aos-fits obj/k nosuch
mkdir -p obj/dj2/.aos obj/dj2/procs && : > obj/dj2/exec && : > obj/dj2/procs_ctl && cp obj/dj/.aos/decl.json obj/dj2/.aos/decl.json && cp obj/dj/.aos/decl.json obj/dj2/.aos/decl
t "a decl written as one JSON file named decl.json: the whole file, no #" 1 "notes: missing" $F obj/dj2 obj/dj2/.aos/decl.json
t "KNOWN: the same JSON named decl (no .json) is read as a plain file: asks for nothing, 0 with a note" 0 "" $F obj/dj2 obj/dj2/.aos/decl
echo '{ "exec.aif": "x" }' > obj/j-aif.json
t "KNOWN: a JSON key keeps its .aif (exec.aif asks for a member exec.aif)" 1 "exec.aif: missing" $F obj/k obj/j-aif.json
echo '{ "exec": 5, "procs_ctl": true, "procs": [ { "p1": "x" } ], "notes": null, "f": false }' > obj/j-vals.json
t "KNOWN: a number, true, false, an array: the member is asked for, nothing under it; null: not asked" 1 "f: missing" $F obj/k obj/j-vals.json
echo '[ "exec" ]' > obj/j-list.json
t "a JSON array as the whole interface asks for nothing (note on stderr)" 0 "" $F obj/empty obj/j-list.json
echo '{ "": "x", "..": "x", "a/b": "x" }' > obj/j-odd.json
t "odd keys ('', '..', 'a/b') never resolve on a folder: reported missing, no crash" 1 $': missing\n..: missing\na/b: missing' $F obj/empty obj/j-odd.json
B=$(awk 'BEGIN { printf "%c", 92 }')   # one backslash, made at run time: the escapes below must reach the file unread
cat > obj/j-u.json <<EOF
{ "${B}u0065xec": "x", "${B}ud83d${B}ude00": "x" }
EOF
t "\\u escapes are read (\\u0065xec is exec; a surrogate pair is one character)" 1 "😀: missing" sh -c "grep -q u0065xec obj/j-u.json && $F obj/k obj/j-u.json"
echo '{ "exec": "\u12" }' > obj/j-badu.json
t "a broken \\u escape: 2"                                    2 "" $F obj/k obj/j-badu.json
echo '{ ".aos": { ".aos": { "proc": "x" } } }' > obj/j-proc.json
t "the double escape in JSON: .aos inside .aos (same answers as proc-a01)" 0 "" sh -c "$F obj/k/procs/p1 obj/j-proc.json && test \"\$($F obj/dead obj/j-proc.json)\" = '.aos/proc: missing'"
mkdir -p obj/i-linkjson && ln -s ../../iface/kernel-a02.json obj/i-linkjson/procs
t "KNOWN: a folder interface whose member links to a .json file: only the member is asked for, the file is not read" 0 "" $F obj/fake obj/i-linkjson
echo '{ "exec": "x" } and then anything' > obj/j-tail.json
t "KNOWN: text after the first JSON value is not looked at"   0 "" $F obj/k obj/j-tail.json
echo '{ "exec": "x", "exec": { "sub": "x" } }' > obj/j-dup.json
t "KNOWN: a key written twice: the last one counts"           1 "exec/sub: missing" $F obj/k obj/j-dup.json
t "a .json file that is not there: 2"                         2 "" $F obj/k obj/nothing.json
echo '{ "exec": ' > obj/bad.json
t "broken JSON: exit 2"                                       2 "" $F obj/k obj/bad.json#

echo "== holes from the review (D, G)"
mkdir -p obj/pipe && mkfifo obj/pipe/exec
t "exec is a named pipe: exists, nothing blocks"              0 "" $F obj/pipe kernel-a01
mkdir -p obj/noread && : > obj/noread/exec && chmod 000 obj/noread/exec
t "exec with mode 000: exists"                                0 "" $F obj/noread kernel-a01
mkdir -p obj/o-d.json obj/i-d.json/.aos && : > obj/o-d.json/exec && : > obj/i-d.json/exec.aif && echo kernel > obj/i-d.json/.aos/table
t "a folder whose name ends in .json is a folder, as object and as interface" 0 "" sh -c "$F obj/o-d.json kernel-a01 && $F obj/plain obj/i-d.json"
deep=obj/deep-o; ideep=obj/deep-i; for n in $(seq 1 40); do deep=$deep/n; ideep=$ideep/n; done
mkdir -p $deep $ideep && : > $deep/leaf && : > $ideep/leaf.aif
t "a normal tree 40 levels deep fits (no false 'too deep')"   0 "" $F obj/deep-o obj/deep-i
mkdir -p obj/iloop/a && ln -s .. obj/iloop/a/b
t "a link loop inside a folder interface, against a normal object: plain 'missing', no hang" 1 "a: missing" $F obj/empty obj/iloop
t "... against itself: ends by itself where Linux stops following links (40): one 'missing' line" 0 "x" sh -c "$F obj/iloop obj/iloop | sed 's/.*missing$/x/'"
echo text > obj/a-file
t "a single file as the object: exec: missing"                1 "exec: missing" $F obj/a-file kernel-a01
t "usage: 2"                                                  2 "" $F
t "cannot open: 2"                                            2 "" $F obj/nothing kernel-a01

echo; echo "$pass passed, $fail failed"; [ "$fail" = 0 ]
