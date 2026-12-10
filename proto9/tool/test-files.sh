# test-files.sh: section 4f of test.sh -- the three file tools (read_file, list_dir, write_file): each way of reading, each error, every way out of the cwd that write_file must stop, then through alice, bob and the fake model; sourced by test.sh after section 4 (alice and bob running), uses its helpers and variables.
# Needs from test.sh: W D TP C A B, ok no want r tc. D is alice's cwd; bob was started without --cwd (its cwd is its own folder).

echo; echo "# 4f. the file tools: read_file, list_dir, write_file (test-files.sh)"
O=$W/outside; mkdir -p "$O" "$D/ft/sub/a/b"; echo "outside, keep me" > "$O/keep.txt"
printf 'one\ntwo\nthree\n' > "$D/ft/three.txt"; seq 1 3000 > "$D/ft/big.txt"; : > "$D/ft/empty.txt"
printf 'x\0y\n' > "$D/ft/bin.dat"; printf 'caf\xe9\n' > "$D/ft/latin.txt"; mkfifo "$D/ft/pipe"; echo c > "$D/ft/sub/a/b/c.txt"
python3 -I -c 'import sys; open(sys.argv[1], "w").write("x" * 30000 + "\nnext\n")' "$D/ft/long.txt"
ln -s sub "$D/ft/insl"; ln -s "$O" "$D/ft/outabs"; ln -s ../../outside "$D/ft/outrel"; ln -s "$D/ft/sub" "$D/ft/inabs"
ln -s outrel "$D/ft/chain"; ln -s "$O/none.txt" "$D/ft/dangout"; ln -s "$O/keep.txt" "$D/ft/lastout"; ln -s "$D" "$D/ft/cwdlink"
ln -s loop2 "$D/ft/loop1"; ln -s loop1 "$D/ft/loop2"; ln "$O/keep.txt" "$D/ft/hard.txt"
osnap() { find "$O" -printf '%P %y %s %T@\n' | LC_ALL=C sort; }
OBEFORE=$(osnap)

r read_file '{"path": "ft/three.txt"}'
[ $RC = 0 ] && [ "$OUT" = "$(cat "$D/ft/three.txt")" ] && ok "4f.1 read_file a small file -> exactly its text, nothing added" || no "4f.1 read_file whole" "rc=$RC: $OUT"
r read_file '{"path": "ft/big.txt", "max_bytes": 100}'
want "4f.2 read_file past max_bytes -> whole lines up to it, then [more] with the next start" 0 '^\[more\] lines 1 to 36 shown \(99 of 13893 bytes\); next: "start": 37$'
r read_file '{"path": "ft/big.txt", "start": 30, "lines": 2}'
[ $RC = 0 ] && [ "$(printf '%s\n' "$OUT" | head -2 | tr '\n' ' ')" = "30 31 " ] && printf '%s\n' "$OUT" | grep -q '"start": 32$' \
  && ok "4f.3 read_file start 30, lines 2 -> 30, 31, then [more] start 32" || no "4f.3 start and lines" "rc=$RC: $OUT"
r read_file '{"path": "ft/big.txt", "start": 2999}'; want "4f.4 read_file start near the end -> the last two lines, no [more]" 0 '^3000$'
printf '%s\n' "$OUT" | grep -q more && no "4f.4b no [more] at the end" "$OUT" || ok "4f.4b no [more] at the end"
r read_file '{"path": "ft/big.txt", "start": 3001}'; want "4f.5 read_file start past the end -> StartPastEnd, says how many lines" 1 '^read_file: error: StartPastEnd ft/big.txt has only 3000 lines; give a "start" from 1 to 3000$'
r read_file '{"path": "ft/empty.txt"}'; want "4f.6 read_file an empty file -> [empty]" 0 '^\[empty\] ft/empty.txt has 0 bytes$'
r read_file '{"path": "ft/bin.dat"}'; want "4f.7 read_file a binary file -> NotText" 1 '^read_file: error: NotText ft/bin.dat does not look like text'
r read_file '{"path": "ft/sub"}'; want "4f.8 read_file a folder -> IsFolder, says to use list_dir" 1 '^read_file: error: IsFolder ft/sub is a folder, not a file; list_dir with "path": "ft/sub"'
r read_file '{"path": "ft/nope/x.txt"}'; want "4f.9 read_file a missing file -> FileMissing, names the nearest folder there" 1 '^read_file: error: FileMissing ft/nope/x.txt: no such file or folder; list_dir with "path": "ft" '
r read_file '{"path": "ft/pipe"}'; want "4f.10 read_file a fifo -> NotAFile (never opened, so no hang)" 1 '^read_file: error: NotAFile ft/pipe is a fifo'
r read_file '{"path": "ft/long.txt", "max_bytes": 10}'; want "4f.11 read_file a line longer than max_bytes -> its first part, [more] says how to see more" 0 '^\[more\] line 1 is 30001 bytes long, only its first 10 shown; give a bigger "max_bytes"'
r read_file '{"path": "ft/latin.txt"}'; want "4f.12 read_file bad UTF-8 -> shown with U+FFFD and a [note]" 0 '^\[note\] not valid UTF-8'
r read_file '{"path": "ft/three.txt", "max_bytes": 200001}'; want "4f.13 read_file max_bytes over 200000 -> ArgumentsBad" 1 '^read_file: error: ArgumentsBad max_bytes must be at most 200000$'
r read_file "{\"path\": \"$O/keep.txt\"}"; want "4f.14 read_file outside the cwd (absolute) -> read (reading is not limited)" 0 '^outside, keep me$'
r read_file '{"path": "ft/outrel/keep.txt"}'; want "4f.15 read_file through a link out of the cwd -> read" 0 '^outside, keep me$'

