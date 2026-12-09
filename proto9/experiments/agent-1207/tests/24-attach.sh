# tests/24-attach.sh: run.sh section 24 (12-09, user paragraphs 288-290): "eca open -a" really attaches -- aoscall on a terminal takes -a off, the eca opens (here: finds open) its screen, aoscall puts the terminal on it (tmux -L <name>, nested inside tmux, prefix Ctrl-]); not on a terminal -> 2, nothing opened. The screen is a stand-in tmux session on the screen's own server (the eca's llm is eca-llm claude, no CLI is started). Sourced by run.sh in order (the kernel $K, newagent, run.sh's own TMUX_TMPDIR). Not a script of its own.
echo; echo "# 24. eca open -a attaches (the caller, aoscall on a terminal, does it)"
newagent; X24=$P; waitfor '[ -S "$X24/.sock" ]' 200
"$C" "$X24" agent llm set "$ME/eca-llm" claude --no-a2a > /dev/null
SN24=aos-eca-$(printf '%s' "$X24" | sha1sum | cut -c1-10)
xt "24.1 not on a terminal (stdin a pipe): eca open -a -> 2, one English line with how to attach" E2 'attaches only from a terminal.*nothing opened.*tmux -L '"$SN24"' attach -t '"$SN24" "$C" "$X24" eca open -a
c "24.1 ... nothing opened (no tmux server $SN24)" bash -c '! tmux -L "$0" has-session 2>/dev/null' "$SN24"
OUT=$("$C" "$X24" eca open --attach </dev/null 2>&1); RC=$?; t "24.1 ... --attach with stdin from /dev/null -> 2 too" E2 'attaches only from a terminal'
tmux -L "$SN24" new-session -d -s "$SN24" -x 100 -y 20 sleep 300     # the stand-in screen (as if eca open had made it)

# outside tmux: aoscall X eca open -a in a pty of our own (TMUX unset); wait for its client, check the keys, send Ctrl-] d
cat > "$W/attpty.py" <<'EOF'
# attpty.py: runs argv in a pty (TMUX unset), waits until tmux -L NAME has a client, prints what it saw, sends Ctrl-] d
import os, pty, select, subprocess, sys, time
name, argv = sys.argv[1], sys.argv[2:]
os.environ.pop('TMUX', None)
q = lambda *a: subprocess.run(['tmux', '-L', name] + list(a), capture_output=True, text=True).stdout.strip()
pid, fd = pty.fork()
if pid == 0:
    os.execvp(argv[0], argv)
buf, sent, w, end = b'', False, 0, time.time() + 20
while time.time() < end:
    r, _, _ = select.select([fd], [], [], 0.2)
    if r:
        try:
            d = os.read(fd, 65536)
        except OSError:
            d = b''
        if not d:
            break
        buf += d
    if not sent and q('list-clients'):
        print('client: yes'); print('prefix:', q('show-options', '-gv', 'prefix'))
        time.sleep(0.3); os.write(fd, b'\x1dd'); sent = True
    w, st = os.waitpid(pid, os.WNOHANG)
    if w:
        break
else:
    print('TIMEOUT'); os.kill(pid, 9)
if not w:
    w, st = os.waitpid(pid, 0)
print('exit', os.waitstatus_to_exitcode(st))
text = buf.decode('utf-8', 'replace')
print('hint:', f'attaching to {name}; detach: Ctrl-] d' in text, 'name line:', f'\n{name}' in text.replace('\r', ''))
EOF
OUT=$(env -u TMUX python3 "$W/attpty.py" "$SN24" "$C" "$X24" eca open -a 2>&1)
printf '%s\n' "$OUT" | grep -qx 'client: yes' && ok "24.2 on a terminal, outside tmux: aoscall X eca open -a attaches (a client on tmux -L $SN24)" || no "24.2 outside: attach" "$OUT"
printf '%s\n' "$OUT" | grep -qxF 'prefix: C-]' && printf '%s\n' "$OUT" | grep -q 'hint: True name line: True' \
  && ok "24.3 ... prefix C-]; it printed eca open's lines (the name last) and 'attaching to <name>; detach: Ctrl-] d' first" || no "24.3 prefix and lines" "$OUT"
printf '%s\n' "$OUT" | grep -qx 'exit 0' && tmux -L "$SN24" has-session -t "=$SN24" \
  && ok "24.4 ... Ctrl-] d detaches: exit 0 (tmux attach's), the screen stays (open, not opened again)" || no "24.4 detach" "$OUT"

# inside tmux: a pane of run.sh's own default tmux server runs it ($TMUX set there): nested, no TMUX= by hand
tmux new-session -d -s outer24 -x 120 -y 30 "$C $X24 eca open -a; echo rc=\$? > $W/att24.rc; sleep 60"
waitfor '[ -n "$(tmux -L "$SN24" list-clients 2>/dev/null)" ]' 200 && ok "24.5 inside tmux: eca open -a attaches nested" \
  || no "24.5 inside tmux" "$(tmux capture-pane -p -t =outer24: 2>&1 | grep -v '^$' | tail -3)"
sleep 0.3; tmux send-keys -t =outer24: 'C-]' d
waitfor '[ -s "$W/att24.rc" ]' 200; tmux capture-pane -p -t =outer24: > "$W/att24.txt" 2>&1
[ "$(cat "$W/att24.rc" 2>/dev/null)" = rc=0 ] && grep -qF "attaching to $SN24, nested in your tmux; detach: Ctrl-] d" "$W/att24.txt" \
  && ok "24.6 ... it said nested and how to detach; Ctrl-] d (the outer tmux's own prefix untouched) -> 0" || no "24.6 nested detach" "$(cat "$W/att24.rc" 2>&1) $(grep -v '^$' "$W/att24.txt" | tail -3)"
tmux kill-session -t =outer24 2>/dev/null

# in the aoscall shell (a bare aoscall, its zsh, cwd = X): type "eca open -a", then Ctrl-] d, then look at $?
mkdir -p "$W/sh24/home" "$W/sh24/tmp" "$W/sh24/o"
printf '%s\n' 'T:eca open -a\r' 'T:\x1dd' 'echo $? > $TW/rc' 'exit' > "$W/sh24/steps"
python3 "$ME/tests/shell_pty.py" --proto "$ME" --cwd "$X24" --home "$W/sh24/home" --tmp "$W/sh24/tmp" --out "$W/sh24/screen.txt" \
  --env "TW=$W/sh24/o" --env "TMUX_TMPDIR=$TMUX_TMPDIR" "$W/sh24/steps" > "$W/sh24/exit" 2>&1
[ "$(cat "$W/sh24/o/rc" 2>/dev/null)" = 0 ] && grep -aqF "attaching to $SN24; detach: Ctrl-] d" "$W/sh24/screen.txt" \
  && ok "24.7 in the aoscall shell: typing eca open -a attaches, Ctrl-] d comes back to the shell with \$? = 0" \
  || no "24.7 aoscall shell" "rc=$(cat "$W/sh24/o/rc" 2>&1) exit=$(cat "$W/sh24/exit")"
tmux -L "$SN24" kill-server 2>/dev/null
"$C" "$K" kernel rm --kill "$(basename "$X24")" > /dev/null
