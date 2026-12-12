# tests/22b-usage.sh: run.sh section 22b (12-12, user paragraph 431: ./eca-usage reads the account's used quota from /usage in an idle eca screen) -- the pure reading of the panel (ecausage.parse_usage) on sample texts; then a stand-in Claude Code screen (no model: a box with the prompt mark, keys read raw, /usage + Enter shows the panel from ../panel, Escape closes it, anything else entered is logged as "sent") in a kernel K22B of our own: read, refused before typing (no agent, no eca, codex, closed, the agent busy, the screen busy, words in the box, an eca-a2a turn), and typed but nothing read (no panel, a panel without windows). Also (22b.F) eca-llm --fresh: a new conversation each round without a screen. Also (22b.U, eca rule 13, user 12-12 paragraphs 464, 465): eca-llm keeping every JSON of claude -p with a usage in X/eca/usage.jsonl (round, compact, none without usage, the 1 MiB turn-over, a write that fails), and the reply's usage with cache_read, cache_write, fresh, turns (num_turns; the CLI's iterations hold the last round trip only), ctx as agent tokens shows it (a "calls" from before not shown); with --fresh no compact (agent compact says so, compact_auto leaves it alone); eca close takes away the socket file tmux leaves. Sourced by run.sh in order (uses $C, $S, $W, $ME); not a script of its own.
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
# claude: a stand-in Claude Code screen for section 22b (no model). -p: answers at once (../slow: after 3 s; ../usagejson: its keys added to the JSON). Else a screen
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
    with open(f('pargv.log'), 'a') as fh:       # section 22b.F reads the conversation flags of each -p turn
        fh.write(json.dumps(sys.argv[1:]) + '\n')
    if os.path.exists(f('slow')):
        time.sleep(3)
    out = {'type': 'result', 'is_error': False, 'result': 'cli -p: ok'}
    if os.path.exists(f('usagejson')):      # the rest of what Claude Code gives back (usage, cost ...): section 22b.U
        out.update(json.load(open(f('usagejson'))))
    print(json.dumps(out))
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

# --- eca rule 13 (eca 0.19.0, user 12-12 paragraphs 464, 465): every JSON of the CLI with a usage kept in X/eca/usage.jsonl; the reply's usage with the cache numbers ---
python3 -c 'import json, sys
it = [{"input_tokens": 2, "output_tokens": 437, "cache_read_input_tokens": 47326, "cache_creation_input_tokens": 672, "type": "message"}]   # the real CLI: the last round trip only
u = {"input_tokens": 10, "cache_read_input_tokens": 240326, "cache_creation_input_tokens": 2541, "output_tokens": 1237,
     "cache_creation": {"ephemeral_1h_input_tokens": 2541, "ephemeral_5m_input_tokens": 0}, "iterations": it}
json.dump({"usage": u, "modelUsage": {"claude-haiku-5-5": {"inputTokens": 10}}, "total_cost_usd": 0.0123, "num_turns": 5,
           "duration_ms": 900, "session_id": "s-22b"}, open(sys.argv[1], "w"))' "$EU/usagejson"
