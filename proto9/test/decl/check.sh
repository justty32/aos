#!/usr/bin/env bash
# check.sh tests the internal decl checker with fixtures that need no running aos: both ways, the four places, bad files, use, and $ref.
# usage: check.sh <home> <work folder>; the fixtures are built by check-build.sh under <work>/f; time columns are blanked, everything else is compared.
here=$(cd "$(dirname "$0")" && pwd)
. "$here/lib.sh"
init check "$1" "$2"
mkdir -p "$W"; "$here/check-build.sh" "$W"
F=$W/f; X=$F/x
# norm: blank the time column of a require line and the total of the summary; cut the changing text of a JSON or $ref error
norm() {
  awk -F'\t' -v OFS='\t' '($1=="ok"||$1=="fail"||$1=="optional") && $4 ~ /^[0-9]+ms$/ {$4="~"} $1=="summary" {$NF="~"} {print}' |
    sed -E 's/(bad file: not JSON): .*/\1/; s/(bad \$ref): .*/\1/'
}
K() { "$DECL_CHECK" "$@" > "$W/.o" 2> "$W/.e"; local rc=$?; norm < "$W/.o"; cat "$W/.e" >&2; return "$rc"; }
sum() { printf 'summary\t%s\t%s\t%s\t%s\t~' "$1" "$X" "$F/$2" "$3"; }      # sum fits|"does not fit" Y "counts"
ok() { printf 'ok\t%s\texit 0\t~\n' "$1"; }
R() { printf '%s#/requires/%s' "$1" "$2"; }

