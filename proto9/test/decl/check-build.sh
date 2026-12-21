#!/usr/bin/env bash
# check-build.sh builds the internal checker's spec and object fixtures under <work>/f (wiped first).
# usage: check-build.sh <work folder>
set -eu
W=$1
case "$W" in "$HOME/aos/scratch/"*) ;; *) echo "check-build: $W is not under ~/aos/scratch/" >&2; exit 2;; esac
F=$W/f; rm -rf "$F"; mkdir -p "$F/x"; cd "$F"
mk() { mkdir -p "$(dirname "$1")"; printf '%s\n' "$2" > "$1"; }      # mk <path> <content>
S='"use_way": "shell"'
mk y-pass/decl.json "{$S, \"requires\": [\"test -d \\\"\$AOS_OBJ\\\"\", [\"echo a;\", \" echo b\"], \"test \\\"\$AOS_SPEC\\\" = $F/y-pass\"]}"
mk y-fail/decl.json "{$S, \"requires\": [\"echo before; exit 3\", \"true\", \"echo reason line >&2; exit 1\"]}"
mk y-exit0/decl.json "{$S, \"requires\": [\"echo oops >&2\", \"echo error; echo FAIL\"]}"
mk y-string/decl.json '"[[ -d \"$AOS_OBJ\" && /dev/stdin -ef /dev/null ]]"'
mk y-array/decl.json '["true", ["exit 7", {"$ref": "#/0"}], {"requires": ["true"]}]'
mk y-default/decl.json '{"requires": ["[[ -d \"$AOS_OBJ\" ]]"]}'
mk y-use-way/decl.json '{"use-way": "stdin", "requires": [["true"]]}'
mk y-conflict/decl.json '{"use-way": "stdin", "use_way": "shell", "requires": ["true"]}'
mk y-inst/decl.json '{"use_way": "stdin", "envs": {"K": "file", "K2": ["a", "b"]}, "requires": [["test", "-d", {"$env": "AOS_OBJ"}],
  {"argv": ["sh", "-c", "test \"$K\" = inst"], "envs": {"K": "inst"}}, ["sh", "-c", "test \"$K\" = file -a \"$K2\" = ab"],
  {"argv": ["sh", "-c", "test \"$P\" = \"$AOS_OBJ/sub/f\""], "envs": {"P": {"$env": "AOS_OBJ", "$path": "sub/f"}}}]}'
mk y-optional/decl.json '{"use_way": "stdin", "example": {"argv": ["false"], "optional": true},
  "requires": [{"$ref": "#/example"}, {"argv": ["true"], "optional": true}]}'
mk y-optional-false/decl.json '{"use_way": "stdin", "requires": [{"argv": ["false"], "optional": false}]}'
mk y-optional-mixed/decl.json '{"use_way": "stdin", "requires": [{"argv": ["false"], "optional": 1}, {"argv": ["false"], "optional": true}]}'
# the four places, in order; dot-files and dot-folders, other names skipped, real folders entered (even one named dir.json)
for p in decl/b.json decl/a.json decl.json .decl/z.json .decl.json; do mk "y-order/$p" "{$S, \"requires\": [\"true\"]}"; done
mk y-order/decl/.hid.json "{$S, \"requires\": [\"false\"]}"; mk y-order/decl/note.txt 'x'; mk y-order/decl/dir.json/in.json "{$S, \"requires\": [\"true\"]}"
mk y-order/decl/.hdir/in.json "{$S, \"requires\": [\"false\"]}"
# a bad file does not stop the others
mk y-bad/decl/a-notjson.json '{nope'
mk y-bad/decl/b-bash.json '{"use_way": "bash", "requires": ["true"]}'
mk y-bad/decl/c-noreq.json '{"use_way": "shell"}'
mk y-bad/decl/d-array.json '[1]'
mk y-bad/decl/e-good.json '{"use_way": "stdin", "requires": [["true"]]}'
mkdir -p y-none
# use: relative to the decl file, a bare name in PATH, missing
mk y-use/decl/rel.json "{$S, \"use\": \"../bin/myuse\", \"requires\": [\"ok1\"]}"
mk y-use/decl/bare.json "{$S, \"use\": \"myuse2\", \"envs\": {\"PATH\": \"$F/y-use/bin:/usr/bin:/bin\"}, \"requires\": [\"ok2\", \"ok2\"]}"
mk y-use/decl/missing.json "{$S, \"use\": \"nosuchprog-zz\", \"requires\": [\"true\", \"true\"]}"
mk y-use/bin/myuse '#!/bin/sh
test "$1 $2" = "-c ok1"'
mk y-use/bin/myuse2 '#!/bin/sh
test "$1 $2" = "-c ok2"'
chmod +x y-use/bin/myuse y-use/bin/myuse2
# $ref: a relative file, a missing pointer
mk y-ref/parts.json '{"cmds": ["test -d \"$AOS_OBJ\"", "exit 4"]}'
mk y-ref/decl.json "{$S, \"requires\": [{\"\$ref\": \"parts.json#/cmds/0\"}, {\"\$ref\": \"parts.json#/cmds/9\"}, {\"\$ref\": \"parts.json#/cmds/1\"}, {\"\$ref\": \"none.json#/a\"}]}"
mk y-refok/parts.json '{"cmds": ["test -d \"$AOS_OBJ\"", "exit 4"]}'
mk y-refok/decl.json "{$S, \"requires\": [{\"\$ref\": \"parts.json#/cmds/0\"}, {\"\$ref\": \"parts.json#/cmds/1\"}]}"
# cycle: a needs b, b needs a (and says it saw the cycle)
mk y-cyc/a/decl.json "{$S, \"requires\": [\"\\\"\$AOS_DECL_CHECKER\\\" \\\"\$AOS_OBJ\\\" --spec \\\"\$AOS_SPEC/../b\\\"\"]}"
mk y-cyc/b/decl.json "{$S, \"requires\": [\"\\\"\$AOS_DECL_CHECKER\\\" \\\"\$AOS_OBJ\\\" --spec \\\"\$AOS_SPEC/../a\\\" | grep -q 'cycle: already'\"]}"
mk y-time/decl.json "{$S, \"requires\": [\"sleep 5\"]}"
mk y-kill/decl.json "{$S, \"requires\": [\"kill -9 \$\$\"]}"
# --test reads only test/
mk y-test/decl.json "{$S, \"requires\": [\"false\"]}"
mk y-test/test/t.json "{$S, \"requires\": [\"true\", \"true\"]}"
mk y-test/test/.hid.json "{$S, \"requires\": [\"false\"]}"
mk y-v/decl.json "{$S, \"requires\": [\"true\", [\"echo \\\"q\\\"\", \";\"]], \"_note\": \"x\"}"
mk y-vinst/decl.json '{"use_way": "stdin", "requires": [["true", {"$env": "AOS_OBJ"}], {"argv": ["true"], "timeout_ms": 10}]}'
# AOS_DECL_CHECKER and AOS_DECL_BUSY are not changed by envs
mk y-res/decl.json "{$S, \"envs\": {\"AOS_DECL_CHECKER\": \"/bad\", \"AOS_DECL_BUSY\": \"junk\"}, \"requires\": [\"test \\\"\$AOS_DECL_CHECKER\\\" != /bad -a -x \\\"\$AOS_DECL_CHECKER\\\"\",
  \"printf '%s' \\\"\$AOS_DECL_BUSY\\\" | grep -q 'junk' && exit 1; printf '%s' \\\"\$AOS_DECL_BUSY\\\" | grep -qF \\\"\$AOS_OBJ\\\"\"]}"
