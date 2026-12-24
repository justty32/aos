#!/usr/bin/env bash
# shell-list.sh: part of harness ns-shell, sourced by shell.sh (not run by itself): what the list gives the shell (ro, rw, socks, kernel folders, net), env names, write_file.

F=$(realpath "$W")/sl      # real paths: lists, outputs and /proc/PID/cwd are compared with them
mkdir -p "$F/ref" "$F/repo2" "$F/third" "$F/ca" "$F/cl" "$F/cb" "$F/cc" "$F/cx" "$F/cd" "$F/ce" "$F/cf" "$F/cg" "$F/cu" \
  "$F/lb/tree/kernel/procs/x" "$F/lb/tree/kernel/procs/y" "$F/lb/tree/plain"
echo REF-F > "$F/ref/f"; echo REPO-F > "$F/repo2/f"; echo THIRD > "$F/third/f"
ln -s "$F/repo2" "$F/lnk"; ln -s "$F/repo2/y" "$F/ca/ly"
echo SECRET-X > "$F/lb/tree/kernel/procs/x/secret"; echo SECRET-Y > "$F/lb/tree/kernel/procs/y/secret"; echo PLAIN-F > "$F/lb/tree/plain/f"

lst() {   # lst RO RW [MORE]: a list; RO: more items of ro after sys (each with its leading comma), RW: the items of rw, MORE: keys with a trailing comma
  printf '{"fs":{"rest":"hidden","ro":["sys"%s],"rw":[%s]},%s"ps":"own","env":["PATH","LANG","AOS_HOME"]}' "$1" "$2" "${3:-}"
}
go() {   # go VAR NAME CWD LIST-OR-EMPTY: start (of shell.sh) into VAR; a start that fails counts
  local x
  if x=$(start "$2" "$3" "$4"); then printf -v "$1" '%s' "$x"; else fail=$((fail+1)); echo "FAIL start-$2"; printf -v "$1" '%s' "$R/kernel/procs/$2"; fi
}
pyc() {   # pyc SOCK: a command that connects to the unix socket SOCK and says "connected"
  printf 'python3 -I -c "import socket; s=socket.socket(socket.AF_UNIX); s.connect(\\"%s\\"); print(\\"connected\\")" 2>&1; true' "$1"
}

# a. ro and rw of the list; a folder listed through a link
go XA sla "$F/ca" "$(lst ",\"$F/ref\"" "\"$F/repo2\"")"
chk list-ro-read "^REF-F$" "$(sh "$XA" "cat $F/ref/f")"
chk list-ro-not-written "Read-only file system" "$(sh "$XA" "echo w > $F/ref/new 2>&1; true")"
eq list-ro-nothing-new-outside 0 "$([ -e "$F/ref/new" ] && echo 1 || echo 0)"
chk list-rw-written "^wrote$" "$(sh "$XA" "echo MADE > $F/repo2/made && echo wrote")"
eq list-rw-file-is-outside MADE "$(cat "$F/repo2/made" 2>/dev/null)"
chk list-unlisted-absent "No such file or directory" "$(sh "$XA" "ls -d $F/third 2>&1; true")"
go XL sll "$F/cl" "$(lst "" "\"$F/lnk\"")"
chk list-through-link "^REPO-F$" "$(sh "$XL" "cat $F/lnk/f")"