UJ22B=$X22B/eca/usage.jsonl
ul22b() { [ -f "$UJ22B" ] && wc -l < "$UJ22B" || echo 0; }
lastu22b() { python3 -c 'import json, re, sys
d = json.loads(open(sys.argv[1]).read().splitlines()[-1])
sys.exit(0 if eval(sys.argv[2]) else print("got", d) or 1)' "$UJ22B" "$1"; }
xt "22b.U1 a round through claude -p (usage with cache_creation, iterations, total_cost_usd) -> answered" 0 '^cli -p: ok$' "$C" "$X22B" agent ask 'hello usage'
c "22b.U1 eca rule 13: one line in X/eca/usage.jsonl: at (UTC), sec, kind round, cli = the CLI's JSON without result" lastu22b 'list(d) == ["at", "sec", "kind", "cli"] and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", d["at"]) and isinstance(d["sec"], (int, float)) and d["kind"] == "round" and "result" not in d["cli"] and d["cli"]["total_cost_usd"] == 0.0123 and d["cli"]["usage"]["cache_creation"]["ephemeral_1h_input_tokens"] == 2541 and len(d["cli"]["usage"]["iterations"]) == 1 and d["cli"]["num_turns"] == 5 and d["cli"]["session_id"] == "s-22b" and d["cli"]["type"] == "result"'
c "22b.U1 ... the answer itself is not in the file" bash -c '! grep -q "cli -p: ok" "$0"' "$UJ22B"
xt "22b.U2 agent rule 40: tokens: in (input + cache read + cache write) and out, then cache read/write, fresh, turns (num_turns), ctx (the last iteration's prefix)" 0 '' "$C" "$X22B" agent tokens
c "22b.U2 ... (the last line exactly)" [ "$(printf '%s\n' "$OUT" | sed -n 1p)" = "$(printf 'last\t242877\t1237\tcache read 240326 write 2541\tfresh 10\tturns 5\tctx 48000')" ]
xt "22b.U2 ... -j: last carries them as eca-llm gave them (no calls: the iterations are the last round trip only)" 0 '"last": \{"in": 242877, "out": 1237, "cache_read": 240326, "cache_write": 2541, "fresh": 10, "turns": 5, "ctx": 48000\}' "$C" "$X22B" agent tokens -j
xt "22b.U3 compact's call for the summary goes through eca-llm too" 0 '^compacted ' "$C" "$X22B" agent compact -k 0
c "22b.U3 ... and is kept as one line kind compact" lastu22b 'd["kind"] == "compact" and "result" not in d["cli"]'
N22BU=$(ul22b)
python3 -c 'import json, sys
p = json.load(open(sys.argv[1])); p.pop("usage"); json.dump(p, open(sys.argv[1], "w"))' "$EU/usagejson"
xt "22b.U4 a JSON without usage -> answered" 0 '^cli -p: ok$' "$C" "$X22B" agent ask 'no usage now'
c "22b.U4 ... and no line written" [ "$(ul22b)" = "$N22BU" ]
"$C" "$X22B" agent tokens > /dev/null
rm -f "$EU/usagejson"
python3 -c 'import sys
with open(sys.argv[1], "a") as fh:
    fh.write(("{\"pad\": \"" + "x" * 1000 + "\"}\n") * 1100)' "$UJ22B"
S22BU=$(wc -c < "$UJ22B")
printf '{"usage": {"input_tokens": 1, "output_tokens": 1}}' > "$EU/usagejson"
xt "22b.U5 usage.jsonl over 1 MiB ($S22BU bytes) -> the round answered" 0 '^cli -p: ok$' "$C" "$X22B" agent ask 'rotate it'
c "22b.U5 ... the old file moved to usage.jsonl.1, a new usage.jsonl with this one line" bash -c '[ "$(wc -c < "$0.1")" = "$1" ] && [ "$(wc -l < "$0")" = 1 ]' "$UJ22B" "$S22BU"
xt "22b.U5 ... (no turns, no ctx when the CLI gives no num_turns and no iterations)" 0 "^last${TAB}1${TAB}1${TAB}cache read 0 write 0${TAB}fresh 1\$" "$C" "$X22B" agent tokens
rm -f "$UJ22B" "$UJ22B.1"; mkdir "$UJ22B"
xt "22b.U6 usage.jsonl cannot be written (it is a folder) -> the round answered all the same" 0 '^cli -p: ok$' "$C" "$X22B" agent ask 'cannot keep it'
c "22b.U6 ... one warning line in X/log" grep -qE "^$TS eca-llm: warning: the usage of this call was not kept in $UJ22B " "$X22B/log"
rmdir "$UJ22B"; rm -f "$EU/usagejson"
printf '{"usage": {"input_tokens": 1, "output_tokens": 1}, "num_turns": -1}' > "$EU/usagejson"
"$C" "$X22B" agent ask 'bad turns' > /dev/null
xt "22b.U7 num_turns that is no whole number 0 or more (-1): no turns" 0 "^last${TAB}1${TAB}1${TAB}cache read 0 write 0${TAB}fresh 1\$" "$C" "$X22B" agent tokens
rm -f "$EU/usagejson" "$UJ22B"
"$C" "$X22B" agent llm set "$ME/fake-llm" > /dev/null
"$C" "$X22B" agent ask 'usage 3 4 calls=5 ctx=7' > /dev/null
xt "22b.U8 a last with \"calls\" (as eca-llm gave before, or a save.json from before): read, not printed by tokens" 0 "^last${TAB}3${TAB}4${TAB}ctx 7\$" "$C" "$X22B" agent tokens
"$C" "$X22B" agent llm set "$ME/eca-llm" claude --no-a2a > /dev/null

# --- eca-llm's own --fresh (for aos9-hire --fresh-each): with no screen every round on a new conversation ---
sess22b() { python3 -c 'import json, sys; a = json.loads(open(sys.argv[1]).read().splitlines()[int(sys.argv[2])]); print(" ".join(a[i] + " " + a[i + 1] for i, w in enumerate(a[:-1]) if w in ("--resume", "--session-id")))' "$EU/pargv.log" "$1"; }
sid22b() { python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["session"])' "$X22B/eca/session.json"; }
"$C" "$X22B" agent ask 'one more on the same conversation' > /dev/null
c "22b.F (without --fresh: the round goes on with --resume <the id in session.json>)" bash -c '[ "$0" = "--resume $1" ]' "$(sess22b -1)" "$(sid22b)"
"$C" "$X22B" agent llm set "$ME/eca-llm" claude --fresh --no-a2a > /dev/null
: > "$EU/pargv.log"
xt "22b.F eca-llm claude --fresh: a round -> answered" 0 '^cli -p: ok$' "$C" "$X22B" agent ask 'fresh one'
xt "22b.F ... another round -> answered" 0 '^cli -p: ok$' "$C" "$X22B" agent ask 'fresh two'
c "22b.F ... each round a new conversation: --session-id, never --resume, two different ids; --fresh not handed to claude" bash -c 'a=$(sed -n 1p "$0"); b=$(sed -n 2p "$0"); case "$a$b" in *--resume*|*--fresh*) exit 1;; esac; [ "$1" != "$2" ] && [ "${1%% *}" = --session-id ] && [ "${2%% *}" = --session-id ]' "$EU/pargv.log" "$(sess22b 0)" "$(sess22b 1)"
c "22b.F ... session.json keeps the newest id (a screen opened later goes on with the last round)" bash -c '[ "$0" = "--session-id $1" ]' "$(sess22b 1)" "$(sid22b)"
xt "22b.F ... eca peek status: the CLI's flags without eca-llm's own --fresh" 0 "^cli: claude\$" "$C" "$X22B" eca peek status
N22BF=$(wc -l < "$EU/pargv.log")
xt "22b.F2 agent compact with eca-llm --fresh -> 0: nothing to compact (a new conversation every round), the history kept" 0 '^nothing to compact: its llm is eca-llm --fresh ' "$C" "$X22B" agent compact -k 0
c "22b.F2 ... no claude -p started for a summary" [ "$(wc -l < "$EU/pargv.log")" = "$N22BF" ]
x bash -c 'printf "{\"agent\": \"%s\", \"usage\": {\"in\": 9, \"out\": 1, \"ctx\": 900000}}" "$1" | "$0"' "$ME/builtin/compact_auto" "$X22B"
t "22b.F2 ... builtin/compact_auto over its line (ctx 900000) leaves an eca on --fresh alone: 0, no compact asked" 0 '^$'
c "22b.F2 ... (still no claude -p)" [ "$(wc -l < "$EU/pargv.log")" = "$N22BF" ]
"$C" "$X22B" agent llm set "$ME/eca-llm" claude --no-a2a > /dev/null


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
c "22b.13 eca close: the screen's tmux socket file (tmux leaves it) is gone too" bash -c '[ ! -e "$0" ] && [ -d "${0%/*}" ]' "$TMUX_TMPDIR/tmux-$(id -u)/$SN22B"
"$C" "$K22B" ctl stop > /dev/null
waitfor '! kill -0 $K22BP 2>/dev/null' 200