mk y-res/decl/inst.json '{"use_way": "stdin", "envs": {"AOS_DECL_CHECKER": "/bad"}, "requires": [{"argv": ["sh", "-c", "test \"$AOS_DECL_CHECKER\" != /bad -a \"$AOS_DECL_BUSY\" != junk"],
  "envs": {"AOS_DECL_CHECKER": "/bad", "AOS_DECL_BUSY": "junk"}}]}'
# executable checks (check-exec.sh): mx <path> <body> = an executable sh script
mx() { mk "$1" "#!/bin/sh
$2"; chmod +x "$1"; }
mx y-xfile/decl '[ $# -eq 0 ] && [ "$AOS_OBJ" = '"$F/x"' ] && [ "$AOS_SPEC" = '"$F/y-xfile"' ] && [ /dev/stdin -ef /dev/null ] &&
[ -x "$AOS_DECL_CHECKER" ] && printf "%s" "$AOS_DECL_BUSY" | grep -qF "$AOS_OBJ	$AOS_SPEC"'
mx y-xfail/decl 'echo why >&2; exit 5'
mx y-xtime/decl 'sleep 5'
mx y-xstart/decl 'true'; printf '#!/nonexistent-zz/interp\n' > y-xstart/decl
mk y-xnon/decl 'exit 0'     # a regular file that is not executable: ignored
mk y-xdir/decl/a.json "{$S, \"requires\": [\"true\"]}"
mx y-xdir/decl/b 'exit 0'
mx y-xdir/decl/bad 'echo bad >&2; exit 3'
mk y-xdir/decl/c.txt 'exit 1'; chmod -x y-xdir/decl/c.txt
mk y-xdir/decl/d.json '{"requires": ["true"]}'; chmod +x y-xdir/decl/d.json
mk y-xdir/decl/sub/e.json "{$S, \"requires\": [\"true\"]}"
mx y-xdir/decl/sub/f 'exit 0'
mx y-xdir/decl/sub/deeper/g 'exit 0'
mx y-xdir/decl/.hid 'exit 1'
mx y-xdir/decl/.hdir/h 'exit 1'
mk y-xdir/decl.json "{$S, \"requires\": [\"true\"]}"
mx y-xall/decl 'exit 0'
mk y-xall/decl.json "{$S, \"requires\": [\"true\"]}"
mx y-xall/.decl/x 'exit 0'
mk y-xall/.decl/sub/y.json "{$S, \"requires\": [\"true\"]}"
mk y-xall/.decl.json "{$S, \"requires\": [\"true\"]}"
mx y-xhid/.decl 'exit 0'
mx y-xlink/out/run 'exit 0'
mx y-xlink/out2/inner 'exit 1'
mkdir -p y-xlink/decl; ln -s ../out/run y-xlink/decl/lnk; ln -s ../out2 y-xlink/decl/lnkdir; ln -s ../nothing y-xlink/decl/dangling
mx y-xlink2/real/run 'exit 0'
ln -s real y-xlink2/decl
mk y-xtest/test/t.json "{$S, \"requires\": [\"true\"]}"
mx y-xtest/test/run.sh 'exit 1'
mk y-xtest/test/sub/u.json "{$S, \"requires\": [\"false\"]}"
mk y-xtest/decl.json "{$S, \"requires\": [\"true\"]}"
