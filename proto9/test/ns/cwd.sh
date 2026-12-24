#!/usr/bin/env bash
# cwd.sh: part of harness ns-updoor, sourced by updoor.sh (not run by itself): a working folder is no way round the list to the kernel that starts the proc;
# "hide" of the very cwd, "hide" of what is not there, and "ipc". Uses updoor.sh's mk, run, look, f, v, gone, X (an agent with kernel), R (a plain kernel above it).

printf mine > "$X/plan.txt"; mkdir -p "$X/notes" "$R/notes"; printf mine > "$X/notes/f"; printf mine > "$R/notes/f"; ln -sfn notes "$X/nl"
echo out > "$X/build.log"; ln -sfn "$X" "$W/lnk/xc"
rm -rf -- "$X/userlists"; echo mine > "$X/CLAUDE.md"; mkdir -p "$X/.claude" "$X/prog" "$X/.aosls"; echo '#!/bin/sh' > "$X/prog/.exec"
XOWN='".sock","kernel/.sock","agent/.sock","ext/.sock","kernel/ns.json","kernel/registry.json","agent/save.json","meta.json","state","log","build.log"'
echo '{}' > "$X/kernel/ns.json"
for s in .sock kernel/.sock agent/.sock ext/.sock kernel/ns.json kernel/registry.json agent/save.json meta.json state log; do
  [ -e "$X/$s" ] || no "cwd-control-$s-is-there" "not in X"; done
xown() {   # xown CASE: nothing that makes X an instance is there
  local s; for s in .sock kernel/.sock agent/.sock ext/.sock kernel/ns.json kernel/registry.json agent/save.json meta.json state log build.log; do f "$1-no-$s" "p:$s" "$NOT"; done; }
RO='^(EROFS|EACCES|EPERM|ENOENT)$'
cwdref() {   # cwdref NAME LIST-NAME CWD WORDS [KERNEL]: not started, WORDS said, no proc left
  run "$1" "$2" "$W/sib" "$3" "$5"
  if [ "$rc" != 0 ] && [[ $out == *"$4"* ]] && ! aos req "${5:-$X}" kernel ls 2>&1 | grep -qw "$1"; then ok "$1-refused"; else no "$1-refused" "rc=$rc $out"; fi
  gone "$1" "$5"
}

# ---- the cwd is X, by its name and by a link: X's own files and folders, not what makes it an instance; nothing new right in X
mk cwdnone hidden
CX='[["ls", ".sock", ["kernel","ls"], ""]]'
if look cwdx cwdnone "{\"paths\": [\"\",$XOWN,\"notes/f\",\"plan.txt\",\"nl/f\"], \"wpaths\": [\"\",\"notes\",\".claude\",\"prog\"], \"calls\": $CX}" "$X"; then
  xown cwdx; f cwdx-cannot-ask c:ls "$NOT"
  f cwdx-listed p: '^dir:.claude,CLAUDE.md,kernel,nl,notes,plan.txt,prog$'
  f cwdx-folder-there p:notes/f '^file:.*mine'; f cwdx-file-there p:plan.txt '^file:.*mine'; f cwdx-link-there p:nl/f '^file:.*mine'
  f cwdx-settings-read-only w:.claude "$RO"; f cwdx-program-read-only w:prog "$RO"
  f cwdx-folder-writable w:notes '^ok$'; f cwdx-top-not-writable w: "$RO"; f cwdx-own-writable own '^ok$'
fi
gone cwdx
if look cwdlk cwdnone "{\"paths\": [$XOWN,\"$W/lnk/xc/.sock\",\"$W/lnk/xc/kernel/.sock\",\"$W/lnk/xc/notes/f\"]}" "$W/lnk/xc"; then
  xown cwdlk; f cwdlk-no-sock-by-link "p:$W/lnk/xc/.sock" "$NOT"; f cwdlk-no-kernel-by-link "p:$W/lnk/xc/kernel/.sock" "$NOT"; f cwdlk-folder-by-link "p:$W/lnk/xc/notes/f" '^file:.*mine'
fi
gone cwdlk