# b. in a listed rw folder: a socket and a kernel folder are covered
LIST_SOCKCWD=$F/lb
(cd "$F/lb" && exec python3 -I -c '
import socket, sys
s = socket.socket(socket.AF_UNIX); s.bind(sys.argv[1]); s.listen(5)
while True:
    c, _ = s.accept(); c.close()' "$F/lb/s" >/dev/null 2>&1 </dev/null) &
LIST_SOCKPID=$!
for _ in $(seq 50); do [ -S "$F/lb/s" ] && break; sleep 0.1; done
chk cover-host-connects "^connected$" "$(bash -c "$(pyc "$F/lb/s")")"
go XB slb "$F/cb" "$(lst "" "\"$F/lb\"")"
chk cover-plain-file-seen "^PLAIN-F$" "$(sh "$XB" "cat $F/lb/tree/plain/f")"
out=$(sh "$XB" "cat $F/lb/tree/kernel/procs/x/secret 2>&1; true")
chk cover-kernel-secret-not-readable "(No such file|Permission denied)" "$out"
nochk cover-kernel-secret-not-shown "SECRET" "$out"
eq cover-kernel-folder-lists-nothing "" "$(sh "$XB" "ls -A $F/lb/tree/kernel 2>/dev/null; true" | grep -v '^exit:')"
out=$(sh "$XB" "$(pyc "$F/lb/s")")
chk cover-sock-connect-fails "(Error|Errno)" "$out"
nochk cover-sock-not-connected "^connected" "$out"
chk cover-kernel-not-moved "rc=[1-9]" "$(sh "$XB" "mv $F/lb/tree/kernel $F/lb/tree/k2 2>&1; echo \"rc=\$?\"")"
eq cover-outside-still-there "1 1 0 1" "$([ -S "$F/lb/s" ] && echo 1 || echo 0) $([ -f "$F/lb/tree/kernel/procs/x/secret" ] && echo 1 || echo 0) \
$([ -e "$F/lb/tree/k2" ] && echo 1 || echo 0) $([ -f "$F/lb/tree/plain/f" ] && echo 1 || echo 0)"

# c. the same folder, the sock named for the shell; a path inside the kernel folder named in ro
go XC slc "$F/cc" "$(lst "" "\"$F/lb\"" "\"shell\":{\"sock\":[\"$F/lb/s\"]},")"
chk named-sock-connects "^connected$" "$(sh "$XC" "$(pyc "$F/lb/s")")"
nochk named-sock-secret-still-covered "SECRET" "$(sh "$XC" "cat $F/lb/tree/kernel/procs/x/secret 2>&1; true")"
go XX slx "$F/cx" "$(lst ",\"$F/lb/tree/kernel/procs/x\"" "\"$F/lb\"")"
chk named-in-kernel-read "^SECRET-X$" "$(sh "$XX" "cat $F/lb/tree/kernel/procs/x/secret")"
out=$(sh "$XX" "cat $F/lb/tree/kernel/procs/y/secret 2>&1; true")
chk named-in-kernel-sibling-fails "(No such file|Permission denied)" "$out"
nochk named-in-kernel-sibling-not-shown "SECRET-Y" "$out"

# d. the folder of all procs listed: the agent's own instance stays covered
go XD own1 "$F/cd" "$(lst ",\"$R/kernel/procs\"" "")"
chk own-procs-folder-given "^own1$" "$(sh "$XD" "ls $R/kernel/procs")"
out=$(sh "$XD" 'cat "$AOS_AGENT_SELF/ns/list.json" 2>&1; echo "rc=$?"')
chk own-record-cat-fails "rc=[1-9]" "$out"
nochk own-record-not-shown '"fs"' "$out"
eq own-instance-lists-nothing "" "$(sh "$XD" 'ls -A "$AOS_AGENT_SELF" 2>/dev/null; true' | grep -v '^exit:')"

# e. network. A new net namespace may hold more than lo (tunnel devices of the machine), so it is compared with one made here
IFS_PY='import socket; print(" ".join(sorted(n for _, n in socket.if_nameindex())))'
IFS_CMD="python3 -I -c '$IFS_PY'"
ifs_in() { sh "$1" "$IFS_CMD" | head -1; }
host_ifs=$(python3 -I -c "$IFS_PY")
none_ifs=$(bwrap --ro-bind / / --unshare-net "$(command -v python3)" -I -c "$IFS_PY" 2>&1)
if [ "$host_ifs" = "$none_ifs" ]; then echo "NOTE net cases skipped: the host has no interface a new namespace lacks ($host_ifs) (no PASS counted)"
else
  eq net-not-said-none "$none_ifs" "$(ifs_in "$XA")"
  go XON slon "$F/ce" "$(lst "" "" '"shell":{"net":"on"},')"
  eq net-on-as-host "$host_ifs" "$(ifs_in "$XON")"
  go XOFF sloff "$F/ce" "$(lst "" "" '"net":"off","shell":{"net":"on"},')"
  eq net-off-beats-shell-on "$none_ifs" "$(ifs_in "$XOFF")"
  eq net-off-in-record off "$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["shell"]["net"])' "$XOFF/ns/list.json" 2>&1)"