r list_dir '{"path": "ft"}'
want "4f.16 list_dir ft -> [folder] ft (its absolute path), N entries" 0 "^\\[folder\\] ft \\($D/ft\\), [0-9]+ entries$"
printf '%s\n' "$OUT" | grep -q '^three.txt	file	14 bytes$' && printf '%s\n' "$OUT" | grep -q '^sub	folder$' \
  && printf '%s\n' "$OUT" | grep -q '^outrel	link	-> ../../outside (folder)$' && printf '%s\n' "$OUT" | grep -q '^pipe	fifo$' \
  && printf '%s\n' "$OUT" | grep -q "^dangout	link	-> $O/none.txt (missing)$" \
  && ok "4f.17 list_dir: file with size, folder, link with target and kind, fifo, a link to nothing" || no "4f.17 list_dir lines" "$OUT"
r list_dir '{"path": "ft/sub", "depth": 3}'
[ $RC = 0 ] && [ "$(printf '%s\n' "$OUT" | tail -3 | cut -f1 | tr '\n' ' ')" = "a a/b a/b/c.txt " ] && ok "4f.18 list_dir depth 3 -> a, a/b, a/b/c.txt" || no "4f.18 depth" "rc=$RC: $OUT"
r list_dir '{"path": "ft", "limit": 2, "offset": 1}'; want "4f.19 list_dir limit 2 offset 1 -> [more] with the next offset" 0 '^\[more\] 1 to 2 of [0-9]+ shown; next: "offset": 3$'
r list_dir '{"path": "ft", "offset": 999}'; want "4f.20 list_dir offset past the end -> [none]" 0 '^\[none\] "offset" 999 is past the last entry'
r list_dir '{"path": "ft/three.txt"}'; want "4f.21 list_dir a file -> NotAFolder, says to use read_file" 1 '^list_dir: error: NotAFolder ft/three.txt is a file \(14 bytes\), not a folder; read_file with'
r list_dir '{"path": "ft/nope"}'; want "4f.22 list_dir a missing folder -> FileMissing" 1 '^list_dir: error: FileMissing ft/nope: no such file or folder; list_dir with "path": "ft" '
r list_dir '{}'; want "4f.23 list_dir {} -> the cwd" 0 "^\\[folder\\] \\. \\($D\\), "

r write_file '{"path": "ft/new.txt", "content": "hello\nthere\n"}'
want "4f.24 write_file a new file -> wrote" 0 '^wrote ft/new.txt: 12 bytes, a new file$'
[ "$(cat "$D/ft/new.txt")" = "$(printf 'hello\nthere')" ] && ok "4f.25 ... the file holds exactly the content" || no "4f.25 content" "$(cat "$D/ft/new.txt")"
r write_file '{"path": "ft/new.txt", "content": "x"}'; want "4f.26 write_file again (mode new) -> Exists, says replace or append" 1 '^write_file: error: Exists ft/new.txt is already there \(12 bytes\); give "mode": "replace"'
r write_file '{"path": "ft/new.txt", "content": "more\n", "mode": "append"}'; want "4f.27 mode append -> appended, the new size" 0 '^appended 5 bytes to ft/new.txt: now 17 bytes$'
chmod 640 "$D/ft/new.txt"
r write_file '{"path": "ft/new.txt", "content": "fresh\n", "mode": "replace"}'; want "4f.28 mode replace -> wrote in place of the old" 0 '^wrote ft/new.txt: 6 bytes, in place of the old 17 bytes$'
[ "$(cat "$D/ft/new.txt")" = fresh ] && [ "$(stat -c %a "$D/ft/new.txt")" = 640 ] && [ -z "$(find "$D/ft" -name '.*write_file*')" ] \
  && ok "4f.29 ... the new text, the old mode 640 kept, no temp file left" || no "4f.29 replace" "$(ls -la "$D/ft" | head -5)"