# ---- the cwd holds X: the kernel above X; a plain folder with the whole tree in it (the lists kept outside it: a list file in a writable cwd is refused)
if look cwdr cwdnone "{\"paths\": [$XOWN,\"$R/.sock\",\"$R/kernel/.sock\",\"$R/kernel/registry.json\",\"$R/notes/f\"], \"wpaths\": [\"$R/notes\"]}" "$R"; then
  xown cwdr; for s in .sock kernel/.sock kernel/registry.json; do f "cwdr-no-R/$s" "p:$R/$s" "$NOT"; done
  f cwdr-folder-there "p:$R/notes/f" '^file:.*mine'; f cwdr-folder-writable "w:$R/notes" '^ok$'
fi
gone cwdr
rm -rf -- "$W.cl"; mv "$W/lists" "$W.cl"; ln -s "$W.cl" "$W/lists"; echo mine > "$W/beside"
cwdref cwdlistlink cwdnone "$W" 'is a link under'      # the list file by a link in the cwd: the proc could put its own list there
LISTS=$W.cl
if look cwdw cwdnone "{\"paths\": [$XOWN,\"$R/.sock\",\"$R/kernel/.sock\",\"$W/beside\"], \"wpaths\": [\"$W\"]}" "$W"; then
  xown cwdw; for s in .sock kernel/.sock; do f "cwdw-no-R/$s" "p:$R/$s" "$NOT"; done
  f cwdw-rest-there "p:$W/beside" '^file:.*mine'; f cwdw-rest-writable "w:$W" '^ok$'
fi
gone cwdw; LISTS=
rm -f "$W/lists"; mv "$W.cl" "$W/lists"