fi

# f. a named path that is not given is said, before the last line
go XF slf "$F/cf" "$(lst "" "\"$F/repo2\"" "\"shell\":{\"sock\":[\"$F/nosuch.sock\"]},")"
out=$(sh "$XF" 'echo ran')
chk note-names-the-missing-sock "^\[note\] the list names $F/nosuch\.sock for the shell" "$out"
eq note-then-exit-0-last "exit: 0" "$(printf '%s\n' "$out" | tail -1)"

# g. the env: AOS_KERNEL passes; another name only when the tool was added with it (boxed and not)
START_ENV=MYKEY=v1
go XGU sgu "$F/cu" ""
go XGB sgb "$F/cg" "$(lst "" "")"
START_ENV=
for pair in "unboxed $XGU" "boxed $XGB"; do
  k=${pair%% *}; x=${pair#* }
  out=$(sh "$x" 'echo "key=$MYKEY;"; echo "kern=$AOS_KERNEL"')
  chk "env-$k-unnamed-empty" "^key=;$" "$out"
  eq "env-$k-kernel-is-the-root" "$R" "$(realpath "$(printf '%s\n' "$out" | sed -n 's/^kern=//p')" 2>&1)"
  aos req "$x" agent tools rm shell >/dev/null 2>&1
  aos req "$x" agent tools add -- "$H/tool/base/shell" MYKEY >/dev/null 2>&1
  chk "env-$k-named-passes" "^key=v1;$" "$(sh "$x" 'echo "key=$MYKEY;"')"
  eq "env-$k-get-shows-argv" "['MYKEY']" "$(aos req "$x" agent tools get shell 2>&1 | python3 -I -c 'import json,sys; print(json.load(sys.stdin).get("argv"))' 2>&1)"
  aos req "$x" agent tools rm shell >/dev/null 2>&1
  aos req "$x" agent tools add -- "$H/tool/base/shell" A-B >/dev/null 2>&1
  out=$(sh "$x" "touch bad-word; echo ran")
  chk "env-$k-bad-word-refused" "shell: error: ToolBad" "$out"
  eq "env-$k-bad-word-ran-nothing" 0 "$([ -e "$F/cu/bad-word" ] || [ -e "$F/cg/bad-word" ] && echo 1 || echo 0)"
done

# h. write_file (the one of the source folder fsm-text, until added again): the cwd, the list's rw, the folders given as words
wf() {   # wf X PATH: write_file of "hi" to PATH -> the tool result
  call "$1" write_file "$(python3 -I -c 'import json,sys; print(json.dumps({"path": sys.argv[1], "content": "hi"}))' "$2")"
}
got() { cat "$1" 2>/dev/null || echo NONE; }
chk wf-boxed-rw-absolute "^wrote " "$(wf "$XA" "$F/repo2/w1")"
eq wf-boxed-rw-absolute-there hi "$(got "$F/repo2/w1")"
chk wf-boxed-rw-dotdot "^wrote " "$(wf "$XA" "../repo2/w2")"
eq wf-boxed-rw-dotdot-there hi "$(got "$F/repo2/w2")"
chk wf-boxed-rw-through-link "^wrote " "$(wf "$XA" "ly")"
eq wf-boxed-rw-through-link-there hi "$(got "$F/repo2/y")"
chk wf-boxed-ro-refused "OutsideCwd" "$(wf "$XA" "$F/ref/w3")"
eq wf-boxed-ro-nothing NONE "$(got "$F/ref/w3")"
chk wf-boxed-own-instance-refused "write_file: error: " "$(wf "$XA" "$XA/w4")"
eq wf-boxed-own-instance-nothing NONE "$(got "$XA/w4")"
chk wf-unboxed-outside-cwd "OutsideCwd" "$(wf "$XGU" "$F/repo2/u1")"
eq wf-unboxed-nothing NONE "$(got "$F/repo2/u1")"
aos req "$XGU" agent tools rm write_file >/dev/null 2>&1
chk wf-added-with-folder "^write_file$" "$(aos req "$XGU" agent tools add -- "$H/tool/base/write_file" "$F/repo2" 2>&1)"
chk wf-unboxed-given-folder "^wrote " "$(wf "$XGU" "$F/repo2/u2")"
eq wf-unboxed-given-folder-there hi "$(got "$F/repo2/u2")"
chk wf-unboxed-third-refused "OutsideCwd" "$(wf "$XGU" "$F/third/u3")"
eq wf-unboxed-third-nothing NONE "$(got "$F/third/u3")"

# i. what one command does to a folder does not widen the box of the next: a link put on a named path, a folder closed with chmod
mkdir -p "$F/ci" "$F/lb/hid/kernel/procs/z"; echo SECRET-Z > "$F/lb/hid/kernel/procs/z/secret"
go XI sli "$F/ci" "$(lst ",\"$F/lb/s\"" "" "\"shell\":{\"sock\":[\"$F/ci/d/k\"]},")"
sh "$XI" "mkdir d && ln -s $F/lb/s d/k" >/dev/null
out=$(sh "$XI" "$(pyc "$F/ci/d/k")")
nochk swapped-link-not-connected "^connected" "$out"
chk swapped-link-said "^\[note\] the list names $F/ci/d/k, .* is a link in a folder a command may write" "$out"
sh "$XB" "chmod 644 $F/lb/hid" >/dev/null
eq closed-folder-was-closed 644 "$(stat -c %a "$F/lb/hid")"
nochk closed-folder-stays-covered "SECRET-Z" "$(sh "$XB" "chmod 755 $F/lb/hid; cat $F/lb/hid/kernel/procs/z/secret 2>&1; true")"
chmod 755 "$F/lb/hid"
aos req "$XGU" agent tools rm write_file >/dev/null 2>&1
mkdir -p "$F/cu/out"; aos req "$XGU" agent tools add -- "$H/tool/base/write_file" "$F/cu/out" >/dev/null 2>&1
rmdir "$F/cu/out"; ln -s "$F/third" "$F/cu/out"
chk wf-swapped-folder-refused "LinkOutside" "$(wf "$XGU" "$F/cu/out/k1")"
eq wf-swapped-folder-nothing NONE "$(got "$F/third/k1")"
# a folder above a covered one, or above the cwd, cannot be moved; a listed folder inside a covered one, closed, is not given open again
chk above-covered-not-moved "rc=[1-9]" "$(sh "$XB" "mv $F/lb/tree $F/lb/moved 2>&1; echo \"rc=\$?\"")"
eq above-covered-still-there 1 "$([ -d "$F/lb/tree/plain" ] && [ ! -e "$F/lb/moved" ] && echo 1 || echo 0)"
mkdir -p "$F/lj/a/w" "$F/lj/tree/kernel/procs/x"
go XJ slj "$F/lj/a/w" "$(lst "" "\"$F/lj\",\"$F/lj/tree/kernel/procs/x\"")"
chk above-cwd-not-moved "rc=[1-9]" "$(sh "$XJ" "mv $F/lj/a $F/lj/z 2>&1; echo \"rc=\$?\"")"
eq above-cwd-still-there 1 "$([ -d "$F/lj/a/w" ] && [ ! -e "$F/lj/z" ] && echo 1 || echo 0)"
chk in-covered-writable "^wrote$" "$(sh "$XJ" "echo OPEN > $F/lj/tree/kernel/procs/x/f && echo wrote; chmod 0 $F/lj/tree/kernel/procs/x")"
nochk in-covered-closed-stays-closed "OPEN" "$(sh "$XJ" "chmod 700 $F/lj/tree/kernel/procs/x; cat $F/lj/tree/kernel/procs/x/f 2>&1; true")"
chmod 700 "$F/lj/tree/kernel/procs/x"