r write_file '{"path": "ft/made/deeper/x.txt", "content": "x"}'; want "4f.30 missing folders are made and named" 0 '\(made folder ft/made, ft/made/deeper\)$'
r write_file '{"path": "ft/insl/via-in-link.txt", "content": "x"}'; want "4f.31 through a link that stays inside -> wrote" 0 '^wrote '
r write_file "{\"path\": \"$D/ft/inabs/abs-in.txt\", \"content\": \"x\"}"; want "4f.32 an absolute path under the cwd, through an absolute link inside -> wrote" 0 '^wrote '
r write_file '{"path": "ft/sub", "content": "x"}'; want "4f.33 a folder -> IsFolder" 1 '^write_file: error: IsFolder ft/sub is a folder; give a file path'
r write_file '{"path": "ft/pipe", "content": "x", "mode": "replace"}'; want "4f.34 a fifo -> NotAFile" 1 '^write_file: error: NotAFile ft/pipe is a fifo'
r write_file '{"path": "ft/three.txt/x", "content": "x"}'; want "4f.35 a file on the way -> NotAFolder" 1 '^write_file: error: NotAFolder ft/three.txt/x: ft/three.txt is a file'
# the ways out of the cwd: each one refused, nothing made anywhere
r write_file '{"path": "../outside/x.txt", "content": "x"}'; want "4f.36 ../ -> OutsideCwd" 1 '^write_file: error: OutsideCwd \.\./outside/x\.txt: "\.\." goes above the cwd'
r write_file '{"path": "ft/sub/../../../outside/x.txt", "content": "x"}'; want "4f.37 a/../../.. -> OutsideCwd" 1 '^write_file: error: OutsideCwd '
r write_file '{"path": "ft/notyet/../../../outside/x.txt", "content": "x"}'; want "4f.38 through a folder not there yet -> OutsideCwd" 1 '^write_file: error: OutsideCwd '
[ ! -e "$D/ft/notyet" ] && ok "4f.39 ... and that folder was not made (checked before anything is written)" || no "4f.39 notyet made"
r write_file "{\"path\": \"$O/x.txt\", \"content\": \"x\"}"; want "4f.40 an absolute path outside -> OutsideCwd, names the cwd" 1 "^write_file: error: OutsideCwd $O/x.txt is not under the cwd $D; "
r write_file "{\"path\": \"$D/../outside/x.txt\", \"content\": \"x\"}"; want "4f.41 an absolute path under the cwd by its text, out by .. -> OutsideCwd" 1 '^write_file: error: OutsideCwd '
r write_file '{"path": "ft/outabs/x.txt", "content": "x"}'; want "4f.42 an absolute link out -> LinkOutside, names the link" 1 "^write_file: error: LinkOutside ft/outabs/x.txt: the link ft/outabs points to $O, outside the cwd"
r write_file '{"path": "ft/outrel/x.txt", "content": "x"}'; want "4f.43 a relative link out (../../outside) -> OutsideCwd, names the link" 1 '^write_file: error: OutsideCwd .*\(through the link ft/outrel -> \.\./\.\./outside\)'
r write_file '{"path": "ft/chain/x.txt", "content": "x"}'; want "4f.44 a link to a link that goes out -> refused" 1 '^write_file: error: OutsideCwd '
r write_file '{"path": "ft/dangout", "content": "x"}'; want "4f.45 the file itself a link to a missing file outside -> LinkOutside" 1 '^write_file: error: LinkOutside '
r write_file '{"path": "ft/lastout", "content": "x", "mode": "replace"}'; want "4f.46 the file itself a link to a file outside, mode replace -> LinkOutside" 1 '^write_file: error: LinkOutside '
r write_file '{"path": "ft/cwdlink/../outside/x.txt", "content": "x"}'; want "4f.47 an absolute link to the cwd, then .. -> OutsideCwd" 1 '^write_file: error: OutsideCwd '
r write_file '{"path": "ft/loop1/x.txt", "content": "x"}'; want "4f.48 a link loop -> LinkLoop" 1 '^write_file: error: LinkLoop '
r write_file '{"path": "ft/hard.txt", "content": "x", "mode": "append"}'; want "4f.49 append to a file hard-linked from outside -> HardLinked" 1 '^write_file: error: HardLinked '
[ "$OBEFORE" = "$(osnap)" ] && [ "$(cat "$O/keep.txt")" = "outside, keep me" ] && [ ! -e "$O/none.txt" ] \
  && ok "4f.50 nothing outside the cwd was made or changed by 4f.36-4f.49" || no "4f.50 outside untouched" "$(osnap)"