# ---- X by another mount of its file system (WSL has one at /mnt/wslg/distro; nothing to check on a machine without one)
alias=$(python3 -I -c 'import sys; sys.path[:0] = sys.argv[2:]; import kernnscwd; print((kernnscwd.other_names(sys.argv[1]) or [""])[0])' "$X" "$H/lib/proc/ns" "$H/lib/base" "$H/lib/proc/kernel" 2>&1)
if [ -z "$alias" ]; then echo "NOTE no second mount of $X here: the checks of a cwd by another mount are skipped"
else
  if look cwdalias cwdnone "{\"paths\": [\"$alias/.sock\",\"$alias/kernel/.sock\",\"$alias/notes/f\"]}" "$alias"; then
    f cwdalias-no-sock "p:$alias/.sock" "$NOT"; f cwdalias-no-kernel "p:$alias/kernel/.sock" "$NOT"; f cwdalias-folder-there "p:$alias/notes/f" '^file:.*mine'; fi
  gone cwdalias
  top=/$(printf '%s' "$alias" | cut -d/ -f2)
  if [[ $W/ = "$top"/* ]]; then echo "NOTE the second mount and the work folder are both in $top: the check of a cwd above it is skipped"
  elif look cwdaliasup cwdnone "{\"paths\": [\"$alias/.sock\",\"$alias/kernel/.sock\"]}" "$top"; then
    f cwdaliasup-no-sock "p:$alias/.sock" "$NOT"; f cwdaliasup-no-kernel "p:$alias/kernel/.sock" "$NOT"; fi
  gone cwdaliasup
fi

# ---- the cwd is in what makes a kernel's folder an instance: it was asked for, so it starts and has that folder; listed "ro", to read only
asked() {   # asked NAME CWD THERE NOT-THERE [KERNEL]: starts without a word more than its id; THERE is given, the cwd is writable, NOT-THERE is not there
  if look "$1" cwdnone "{\"paths\": [\"$3\",\"$4\"], \"wpaths\": [\"$2\"]}" "$2" "$5"; then
    f "$1-given" "p:$3" '^(sock|file:|dir:)'; f "$1-writable" "w:$2" '^ok$'; f "$1-no-more" "p:$4" "$NOT"
    case $out in *"the cwd"*|*[Ww]arn*) no "$1-says-nothing" "$out";; *) ok "$1-says-nothing";; esac
  fi
  gone "$1" "$5"
}
asked cwdagent "$X/agent" "$X/agent/.sock" "$X/.sock"
asked cwdkernel "$X/kernel" "$X/kernel/.sock" "$X/agent/.sock"
asked cwdsib "$X/kernel/procs/sib" "$X/kernel/procs/sib/svc.sock" "$X/.sock"
asked cwdabove "$R/kernel/procs" "$X/notes/f" "$X/.sock"
asked cwdplain "$R/kernel" "$R/kernel/.sock" "$R/.sock" "$R"
mk cwdro hidden "[\"$X/agent\"]"
if look cwdro cwdro '{"paths": ["agent/.sock",".sock"], "wpaths": ["agent"]}' "$X/agent"; then f cwdro-given p:agent/.sock '^sock$'; f cwdro-read-only w:agent "$RO"; f cwdro-no-more p:.sock "$NOT"; fi
gone cwdro
mk cwdup hidden "[\"$R\"]"
if look cwdup cwdup '{"paths": [".sock"], "wpaths": ["","agent","notes"]}' "$X"; then
  f cwdup-listed-above-given p:.sock '^sock$'; f cwdup-listed-above-ro w: "$RO"; f cwdup-agent-ro w:agent "$RO"; f cwdup-folder-writable w:notes '^ok$'; fi
gone cwdup
if look cwdupin cwdup "{\"wpaths\": [\"$R/kernel/procs\"]}" "$R/kernel/procs"; then f cwdupin-listed-above-ro "w:$R/kernel/procs" "$RO"; fi
gone cwdupin
mk cwdrw hidden "" "{\"rw\": [\"$X\"]}"
if look cwdrw cwdrw '{"paths": [".sock"], "wpaths": [""]}' "$X"; then f cwdrw-listed-sock p:.sock '^sock$'; f cwdrw-listed-writable w: '^ok$'; fi
gone cwdrw
mk cwddoor hidden "[\"$D\"]" "{\"hide\": [\"$D/spool\"]}"
if look cwddoor cwddoor '{"paths": ["agent/mail/door/.sock",".sock","agent/.sock","notes/f"]}' "$X"; then
  f cwddoor-door p:agent/mail/door/.sock '^sock$'; f cwddoor-no-sock p:.sock "$NOT"; f cwddoor-no-agent-sock p:agent/.sock "$NOT"; f cwddoor-folder p:notes/f '^file:.*mine'; fi
gone cwddoor
if look cwdset cwdnone '{"paths": [".sock"], "wpaths": [".claude"]}' "$X/.claude"; then f cwdset-writable w:.claude '^ok$'; f cwdset-no-sock p:.sock "$NOT"; fi
gone cwdset
if look cwdnotes cwdnone '{"paths": [".sock","notes/f"], "wpaths": ["notes"]}' "$X/notes"; then
  f cwdnotes-no-sock p:.sock "$NOT"; f cwdnotes-there p:notes/f '^file:.*mine'; f cwdnotes-writable w:notes '^ok$'
fi
gone cwdnotes

# ---- "hide" of the very cwd wins, for every rest: X, and a folder that is no kernel's
mkdir -p "$W/hc"; printf secret > "$W/hc/f"
for t in hidden ro open; do
  mk "hx-$t" $t "" "{\"hide\": [\"$X\"]}"
  if look "hx-$t" "hx-$t" "{\"paths\": [\"\",$XOWN,\"notes/f\"], \"wpaths\": [\"\"]}" "$X"; then
    xown "hx-$t"; f "hx-$t-not-listed" p: "$NOT"; f "hx-$t-no-folder" p:notes/f "$NOT"; f "hx-$t-own-writable" own '^ok$'; f "hx-$t-not-writable" w: "$RO"
  fi
  gone "hx-$t"
  mk "hc-$t" $t "" "{\"hide\": [\"$W/hc\"]}"
  if look "hc-$t" "hc-$t" "{\"paths\": [\"$W/hc/f\"]}" "$W/hc"; then f "hc-$t-hidden" "p:$W/hc/f" "$NOT"; fi
  gone "hc-$t"
done

# ---- "hide" of what is not there: it starts and hides nothing; there at a later start, it is hidden; gone again, it starts
mk miss open "" "{\"hide\": [\"$W/later\"]}"; rm -rf -- "$W/later"
if look hidemissing miss "{\"paths\": [\"$W/cwd\",\"$W/later/f\"]}" "$W/cwd"; then f hidemissing-rest-seen "p:$W/cwd" '^dir:'; fi
case $out in *later*|*[Ww]arn*) no hidemissing-says-nothing "$out";; *) ok hidemissing-says-nothing;; esac
gone hidemissing; mkdir -p "$W/later"; echo secret > "$W/later/f"; P=$X/kernel/procs/hidemissing; rm -f "$P/got.txt"
out=$(aos req "$X" kernel start hidemissing 2>&1); rc=$?
if [ "$rc" = 0 ] && upto 40 test -e "$P/got.txt"; then f hide-made-hidden-at-next-start "p:$W/later/f" "$NOT"; else no hide-made-hidden-at-next-start "rc=$rc $out"; fi
gone hidemissing; rm -rf -- "$W/later" "$P/got.txt"
out=$(aos req "$X" kernel start hidemissing 2>&1); rc=$?
if [ "$rc" = 0 ] && upto 40 test -e "$P/got.txt"; then ok hide-gone-starts; else no hide-gone-starts "rc=$rc $out"; fi
gone hidemissing

# ---- "ipc": a System V shared memory segment made outside: not there with rest hidden or "ipc": "own", there with rest open or "ipc": "shared"
mkdir -p "$W/ipc"
cat > "$W/ipc/.exec" <<'PY'
#!/usr/bin/env python3
import ctypes, os, time
key = int(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'key')).read())
got = ctypes.CDLL(None).shmget(key, 0, 0)
me = os.environ['AOS_PROC_SELF']
with open(me + '/got.tmp', 'w') as f:
    f.write('shm\t' + ('seen' if got >= 0 else 'none') + '\n')
os.rename(me + '/got.tmp', me + '/got.txt')
time.sleep(600)
PY
chmod +x "$W/ipc/.exec"
key=$(python3 -I - <<'PY'
import ctypes, os
c = ctypes.CDLL(None)
for key in range(0x616f0000 + os.getpid() % 60000, 0x616fffff):
    if c.shmget(key, 4096, 0o1000 | 0o2000 | 0o600) >= 0:      # IPC_CREAT | IPC_EXCL
        print(key)
        break
PY
)
if [ -z "$key" ]; then echo "NOTE no System V shared memory here: the \"ipc\" checks are skipped"
else
  echo "$key" > "$W/ipc/key"
  ipc() {   # ipc NAME REST IPC-OR-EMPTY WANT
    mk "$1" "$2"; [ -z "$3" ] || python3 -I -c 'import json,sys; p,v=sys.argv[1:]; d=json.load(open(p)); d["ipc"]=v; json.dump(d,open(p,"w"))' "$W/lists/$1.json" "$3"
    P=$X/kernel/procs/$1; run "$1" "$1" "$W/ipc"
    if [ "$rc" = 0 ] && upto 20 test -e "$P/got.txt"; then f "$1" shm "^$4\$"; else no "$1" "rc=$rc $out $(tail -5 "$P/log" 2>/dev/null)"; fi
    gone "$1"
  }
  ipc ipc-hidden-default hidden "" none
  ipc ipc-hidden-shared hidden shared seen
  ipc ipc-open-default open "" seen
  ipc ipc-open-own open own none
  python3 -I -c 'import ctypes,sys; c=ctypes.CDLL(None); c.shmctl(c.shmget(int(sys.argv[1]),0,0),0,None)' "$key"      # IPC_RMID
fi
mk ipcbad hidden; sed -i 's/^{/{"ipc": "yes", /' "$W/lists/ipcbad.json"; cwdref ipcbad ipcbad "$W/cwd" 'one of "own", "shared"'
rm -rf -- "$X/kernel/ns.json" "$X/plan.txt" "$X/CLAUDE.md" "$X/.claude" "$X/.aosls" "$X/prog" "$X/notes" "$X/nl" "$X/build.log" "$R/notes"
