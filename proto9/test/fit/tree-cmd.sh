#!/usr/bin/env bash
# tree-cmd.sh: the fixture builder of line decl-cmd: the aos executable and a near-miss one, a sample spec folder, a broken one, and spec/spec itself (paths; sourced by fit and fit-test).
# aos-cmd is the shipped aos executable; inst-cmd is the internal checker's aos-inst, which must fit nothing of base/cmd.
obj aos-cmd "$H/bin/aos"
need aos-cmd "$H/bin/aos" -h
obj inst-cmd "$FITDIR/../decl/checker/aos-inst"
need inst-cmd test -x "$FITDIR/../decl/checker/aos-inst"

# spec-folder: a small spec folder laid out as spec/spec says (its ← line needs a readme.md one level up)
CMD_SP=$W/cmd-specs
mkdir -p "$CMD_SP/sample" "$CMD_SP/broken"
echo 'The folder above the sample spec folders.' > "$CMD_SP/readme.md"
cmd_readme() {   # cmd_readme DIR ROW: the entry of a sample spec folder; ROW is its Contents row for main.md (may be empty)
  printf '%s\n' 'This file is the entry of a small sample spec folder built by the fit fixture.' '' '# sample' '' \
    '← [up](../readme.md)' '' 'A sample.' '' '## Contents' '' '| File | What it is |' '|---|---|' "$2" > "$1/readme.md"
  printf '%s\n' 'This file is the one page of the sample spec folder.' '' '# sample: main' '' \
    '← [sample](readme.md)' '' '## A rule' '' '- X exits 0.' > "$1/main.md"
}
cmd_readme "$CMD_SP/sample" '| [main.md](main.md) | The one page |'
obj spec-folder "$CMD_SP/sample"
need spec-folder "$SPEC/spec/.exec" "$CMD_SP/sample"

# spec-broken: the same folder whose Contents leave main.md out; the checker answers 1
cmd_readme "$CMD_SP/broken" ''
obj spec-broken "$CMD_SP/broken"
need spec-broken sh -c '"$1" "$2" >/dev/null; [ $? -eq 1 ]' x "$SPEC/spec/.exec" "$CMD_SP/broken"

# spec-self: the folder spec/spec of this tree, read only
obj spec-self "$SPEC/spec"
need spec-self "$SPEC/spec/.exec" "$SPEC/spec"