# shell way
t shell-pass 0 "$(ok decl.json#/requires/0)
$(ok decl.json#/requires/1)
$(ok decl.json#/requires/2)
$(sum fits y-pass '3 passed, 0 failed, 0 optional failed, 1 files, 0 bad')" '' K "$X" --spec "$F/y-pass"
t shell-fail 1 "$(printf 'fail\tdecl.json#/requires/0\texit 3\t~\tbefore')
$(ok decl.json#/requires/1)
$(printf 'fail\tdecl.json#/requires/2\texit 1\t~\treason line')
$(sum 'does not fit' y-fail '1 passed, 2 failed, 0 optional failed, 1 files, 0 bad')" '' K "$X" --spec "$F/y-fail"
t exit-code-only 0 "$(ok decl.json#/requires/0)
$(ok decl.json#/requires/1)
$(sum fits y-exit0 '2 passed, 0 failed, 0 optional failed, 1 files, 0 bad')" '' K "$X" --spec "$F/y-exit0"
t option-order 0 "$(ok decl.json#/requires/0)
$(ok decl.json#/requires/1)
$(ok decl.json#/requires/2)
$(sum fits y-pass '3 passed, 0 failed, 0 optional failed, 1 files, 0 bad')" '' K --spec "$F/y-pass" "$X"
t x-missing 1 "$(printf 'fail\tdecl.json#/requires/0\texit 1\t~\t')
$(ok decl.json#/requires/1)
$(ok decl.json#/requires/2)
summary	does not fit	$F/nonex	$F/y-pass	2 passed, 1 failed, 0 optional failed, 1 files, 0 bad	~" '' K "$F/nonex" --spec "$F/y-pass"
# recursive entries and defaults
t string-entry 0 "$(ok decl.json)
$(sum fits y-string '1 passed, 0 failed, 0 optional failed, 1 files, 0 bad')" '' K "$X" --spec "$F/y-string"
t array-entry 1 "$(ok decl.json#/0)
$(printf 'fail\tdecl.json#/1/0\texit 7\t~\t')
$(ok decl.json#/1/1)
$(ok decl.json#/2/requires/0)
$(sum 'does not fit' y-array '3 passed, 1 failed, 0 optional failed, 1 files, 0 bad')" '' K "$X" --spec "$F/y-array"
t default-bash 0 "$(ok decl.json#/requires/0)
$(sum fits y-default '1 passed, 0 failed, 0 optional failed, 1 files, 0 bad')" '' K "$X" --spec "$F/y-default"
t use-way-stdin 0 "$(ok decl.json#/requires/0)
$(sum fits y-use-way '1 passed, 0 failed, 0 optional failed, 1 files, 0 bad')" '' K "$X" --spec "$F/y-use-way"
t use-way-conflict 1 "fail	decl.json	bad file: use-way and use_way disagree
$(sum 'does not fit' y-conflict '0 passed, 0 failed, 0 optional failed, 1 files, 1 bad')" '' K "$X" --spec "$F/y-conflict"
# inst way: $env, envs of the file under envs of the require, $path
t inst-way 0 "$(ok decl.json#/requires/0)
$(ok decl.json#/requires/1)
$(ok decl.json#/requires/2)
$(ok decl.json#/requires/3)
$(sum fits y-inst '4 passed, 0 failed, 0 optional failed, 1 files, 0 bad')" '' K "$X" --spec "$F/y-inst"
# Optional requires still reach use, including those marked by a resolved $ref; only JSON true is optional.
t optional-only 0 "sent	decl.json#/requires/0	{\"argv\":[\"false\"],\"optional\":true}
$(printf 'optional\tdecl.json#/requires/0\texit 1\t~\t')
sent	decl.json#/requires/1	{\"argv\":[\"true\"],\"optional\":true}
$(ok decl.json#/requires/1)
$(sum fits y-optional '1 passed, 0 failed, 1 optional failed, 1 files, 0 bad')" '' K "$X" --spec "$F/y-optional" -v
t optional-false 1 "$(printf 'fail\tdecl.json#/requires/0\texit 1\t~\t')
$(sum 'does not fit' y-optional-false '0 passed, 1 failed, 0 optional failed, 1 files, 0 bad')" '' K "$X" --spec "$F/y-optional-false"
t optional-mixed 1 "$(printf 'fail\tdecl.json#/requires/0\texit 1\t~\t')
$(printf 'optional\tdecl.json#/requires/1\texit 1\t~\t')
$(sum 'does not fit' y-optional-mixed '0 passed, 1 failed, 1 optional failed, 1 files, 0 bad')" '' K "$X" --spec "$F/y-optional-mixed"
# the four places in order; dot-files and dot-folders, other names skipped; real folders entered
t four-places 0 "$(ok decl/a.json#/requires/0)
$(ok decl/b.json#/requires/0)
$(ok decl/dir.json/in.json#/requires/0)
$(ok decl.json#/requires/0)
$(ok .decl/z.json#/requires/0)
$(ok .decl.json#/requires/0)
$(sum fits y-order '6 passed, 0 failed, 0 optional failed, 6 files, 0 bad')" '' K "$X" --spec "$F/y-order"
# bad files, the others still run; no decl file at all
t bad-files 1 "fail	decl/a-notjson.json	bad file: not JSON
fail	decl/b-bash.json	bad file: use-way must be \"shell\" or \"stdin\"
fail	decl/c-noreq.json	bad file: requires missing or not an array
fail	decl/d-array.json#/0	bad file: not a string, array or object
$(ok decl/e-good.json#/requires/0)
$(sum 'does not fit' y-bad '1 passed, 0 failed, 0 optional failed, 5 files, 4 bad')" '' K "$X" --spec "$F/y-bad"
t no-decl-file 1 "fail	-	bad file: no decl in $F/y-none
$(sum 'does not fit' y-none '0 passed, 0 failed, 0 optional failed, 0 files, 1 bad')" '' K "$X" --spec "$F/y-none"
t spec-missing 1 "fail	-	bad file: no decl in $F/nonexy
$(sum 'does not fit' nonexy '0 passed, 0 failed, 0 optional failed, 0 files, 1 bad')" '' K "$X" --spec "$F/nonexy"
# use: ./relative to the decl file, a bare name in PATH, missing
t use-lookup 1 "$(ok decl/bare.json#/requires/0)
$(ok decl/bare.json#/requires/1)
fail	decl/missing.json#/requires/0	no use: nosuchprog-zz	~
fail	decl/missing.json#/requires/1	no use: nosuchprog-zz	~
$(ok decl/rel.json#/requires/0)
$(sum 'does not fit' y-use '3 passed, 2 failed, 0 optional failed, 3 files, 0 bad')" '' K "$X" --spec "$F/y-use"
# $ref: a relative file; a missing pointer or file is not run
t ref 1 "fail	decl.json	bad file: bad \$ref
$(sum 'does not fit' y-ref '0 passed, 0 failed, 0 optional failed, 1 files, 1 bad')" '' K "$X" --spec "$F/y-ref"
t ref-ok 1 "$(ok decl.json#/requires/0)
$(printf 'fail\tdecl.json#/requires/1\texit 4\t~\t')
$(sum 'does not fit' y-refok '1 passed, 1 failed, 0 optional failed, 1 files, 0 bad')" '' K "$X" --spec "$F/y-refok"
. "$here/check-more.sh"
. "$here/check-exec.sh"
finish