r write_file '{"path": "ft/hard.txt", "content": "new text\n", "mode": "replace"}'; want "4f.51 replace on that hard-linked file -> wrote (a new file in its place)" 0 '^wrote ft/hard.txt'
[ "$(cat "$O/keep.txt")" = "outside, keep me" ] && ok "4f.52 ... the outside one keeps its text" || no "4f.52 outside kept" "$(cat "$O/keep.txt")"
OUT=$(cd "$D/ft" && printf '{"path": "x.txt", "content": "x"}' | AOS_AGENT_SELF=$D/ft "$TP/base/write_file/.exec" 2>&1); RC=$?
want "4f.53 cwd inside the agent's own folder (AOS_AGENT_SELF) -> OwnBody, says to ask for a work folder" 1 "^write_file: error: OwnBody x.txt is inside this agent's own folder $D/ft, .*Ask for a work folder"
r write_file '{"path": "ft/x.txt"}'; want "4f.54 no content -> ArgumentsBad" 1 '^write_file: error: ArgumentsBad missing content'
r write_file '{"path": "ft/x.txt", "content": "x", "mode": "over"}'; want "4f.55 a mode not in the three -> ArgumentsBad" 1 '^write_file: error: ArgumentsBad mode must be one of new, replace, append$'
# the time guard (fsguard.LIMIT): a work that never ends -> TimedOut, exit 1, at once after the limit
OUT=$(python3 -B -c 'import sys, time; sys.path.insert(0, sys.argv[1]); from aostool import fsguard
fsguard.LIMIT = 1
fsguard.run("read_file", sys.argv[2], lambda a: time.sleep(60))' "$TP/lib" "$TP/base/read_file" <<< '{"path": "slow"}' 2>&1); RC=$?
want "4f.56 a file system that does not answer -> TimedOut after the limit, exit 1" 1 '^read_file: error: TimedOut gave up after 1 s: the file system did not answer for slow'

# through the agents
tc "$A" read_file '{"path": "ft/three.txt"}'; want "4f.57 alice: tools call read_file (relative to its cwd)" 0 '^three$'
tc "$A" write_file '{"path": "ft/by-alice.txt", "content": "from alice\n"}'; want "4f.58 alice: tools call write_file -> under its cwd" 0 '^wrote ft/by-alice.txt'
[ "$(cat "$D/ft/by-alice.txt" 2>/dev/null)" = "from alice" ] && ok "4f.59 ... the file is in alice's cwd" || no "4f.59 by-alice"
tc "$A" write_file '{"path": "../outside/x.txt", "content": "x"}'; want "4f.60 alice: write_file out of the cwd -> 4 (it ran and refused)" 4 'OutsideCwd'
tc "$B" write_file '{"path": "x.txt", "content": "x"}'; want "4f.61 bob (no --cwd: its cwd is its own folder) -> OwnBody" 4 'OwnBody'
[ ! -e "$B/x.txt" ] && ok "4f.62 ... nothing written in bob's folder" || no "4f.62 bob folder"
OUT=$("$C" "$A" agent ask 'use write_file {"path": "ft/model.txt", "content": "by the model"}' 2>&1); RC=$?
want "4f.63 the model calls write_file" 0 'tool results: wrote ft/model.txt'
OUT=$("$C" "$A" agent ask 'use read_file {"path": "ft/model.txt"}' 2>&1); RC=$?
want "4f.64 the model calls read_file on it" 0 'tool results: by the model'
OUT=$("$C" "$A" agent ask 'use list_dir {"path": "ft/sub"}' 2>&1); RC=$?
want "4f.65 the model calls list_dir" 0 'tool results: \[folder\] ft/sub'
OUT=$("$C" "$A" agent ask 'use read_file {"path": "ft/sub"}' 2>&1); RC=$?
want "4f.66 the model calls read_file on a folder -> it sees the error that points to list_dir" 0 'tool results: .*IsFolder.*list_dir'
