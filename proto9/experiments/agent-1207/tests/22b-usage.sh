# tests/22b-usage.sh: run.sh section 22b (12-12, user paragraph 431: ./eca-usage reads the account's used quota from /usage in an idle eca screen) -- the pure reading of the panel (ecausage.parse_usage) on sample texts; then a stand-in Claude Code screen (no model: a box with the prompt mark, keys read raw, /usage + Enter shows the panel from ../panel, Escape closes it, anything else entered is logged as "sent") in a kernel K22B of our own: read, refused before typing (no agent, no eca, codex, closed, the agent busy, the screen busy, words in the box, an eca-a2a turn), and typed but nothing read (no panel, a panel without windows). Sourced by run.sh in order (uses $C, $S, $W, $ME); not a script of its own.
echo; echo "# 22b. eca-usage: the used quota from /usage in an idle eca screen (user 12-12 paragraph 431)"

# --- the pure reading (no screen) ---
pu22b() { PYTHONPATH=$ME python3 -B -c 'import json, sys, ecausage as U
got = U.parse_usage(sys.argv[1]); want = json.loads(sys.argv[2])
sys.exit(0 if got == want else print("got", got) or 1)' "$1" "$2"; }
P22B_TWO='  Settings  Status   Config   Usage   Stats

  Current week (all models)
  ████████████████████████████████████████████    ┃  88% used
  Resets Dec 12, 4pm (Asia/Taipei) · day 7 of 7

  Current week (Fable)
  █████████████████████████████████████████▌      ┃  83% used
  Resets Dec 12, 4pm (Asia/Taipei)

  What'"'"'s contributing to your usage?
  Last 24h · shares overlap

  40%  Check which model "general-purpose" subagents use
  Subagents               % of usage
  general-purpose                40%'
c "22b.1 parse_usage: the two windows of the 12-12 sample (title as written, the % as a number, Resets up to \" · \"; the contributions part is no window)" pu22b "$P22B_TWO" '[{"title": "Current week (all models)", "used_pct": 88, "resets": "Dec 12, 4pm (Asia/Taipei)"}, {"title": "Current week (Fable)", "used_pct": 83, "resets": "Dec 12, 4pm (Asia/Taipei)"}]'
P22B_THREE='  Current session
  ███▌                                            ┃  7% used
  Resets 3pm (Asia/Taipei)

  Current week (all models)
  ████████████████████████████████████████████    ┃  88% used
  Resets Dec 12, 4pm (Asia/Taipei) · day 7 of 7
  Current week (Fable)
  █████████████████████████████████████████▌      ┃  83% used
  Resets Dec 12, 4pm (Asia/Taipei)'
c "22b.1 ... three windows with \"Current session\", in screen order (no blank line between two blocks too)" pu22b "$P22B_THREE" '[{"title": "Current session", "used_pct": 7, "resets": "3pm (Asia/Taipei)"}, {"title": "Current week (all models)", "used_pct": 88, "resets": "Dec 12, 4pm (Asia/Taipei)"}, {"title": "Current week (Fable)", "used_pct": 83, "resets": "Dec 12, 4pm (Asia/Taipei)"}]'
c "22b.1 ... 0% and 100%; a window without a Resets line: resets null" pu22b '  Current session
                                                  ┃  0% used

  Current week (all models)
  ████████████████████████████████████████████████┃  100% used
  Resets Dec 19, 4pm (Asia/Taipei)' '[{"title": "Current session", "used_pct": 0, "resets": null}, {"title": "Current week (all models)", "used_pct": 100, "resets": "Dec 19, 4pm (Asia/Taipei)"}]'
none22b() { pu22b "  Settings  Status   Config   Usage   Stats
  Loading usage…" '[]' && pu22b '  40%  Start fresh when you switch tasks' '[]' && pu22b '' '[]'; }
c "22b.1 ... no window at all (a panel still loading, the contributions only, nothing): []" none22b
c "22b.1 ... input_state: empty (the dim placeholder only), typed, unknown (no box)" env PYTHONPATH="$ME" python3 -B -c 'import ecausage as U
r = "─" * 40
e = r + "\n❯ \x1b[2mTry \"x\"\x1b[0m\n" + r + "\n  ? for shortcuts"
t = r + "\n❯ half a line\n" + r
import sys; sys.exit(0 if (U.input_state(e), U.input_state(t), U.input_state("Settings  Usage\n  88% used")) == ("empty", "typed", "unknown") else 1)'

# --- a stand-in Claude Code screen ---
EU=$W/usage22b; mkdir -p "$EU/bin"
cat > "$EU/bin/claude" <<'EOF'
#!/usr/bin/env python3
# claude: a stand-in Claude Code screen for section 22b (no model). -p: answers at once (../slow: after 3 s). Else a screen
# read raw: a box (rules, the prompt mark, a dim placeholder when empty), ../busy shows a spinner line with "esc to
# interrupt", ../inject puts its words in the box, ../race puts an x before the next words typed in an empty box; Enter on "/usage" shows ../panel (../nopanel: nothing), Escape closes
# it; anything else entered is logged "sent <words>" (it would have gone to the model). Every read is logged in ../keys.log.
import json, os, select, sys, time, tty
D = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
def f(n):
    return os.path.join(D, n)
def note(line):
    with open(f('keys.log'), 'a') as fh:
        fh.write(line + '\n')
if '-p' in sys.argv:
    sys.stdin.read()
    if os.path.exists(f('slow')):
        time.sleep(3)
    print(json.dumps({'type': 'result', 'is_error': False, 'result': 'cli -p: ok'}))
    sys.exit(0)
tty.setraw(0)
buf, panel, shown = '', False, None
while True:
    if os.path.exists(f('inject')):
        buf = open(f('inject')).read().strip()
        os.remove(f('inject'))
    rule = '─' * 60
    lines = [' ▝▝   ▝▝   stand-in Claude Code', '']
    if panel:
        lines += ['▔' * 60, '  Settings  Status   Config   Usage   Stats', ''] + open(f('panel')).read().splitlines()
    else:
        if os.path.exists(f('busy')):
            lines.append('✻ Working… (12s · esc to interrupt)')
        lines += [rule, '❯ ' + (buf or '\x1b[2mTry "how does x work?"\x1b[0m'), rule, '  ? for shortcuts']
        if buf.startswith('/'):
            lines.append('  /usage    Show plan usage limits')
    frame = '\x1b[2J\x1b[H' + '\r\n'.join(lines)
    if frame != shown:
        os.write(1, frame.encode())
        shown = frame
    if not select.select([0], [], [], 0.1)[0]:
        continue
    data = os.read(0, 256).decode('utf-8', 'replace')
    note('read ' + json.dumps(data))
    for ch in data:
        if ch == '\r':
            if panel:
                continue
            note('enter ' + buf)
            if buf != '/usage':
                note('sent ' + buf)
            elif not os.path.exists(f('nopanel')):
                panel = True
            buf = ''
        elif ch == '\x1b':
            note('esc')
            panel = False
        elif ch in '\x7f\x08':
            buf = buf[:-1]
        elif ch == '\x03':
            sys.exit(0)
        elif not panel and ch >= ' ':
            if not buf and os.path.exists(f('race')):      # someone typed an x at the same moment
                os.remove(f('race'))
                buf = 'x'
            buf += ch
EOF
chmod +x "$EU/bin/claude"
printf '%s\n' "$P22B_TWO" > "$EU/panel"
K22B=$W/K22B
PATH="$EU/bin:$PATH" "$ME/kernel" "$K22B" > "$W/kernel22b.log" 2>&1 & K22BP=$!; BG+=("$K22BP")
waitfor '[ -S "$K22B/.sock" ]' 200
x "$C" "$K22B" kernel exec "$S"; I22B=$(printf '%s\n' "$OUT" | tail -1); X22B=$K22B/kernel/procs/$I22B
waitfor '[ -S "$X22B/.sock" ]' 200
SN22B=aos-eca-$(printf '%s' "$X22B" | sha1sum | cut -c1-10)
U22B=$ME/eca-usage
keys22b() { [ -s "$EU/keys.log" ] && wc -l < "$EU/keys.log" || echo 0; }
nokeys22b() { [ "$(keys22b)" = "$1" ]; }       # nokeys22b N: still N lines read by the stand-in (nothing typed)
nosent22b() { ! grep -q '^sent' "$EU/keys.log" 2>/dev/null; }
boxback22b() { waitfor 'tmux -L "$SN22B" capture-pane -p -t "=$SN22B:" | grep -q "^❯ Try"' 100; }   # the panel closed, the box empty

xt "22b.2 no agent at X: refused, 1" E1 'no running agent at' "$U22B" "$W/nothing-here"
xt "22b.2 ... an agent that is no eca (its llm is fake-llm): refused, 1" E1 'is no eca' "$U22B" "$X22B"
xt "22b.2 ... a bad -t: 2" 2 'seconds > 0' "$U22B" -t 0 "$X22B"
"$C" "$X22B" agent llm set "$ME/eca-llm" codex > /dev/null
xt "22b.3 an eca on codex: refused, 1 (not Claude Code)" E1 'CLI is codex, not Claude Code.*nothing typed' "$U22B" "$X22B"
"$C" "$X22B" agent llm set "$ME/eca-llm" claude --no-a2a > /dev/null
xt "22b.3 ... claude, the screen closed: refused, 1" E1 'no screen open.*eca open' "$U22B" "$X22B"

: > "$EU/slow"
CAP=1 x "$C" "$X22B" agent say keeps it busy
c "22b.4 (the agent busy: a round on claude -p for 3 s)" waitfor '[ "$(ast "$X22B")" = busy ]' 100
xt "22b.4 the agent busy: refused, 1" E1 'not idle \(agent status: busy\)' "$U22B" "$X22B"
rm -f "$EU/slow"
waitfor '[ "$(ast "$X22B")" = idle ]' 200

xt "22b.5 (eca open, no eca-a2a)" 0 "^$SN22B\$" "$C" "$X22B" eca open
c "22b.5 (the stand-in's box is up)" boxback22b
x "$U22B" "$X22B"; J22B=$OUT
t "22b.5 eca-usage on the idle screen -> 0, one line" 0 '^\{"at": [0-9]+, "windows": \['
c "22b.5 ... the two windows, as the panel says" env PYTHONPATH="$ME" python3 -B -c 'import json, sys, time
d = json.loads(sys.argv[1])
sys.exit(0 if abs(d["at"] - time.time()) < 60 and d["windows"] == [{"title": "Current week (all models)", "used_pct": 88, "resets": "Dec 12, 4pm (Asia/Taipei)"}, {"title": "Current week (Fable)", "used_pct": 83, "resets": "Dec 12, 4pm (Asia/Taipei)"}] else 1)' "$J22B"
c "22b.5 ... it typed /usage, Enter, then Escape (and nothing went to the model)" bash -c 'grep -qx "enter /usage" "$0" && grep -qx esc "$0" && ! grep -q ^sent "$0"' "$EU/keys.log"
c "22b.5 ... the panel is closed, the box empty again" boxback22b

printf '%s\n' "$P22B_THREE" > "$EU/panel"
xt "22b.6 three windows (\"Current session\" first) -> 0" 0 '"windows": \[\{"title": "Current session", "used_pct": 7, "resets": "3pm \(Asia/Taipei\)"\}, \{"title": "Current week \(all models\)".*\{"title": "Current week \(Fable\)", "used_pct": 83' "$U22B" "$X22B"
c "22b.6 ... (the box back)" boxback22b

N22B=$(keys22b)
: > "$EU/busy"; sleep 0.5
xt "22b.7 \"esc to interrupt\" on the screen (a turn typed in it): refused, 1" E1 'in a turn \("esc to interrupt" on the screen\).*nothing typed' "$U22B" "$X22B"
c "22b.7 ... not a key typed" nokeys22b "$N22B"
rm -f "$EU/busy"
printf 'half a line\n' > "$EU/inject"; sleep 0.5
xt "22b.8 words in the input box: refused, 1" E1 'input box has text in it.*nothing typed' "$U22B" "$X22B"
c "22b.8 ... not a key typed" nokeys22b "$N22B"
: > "$EU/inject"; sleep 0.5
: > "$EU/race"; E22B=$(grep -c '^enter' "$EU/keys.log")
xt "22b.8b someone types at the same moment (the box reads x/usage): 1, taken back" E1 'did not show alone in the input box.*6 backspaces, nothing sent' "$U22B" "$X22B"
c "22b.8b ... Enter never pressed, the box back to the x alone" bash -c '[ "$(grep -c "^enter" "$0")" = "$2" ] && tmux -L "$1" capture-pane -p -t "=$1:" | grep -qx "❯ x"' "$EU/keys.log" "$SN22B" "$E22B"
: > "$EU/inject"; sleep 0.5

: > "$EU/nopanel"
xt "22b.9 /usage shows no panel: 4, said so" 4 'did not show within 2 s' "$U22B" -t 2 "$X22B"
c "22b.9 ... Escape sent after it, nothing went to the model" bash -c '[ "$(tail -1 "$0")" = esc ] && ! grep -q ^sent "$0"' "$EU/keys.log"
rm -f "$EU/nopanel"
printf '  Loading usage…\n' > "$EU/panel"
xt "22b.10 a panel without windows: 4, said so" 4 'panel showed but no usage window' "$U22B" -t 2 "$X22B"
c "22b.10 ... closed with Escape" boxback22b
printf '%s\n' "$P22B_TWO" > "$EU/panel"

# an eca-a2a turn: the screen's own receipts say a prompt was taken in and no stop came yet
"$C" "$X22B" eca close > /dev/null
"$C" "$X22B" agent llm set "$ME/eca-llm" claude > /dev/null
xt "22b.11 (eca open with eca-a2a)" 0 "^$SN22B\$" "$C" "$X22B" eca open
boxback22b
printf '{"at": 1, "ev": "prompt", "ack": null}\n' >> "$X22B/eca/a2a/events.jsonl"
N22B=$(keys22b)
xt "22b.11 eca-a2a: a turn in the screen (prompt, no stop): refused, 1" E1 'in a turn \(eca-a2a' "$U22B" "$X22B"
c "22b.11 ... not a key typed" nokeys22b "$N22B"
printf '{"at": 2, "ev": "stop", "text": ""}\n' >> "$X22B/eca/a2a/events.jsonl"
xt "22b.11 ... the stop came: read -> 0" 0 '"used_pct": 88' "$U22B" "$X22B"
c "22b.12 nothing in this section went to the model (no \"sent\" in the stand-in's log)" nosent22b

"$C" "$X22B" eca close > /dev/null
"$C" "$K22B" ctl stop > /dev/null
waitfor '! kill -0 $K22BP 2>/dev/null' 200
