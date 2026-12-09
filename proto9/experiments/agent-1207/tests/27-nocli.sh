# tests/27-nocli.sh: run.sh section 27 (12-09, line p9-kernlib-split-1209): the guard of tests/nocli.sh -- no test reaches a real claude, codex or pi (their folders are dropped from PATH, so a test that forgets its stand-in gets "not on PATH"), and a scratch folder too long for its sockets is refused before anything runs; with stand-in "real" CLIs that only leave a mark when run. Sourced by run.sh in order. Not a script of its own.
echo; echo "# 27. the guard: no real model CLI, a short scratch"

N27=$W/n27; mkdir -p "$N27/cli" "$N27/both"
for x in claude codex pi; do
  printf '#!/bin/sh\necho "$0" >> "%s/called"\necho "a real CLI was run"\n' "$N27" > "$N27/cli/$x"
  chmod +x "$N27/cli/$x"
done
cp -p "$N27/cli/claude" "$N27/both/claude"; ln -s "$(command -v python3)" "$N27/both/python3"
IN27='{"system": "", "history": [], "tools": [], "round": [{"id": "m1", "text": "hi"}]}'

c "27.1 this run's PATH has no claude, codex or pi (nocli_path dropped their folders at the start)" \
  bash -c 'for x in claude codex pi; do type -P "$x" > /dev/null && exit 1; done; exit 0'
c "27.2 a folder with a claude put first on PATH is found without the guard (the stand-in 'real' CLIs work)" \
  bash -c '[ "$(PATH="$1:$PATH" type -P claude)" = "$1/claude" ]' _ "$N27/cli"
IN=$IN27 xt "27.2 ... with the guard: that folder is dropped, eca-llm claude says 'not on PATH' -> 1 (never the real one)" E1 'claude is not on PATH' \
  bash -c '. "$0/tests/nocli.sh"; PATH="$1:$PATH"; nocli_path t27 || exit 9; exec "$0/eca-llm" claude' "$ME" "$N27/cli"
c "27.2 ... none of the stand-in 'real' CLIs was run" [ ! -e "$N27/called" ]
xt "27.3 a needed tool (python3) in the same folder as a claude -> refused, 2 (it cannot be dropped)" 2 'refused: python3 shares a PATH folder' \
  env PATH="$N27/both" /bin/bash -c '. "$0/tests/nocli.sh"; nocli_path t27' "$ME"
xt "27.4 nocli_scratch: a scratch folder of 80 bytes -> refused, 2" 2 'refused: the scratch folder' \
  bash -c '. "$0/tests/nocli.sh"; nocli_scratch t27 "/$(printf "x%.0s" $(seq 79))"' "$ME"
c "27.4 ... this run's scratch folder is short enough" bash -c '. "$0/tests/nocli.sh"; nocli_scratch t27 "$1"' "$ME" "$W"
xt "27.5 run.sh with a long RUN_SH_SCRATCH -> refused, 2, before any item" 2 'run.sh: refused: the scratch folder' \
  env RUN_SH_SCRATCH="$N27/$(printf 'y%.0s' $(seq 40))" "$ME/run.sh"
c "27.5 ... (no item ran)" bash -c '! printf "%s\n" "$0" | grep -q -e "^PASS" -e "^FAIL"' "$OUT"
xt "27.6 run.sh whose PATH has python3 only in a folder with a claude -> refused, 2, before any item" 2 'run.sh: refused: python3 shares a PATH folder' \
  bash -c 'cd "$0" && PATH="$1" exec /bin/bash ./run.sh' "$ME" "$N27/both"
c "27.6 ... the stand-in claude was not run" [ ! -e "$N27/called" ]
