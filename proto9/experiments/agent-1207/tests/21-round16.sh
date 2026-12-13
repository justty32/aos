# tests/21-round16.sh: run.sh section 21 (round 16: the extension eca-a2a 0.2.0 with a stand-in Claude Code that has an inbox socket and runs the hooks of the --settings file it is given -- no model; hole 180: the rounds the open screen stopped run again when it goes; hole 179: flags among and after the words; hole 181: a tool's stderr is not given to the model; 21.21, line alt-leak-1212: run from under a live Claude Code, its inbox socket in the env, nothing is said into that inbox); sourced by run.sh in order (it starts its own kernel K21 whose PATH has the stand-in claude, in run.sh's own tmux server). Not a script of its own.
echo; echo "# 21. round 16: eca-a2a, holes 179-181"

E21=$W/eca21; mkdir -p "$E21/bin"
cat > "$E21/bin/claude" <<'EOF'
#!/usr/bin/env python3
# claude: a stand-in Claude Code for section 21 (no model; ../clear: a /clear typed in the screen, another session id). -p: the llm path, answers "cli -p: <prompt>" (../pslow holding S: after S s, a turn that takes long; section 25). Else a screen: an inbox socket, the hooks of --settings run as Claude Code runs them (SessionStart with CLAUDE_CODE_MESSAGING_SOCKET, UserPromptSubmit per message taken in, Stop with the answer). ../mode: normal | noack | lateack S | die | nohook | inherit (its hooks get no inbox of its own, only the env it was started with: 21.21); ../inherited.log: which of a Claude Code session's names each start got; ../human holding S: a turn typed in the screen that lasts S s.
import json, os, re, socket, subprocess, sys, threading, time
D = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
argv = sys.argv[1:]
def mode():
    try:
        return open(os.path.join(D, 'mode')).read().split()
    except OSError:
        return ['normal']
def note(f, line):
    with open(os.path.join(D, f), 'a') as fh:
        fh.write(line + '\n')
FOREIGN = ('CLAUDE_CODE_MESSAGING_SOCKET', 'CLAUDE_CODE_MESSAGING_TOKEN', 'CLAUDE_CODE_SESSION_ID', 'CLAUDE_CODE_BRIDGE_SESSION_ID', 'CLAUDE_CODE_CHILD_SESSION', 'CLAUDE_PID', 'CLAUDECODE')
note('inherited.log', ('p ' if '-p' in argv else 'screen ') + (' '.join(k for k in FOREIGN if k in os.environ) or 'none'))     # 21.21: a Claude Code session's names it got from whoever started it
if '-p' in argv:
    prompt = sys.stdin.read()
    note('ran.log', 'p ' + prompt.replace('\n', ' '))
    note('ran-argv.log', json.dumps(argv))
    open(os.path.join(D, 'last-stdin'), 'w').write(prompt)
    if os.path.exists(os.path.join(D, 'pslow')):      # section 25 (user 12-12 paragraphs 461, 462): a turn that takes long
        time.sleep(float(open(os.path.join(D, 'pslow')).read() or 1))
    res = {'type': 'result', 'is_error': False, 'result': 'cli -p: ' + prompt}
    if os.path.exists(os.path.join(D, 'denials')):      # step 5: a refusal Claude Code tells in its JSON
        res['permission_denials'] = json.load(open(os.path.join(D, 'denials')))
    print(json.dumps(res))
    sys.exit(0)
note('screen-argv.log', ' '.join(argv))
note('screen-env.log', 'self=%s kernel=%s' % (os.environ.get('AOS_AGENT_SELF', 'none'), os.environ.get('AOS_KERNEL', 'none')))
hooks = {}
if '--settings' in argv:
    hooks = json.load(open(argv[argv.index('--settings') + 1])).get('hooks', {})
sock = os.path.join(D, 'inbox-%d.sock' % os.getpid())
# the conversation it is on: the id on its command line (--resume, --session-id), as Claude Code; ../clear = a /clear
# typed in the screen: another id, SessionStart again with source clear
sess = [next((argv[i + 1] for i, a in enumerate(argv[:-1]) if a in ('--resume', '--session-id')), 'fake-session')]
def hook(ev, payload):
    payload = dict(payload, hook_event_name=ev, session_id=sess[0])
    for group in hooks.get(ev, []):
        for h in group.get('hooks', []):
            # as Claude Code: its own inbox in the hook's env; mode inherit (21.21): a CLI that sets none, the hook gets
            # whatever the env it was started with has
            env = dict(os.environ) if mode()[0] == 'inherit' else dict(os.environ, CLAUDE_CODE_MESSAGING_SOCKET=sock)
            subprocess.run(h['command'], shell=True, input=json.dumps(payload).encode(), timeout=20, env=env)
srv = socket.socket(socket.AF_UNIX); srv.bind(sock); srv.listen(8)
if mode()[0] != 'nohook':
    hook('SessionStart', {'source': 'startup'})
lock = threading.Lock(); busy = [False]; during = []
def answer(m):
    return 'cli: %s: %s' % (m[0], m[1])
def human():
    while True:
        f = os.path.join(D, 'clear')
        if os.path.exists(f):
            os.remove(f)
            sess[0] = 'cleared-%d-%d' % (os.getpid(), int(time.time() * 1000))
            note('cleared.log', sess[0])
            if mode()[0] != 'nohook':
                hook('SessionStart', {'source': 'clear'})
        f = os.path.join(D, 'human')
        if os.path.exists(f):
            s = float(open(f).read() or 1); os.remove(f)
            hook('UserPromptSubmit', {'prompt': 'a question typed in the screen'})
            with lock:
                busy[0] = True
            time.sleep(s)
            with lock:
                busy[0] = False
                got = list(during); during.clear()
            hook('Stop', {'last_assistant_message': '\n\n'.join(['human: done'] + [answer(m) for m in got])})
        time.sleep(0.05)
threading.Thread(target=human, daemon=True).start()
def take(conn):
    data = b''
    while True:
        b = conn.recv(65536)
        if not b:
            break
        data += b
    conn.close()
    msgs = []
    for line in data.decode().splitlines():
        c = json.loads(line)['message']['content']
        name = re.search(r'from-name="([^"]*)"', c).group(1)
        body = '\n'.join(c.split('\n')[1:-2])
        msgs.append((name, body, c))
    m = mode()
    with lock:
        b = busy[0]
    for n, body, _ in msgs:
        note('got.log', '%s|%s|%s' % (n, body, 'busy' if b else 'idle'))
        note('gotj.log', json.dumps([n, body]))
    if m[0] == 'noack':
        return
    if m[0] == 'lateack':
        time.sleep(float(m[1]))
    with lock:
        if busy[0]:          # taken in between two steps of the turn running (eca-a2a rule 4), answered with it
            for msg in msgs:
                hook('UserPromptSubmit', {'prompt': msg[2]})
                during.append(msg[:2])
            return
    for msg in msgs:
        hook('UserPromptSubmit', {'prompt': msg[2]})
    if m[0] == 'die':
        os._exit(0)
    hook('Stop', {'last_assistant_message': '\n'.join(answer(x) for x in msgs)})
while True:
    conn, _ = srv.accept()
    threading.Thread(target=take, args=(conn,), daemon=True).start()
EOF
chmod +x "$E21/bin/claude"
K21=$W/K21
PATH="$E21/bin:$PATH" "$ME/kernel" "$K21" > "$W/kernel21.log" 2>&1 & K21P=$!; BG+=("$K21P")
waitfor '[ -S "$K21/.sock" ]' 200
x "$C" "$K21" kernel exec "$S"; I21=$(printf '%s\n' "$OUT" | tail -1); X21E=$K21/kernel/procs/$I21
waitfor '[ -S "$X21E/.sock" ]' 200
SN21=aos-eca-$(printf '%s' "$X21E" | sha1sum | cut -c1-10)
EV21=$X21E/eca/a2a/events.jsonl
mode21() { printf '%s\n' "$*" > "$E21/mode"; }
stops21() { grep -c '"ev": "stop"' "$EV21" 2>/dev/null; }
mode21 normal

xt "21.1 eca-llm's own flags (ours): agent llm set <eca-llm> claude --a2a --a2a-wait 2 -> 0" 0 '' "$C" "$X21E" agent llm set "$ME/eca-llm" claude --a2a --a2a-wait 2
xt "21.1 ... peek status: the cli line has the CLI's flags only; a fifth line a2a: on, wait 2 s" 0 '^a2a: on, wait 2 s$' "$C" "$X21E" eca peek status
c "21.1 ... (cli: claude)" bash -c 'printf "%s\n" "$0" | grep -qx "cli: claude"' "$OUT"
xt "21.1 eca open -> 0, the screen's name" 0 "^$SN21\$" "$C" "$X21E" eca open
c "21.1 ... (user 12-09 paragraph 287) the line before the name: attach: tmux -L <name> attach -t <name>" [ "$(printf '%s\n' "$OUT" | tail -2 | head -1)" = "attach: tmux -L $SN21 attach -t $SN21" ]
c "21.1 ... the screen is on its own tmux server (tmux -L <name>), not on the default one" bash -c 'tmux -L "$0" has-session -t "=$0" && ! tmux has-session -t "=$0" 2>/dev/null' "$SN21"
c "21.1 ... that server's prefix is C-] (not the user's C-b), the status line says detach: Ctrl-] d (user 12-09 paragraphs 288, 292)" bash -c '[ "$(tmux -L "$0" show-options -gv prefix)" = "C-]" ] && [ "$(tmux -L "$0" show-options -gv prefix2)" = None ] && tmux -L "$0" show-options -gv status-right | grep -qF "detach: Ctrl-] d"' "$SN21"
c "21.1 ... the screen's claude got --settings <X/eca/a2a/settings.json> (nothing of the user's own settings written)" waitfor 'grep -q -- "--settings $X21E/eca/a2a/settings.json" "$E21/screen-argv.log"' 200
c "21.1 ... the settings: crossSessionInbound accept, SessionStart, UserPromptSubmit and Stop run eca-a2a-hook <X>" python3 -c 'import json,sys
d=json.load(open(sys.argv[1]))
cmds={e: d["hooks"][e][0]["hooks"][0]["command"] for e in ("SessionStart", "UserPromptSubmit", "Stop")}
sys.exit(0 if d["crossSessionInbound"] == "accept" and all(c.endswith("eca-a2a-hook " + sys.argv[2]) for c in cmds.values()) else 1)' "$X21E/eca/a2a/settings.json" "$X21E"
c "21.1 ... the SessionStart hook wrote the CLI's inbox socket into X/eca/a2a/events.jsonl" waitfor 'grep -q "\"ev\": \"start\".*inbox-" "$EV21"' 200
# user 12-12: after a /clear in the screen the next open went back to the conversation before it
sid21() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["session"])' "$X21E/eca/session.json"; }
S021=$(sid21)
c "21.1b eca rule 6 (user 12-12): the screen's CLI runs on the id kept in X/eca/session.json" bash -c '[ -n "$0" ] && grep -qF -- "--session-id $0" "$1"' "$S021" "$E21/screen-argv.log"
: > "$E21/clear"
c "21.1b ... a /clear in the screen (SessionStart, source clear, another id): X/eca/session.json keeps the new id" waitfor '[ -s "$E21/cleared.log" ] && [ "$(sid21)" = "$(tail -1 "$E21/cleared.log")" ]' 200
c "21.1b ... (not the one before; cli still claude)" bash -c '[ "$(python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print(d[\"cli\"], d[\"session\"] != sys.argv[2])" "$0/eca/session.json" "$1")" = "claude True" ]' "$X21E" "$S021"
c "21.1b ... the event is written too (source clear; the inbox as before)" grep -q '"ev": "start".*"source": "clear"' "$EV21"

# --- rules 1, 2, 5: put in, one sentence a message, the sender; the answer is the turn's ---
xt "21.2 eca-a2a rules 1, 5: ask while the screen is open -> 0, the answer of the CLI's turn in the screen (no CLI -p started)" 0 '^cli: aos-notify: hello there$' "$C" "$X21E" agent ask hello there
c "21.2 ... rule 2: no from -> the sender aos-notify; it went into the screen's inbox" grep -qx 'aos-notify|hello there|idle' "$E21/got.log"
c "21.2 ... (no claude -p ran)" [ ! -s "$E21/ran.log" ]
xt "21.2 rule 2: ask --from /some/asker -> the sender is that from" 0 '^cli: /some/asker: who sent this$' "$C" "$X21E" agent ask --from /some/asker who sent this
xt "21.2 ... the history has the round and its answer (agent rule 13)" 0 'assistant.*cli: /some/asker: who sent this' "$C" "$X21E" agent history ls
IN='{"system": "", "history": [], "tools": [], "round": [{"id": "m1", "text": "one"}, {"id": "m2", "text": "two", "from": "/x/y"}]}' xt "21.2 rule 1: a round of two sentences -> two messages, one each (eca-llm called as the llm, AOS_AGENT_SELF)" 0 '"text": "cli: aos-notify: one\\ncli: /x/y: two"' env AOS_AGENT_SELF="$X21E" "$ME/eca-llm" claude --a2a --a2a-wait 2
c "21.2 ... (two lines in the inbox, in order)" bash -c 'tail -2 "$0" | tr "\n" ";" | grep -qx "aos-notify|one|idle;/x/y|two|idle;"' "$E21/got.log"
IN='{"system": "", "history": [], "tools": [], "round": [{"id": "m1", "text": "q \"<x>\" &", "from": "a\"b<c>&d"}]}' xt "21.2 ... a from with \" < > & is shown without them; the text as it is" 0 'cli: abcd: q \\"<x>\\" &' env AOS_AGENT_SELF="$X21E" "$ME/eca-llm" claude --a2a
L21=/home/someone/aos9/run/main/kernel/procs/repo-aos/kernel/procs/a-long-agent-name/kernel/procs/main      # 98 characters
IN='{"system": "", "history": [], "tools": [], "round": [{"id": "m1", "text": "long one", "from": "'"$L21"'"}]}' xt "21.2 ... a from longer than 64 characters is shown whole, not cut (12-12, user paragraph 451: a mail sender's root)" 0 "cli: $L21: long one" env AOS_AGENT_SELF="$X21E" "$ME/eca-llm" claude --a2a
c "21.2 ... (the inbox got the whole root as from-name)" grep -qxF "$L21|long one|idle" "$E21/got.log"

# --- rule 4: the CLI busy with a turn typed in the screen: put in at once, answered with that turn ---
N=$(stops21); echo 2 > "$E21/human"
c "21.3 (a turn typed in the screen starts: UserPromptSubmit without our receipt)" waitfor 'grep -q "\"ev\": \"prompt\", \"ack\": null" "$EV21"' 200
T1=$(date +%s%N)
xt "21.3 eca-a2a rule 4: ask while the CLI is busy -> put in at once (not waited), the answer is that turn's (both)" 0 'human: done' "$C" "$X21E" agent ask while busy
c "21.3 ... it went in while the CLI was busy (not after the turn)" grep -qx 'aos-notify|while busy|busy' "$E21/got.log"
c "21.3 ... the answer has ours too (rule 5: merged into one turn)" bash -c 'printf "%s\n" "$0" | grep -qx "cli: aos-notify: while busy"' "$OUT"

# --- rule 8: a sentence starting with / -> not put in, blocked ---
G=$(wc -l < "$E21/got.log")
x "$C" "$X21E" agent ask /compact now
t "21.4 eca-a2a rule 8: a sentence starting with / -> not put in, blocked (the round stops: 3), says type it in the screen or close it" T 'starts with "/" \(eca-a2a rule 8'
c "21.4 ... nothing went into the inbox" [ "$(wc -l < "$E21/got.log")" = "$G" ]
xt "21.4 ... (agent ctl cancel drops the stopped round)" 0 '' "$C" "$X21E" agent ctl cancel

# --- rules 3, 7: put in, never taken in while idle -> after T (2 s) blocked ---
mode21 noack; T1=$(date +%s%N)
x "$C" "$X21E" agent ask never taken
t "21.5 eca-a2a rules 3, 7: put in, no receipt while idle for T (--a2a-wait 2) -> blocked, the round stops (3)" T 'could not be put into it \(eca-a2a rule 7\).*within 2 s'
c "21.5 ... after about T ($(ms "$T1") ms; at least 2000)" [ "$(ms "$T1")" -ge 2000 ]
xt "21.5 ... (agent ctl cancel)" 0 '' "$C" "$X21E" agent ctl cancel

# --- hole (spec map, not sure 7): taken in after T -> answered once late, and once more when the round runs again ---
mode21 lateack 3; N=$(stops21)
x "$C" "$X21E" agent ask late one; IL21=$(printf '%s\n' "$OUT" | tail -1)
t "21.6 taken in only after T (3 s > 2 s) -> blocked (3)" T 'within 2 s'
c "21.6 ... the CLI still answers it later (no one waits for that answer)" waitfor '[ "$(stops21)" -gt "$N" ] && tail -1 "$EV21" | grep -q "late one"' 200
mode21 normal
xt "21.6 ... ctl retry -> put in again and answered" 0 '' "$C" "$X21E" agent ctl retry
xt "21.6 ... listen <id> -> the answer" 0 'cli: aos-notify: late one' "$C" "$X21E" agent listen "$IL21"
c "21.6 ... so the CLI got it twice and answered twice (eca-a2a 'not sure' 7; hole 182)" bash -c '[ "$(grep -c "^aos-notify|late one|" "$0")" = 2 ] && [ "$(grep -c "\"ev\": \"stop\".*late one" "$1")" = 2 ]' "$E21/got.log" "$EV21"

# --- rule 7: no inbox told (the hook never ran), codex and pi have none, a bad --a2a-wait ---
IN='{"system": "", "history": [], "tools": [], "round": [{"id": "m1", "text": "hi"}]}' xt "21.7 codex with --a2a while its screen is open -> 1 (not 3): no inbox, so eca-a2a is off (round 17): blocked as eca rule 6" E1 'no answer by this path.*eca-a2a is off: codex has no inbox' env AOS_AGENT_SELF="$X21E" "$ME/eca-llm" codex --a2a
IN='{"system": "", "history": [], "tools": [], "round": [{"id": "m1", "text": "hi"}]}' xt "21.7 ... pi too" E1 'eca-a2a is off: pi has no inbox' env AOS_AGENT_SELF="$X21E" "$ME/eca-llm" pi --a2a --model x
IN='{"system": "", "history": [], "tools": [], "round": [{"id": "m1", "text": "hi"}]}' xt "21.7 ... codex without --a2a: the round-15 line (eca rule 6)" E1 'the eca screen is open \(tmux session [^)]*\): no answer by this path' env AOS_AGENT_SELF="$X21E" "$ME/eca-llm" codex
IN='{"system": "", "history": [], "tools": [], "round": [{"id": "m1", "text": "hi"}]}' xt "21.7 ... --a2a-wait x -> 2" E2 'a2a-wait wants seconds' "$ME/eca-llm" claude --a2a-wait x
xt "21.7 (agent ctl cancel: nothing; close the screen)" 0 '' "$C" "$X21E" eca close
mode21 nohook
xt "21.7 a screen whose CLI told no inbox (its SessionStart hook did not run) -> open 0" 0 '' "$C" "$X21E" eca open
x "$C" "$X21E" agent ask no inbox here
t "21.7 ... ask -> blocked (3): the CLI has told no inbox yet" T 'told no inbox yet'
xt "21.7 ... (agent ctl cancel)" 0 '' "$C" "$X21E" agent ctl cancel
xt "21.7 ... (eca close)" 0 '' "$C" "$X21E" eca close

# --- rule 6: taken in, the screen goes before the answer -> non-0, not 3; hole 180: the round runs again (claude -p) ---
mode21 die
xt "21.8 (eca open)" 0 '' "$C" "$X21E" eca open
waitfor 'grep -q "\"ev\": \"start\"" "$EV21"' 200
IN='{"system": "", "history": [], "tools": [], "round": [{"id": "m1", "text": "hi"}]}' xt "21.8 eca-a2a rule 6: taken in, then the CLI quits (the screen goes) -> 1 (not 3), says the screen closed before the turn finished" E1 'the eca screen closed before the CLI finished' env AOS_AGENT_SELF="$X21E" "$ME/eca-llm" claude --a2a --a2a-wait 2
c "21.8 ... (the screen is gone)" bash -c '! tmux -L "$0" has-session -t "=$0" 2>/dev/null' "$SN21"
xt "21.8 (eca open again)" 0 '' "$C" "$X21E" eca open
waitfor 'grep -q "\"ev\": \"start\"" "$EV21"' 200
: > "$E21/ran.log"
x "$C" "$X21E" agent ask -k -t 15 gone midway
t "21.8 the same through the agent, ask -k: the screen goes, the round stops; hole 180 (choice a): it runs again by itself on the llm path (claude -p)" 0 '^cli -p: gone midway$'
c "21.8 ... (claude -p ran once; no ctl retry was given)" [ "$(grep -c . "$E21/ran.log")" = 1 ]

# --- hole 180 without the extension: the rounds blocked while the screen was open run again at eca close ---
mode21 normal
xt "21.9 without eca-a2a (round 17: on by default, so --no-a2a): agent llm set <eca-llm> claude --no-a2a" 0 '' "$C" "$X21E" agent llm set "$ME/eca-llm" claude --no-a2a
xt "21.9 ... eca open" 0 '' "$C" "$X21E" eca open
c "21.9b (user 12-12) without eca-a2a the screen's claude still gets --settings <X/eca/screen-settings.json>: one SessionStart hook, eca-a2a-hook <X> session, and (12-13) PreToolUse, PostToolUse, PostToolUseFailure running eca-steps-hook <X>, nothing else" bash -c 'for i in $(seq 100); do grep -qF -- "--settings $0/eca/screen-settings.json" "$1/screen-argv.log" && break; sleep 0.1; done; python3 -c "import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if list(d) == [\"hooks\"] and sorted(d[\"hooks\"]) == [\"PostToolUse\", \"PostToolUseFailure\", \"PreToolUse\", \"SessionStart\"] and all(d[\"hooks\"][e][0][\"hooks\"][0][\"command\"].endswith(\"eca-steps-hook \" + sys.argv[2]) for e in (\"PreToolUse\", \"PostToolUse\", \"PostToolUseFailure\")) and d[\"hooks\"][\"SessionStart\"][0][\"hooks\"][0][\"command\"].endswith(\"eca-a2a-hook \" + sys.argv[2] + \" session\") else 1)" "$0/eca/screen-settings.json" "$0"' "$X21E" "$E21"
NE21=$(grep -c . "$EV21" 2>/dev/null); NC21=$(grep -c . "$E21/cleared.log")
: > "$E21/clear"
c "21.9b ... a /clear in that screen: X/eca/session.json keeps the new id" waitfor '[ "$(grep -c . "$E21/cleared.log")" -gt "$NC21" ] && [ "$(sid21)" = "$(tail -1 "$E21/cleared.log")" ]' 200
c "21.9b ... no event written (no eca-a2a: no X/eca/a2a/events.jsonl line)" [ "$(grep -c . "$EV21" 2>/dev/null)" = "$NE21" ]
S921=$(sid21)
xt "21.9 ... peek status: the fifth line a2a: off (--no-a2a) (round 17)" 0 '^a2a: off \(--no-a2a\)$' "$C" "$X21E" eca peek status
c "21.9 ... (5 lines)" [ "$(lines)" = 5 ]
x "$C" "$X21E" agent ask blocked first; IB21=$(printf '%s\n' "$OUT" | tail -1)
t "21.9 ... ask while the screen is open: blocked (eca rule 6), 3; it does not say ctl retry any more" T 'the eca screen is open .*runs again by itself'
IN='{"id": 1, "from": "/some/sender", "to": "/elsewhere", "at": "2026-12-09T01:02:03Z", "status": "REQUEST", "title": "mail 21", "text": "body"}' xt "21.9 ... a letter comes in (its notice joins the stopped round, blocked too)" 0 '' "$ME/mail-put" "$X21E"
c "21.9 ... (waiting: 2 ids)" waitfor '"$C" "$X21E" agent status | grep -qE "^waiting: m[0-9]+ m[0-9]+ "' 200
: > "$E21/ran.log"
xt "21.9 hole 180 (choice a): eca close -> 0" 0 '' "$C" "$X21E" eca close
xt "21.9 ... the stopped round runs by itself (no ctl retry): listen <id> -> the CLI's answer (claude -p)" 0 '^cli -p: ' "$C" "$X21E" agent listen "$IB21"
c "21.9 ... idle again, nothing waiting" waitfor '[ "$(ast "$X21E")" = idle ]' 200
# a round stopped for another reason is not run again by eca close
mkdir -p "$E21/fail"
printf '#!/bin/sh\n# eca-llm: a failing llm named eca-llm (so the agent is an eca) for 21.9\ncat > /dev/null; echo "error: failing on purpose"; exit 1\n' > "$E21/fail/eca-llm"; chmod +x "$E21/fail/eca-llm"
xt "21.9 an eca whose llm fails for another reason" 0 '' "$C" "$X21E" agent llm set "$E21/fail/eca-llm" claude
xt "21.9 ... (eca open)" 0 '' "$C" "$X21E" eca open
c "21.9b ... the next screen opens on the conversation after the /clear (its command line has that id), not the one before" waitfor 'grep -qF -- "--session-id $S921" "$E21/screen-argv.log"' 200
x "$C" "$X21E" agent ask fails otherwise
t "21.9 ... ask -> 3 (the llm failed: not the screen)" T 'failing on purpose'
xt "21.9 ... eca close -> 0" 0 '' "$C" "$X21E" eca close
sleep 1.5
xt "21.9 ... that round was not run again (still waiting)" 0 '^waiting: ' "$C" "$X21E" agent status
xt "21.9 ... (agent ctl cancel)" 0 '' "$C" "$X21E" agent ctl cancel

# --- hole 180: the screen goes some other way (tmux kill-session): the agent sees it (a thread, while such a round waits) ---
xt "21.10 (without eca-a2a: --no-a2a, eca open)" 0 '' "$C" "$X21E" agent llm set "$ME/eca-llm" claude --no-a2a
xt "21.10 ... (eca open)" 0 '' "$C" "$X21E" eca open
x "$C" "$X21E" agent ask blocked then killed; IK21=$(printf '%s\n' "$OUT" | tail -1)
t "21.10 ask while open: blocked, 3" T 'the eca screen is open'
tmux -L "$SN21" kill-session -t "=$SN21"
xt "21.10 hole 180: the screen killed with tmux (not eca close): the round runs by itself within a few s" 0 '^cli -p: blocked then killed$' "$C" "$X21E" agent listen "$IK21"
. "$ME/tests/21b-media.sh"      # pictures (step 5 of p9-media-impl-1211), same kernel and agent
"$C" "$K21" kernel rm --kill "$I21" > /dev/null

# --- line alt-leak-1212: run from under a live Claude Code (its inbox socket and ids in the env, as a test started in
# its terminal has them): the screen's CLI and claude -p never get them, nothing is said into that inbox ---
E21L=$W/leak21; mkdir -p "$E21L/bin" "$E21L/up"; cp "$E21/bin/claude" "$E21L/bin/claude"; echo normal > "$E21L/mode"
cat > "$E21L/up.py" <<'EOF'
# up.py DIR: a stand-in for a live Claude Code's inbox -- listens on DIR/<its pid>.sock (the shape Claude Code names it), the path in DIR/path; every connection and its bytes in DIR/bytes
import os, socket, sys
d = sys.argv[1]; p = os.path.join(d, '%d.sock' % os.getpid())
s = socket.socket(socket.AF_UNIX); s.bind(p); s.listen(8)
open(os.path.join(d, 'path'), 'w').write(p)
while True:
    c, _ = s.accept()
    with open(os.path.join(d, 'bytes'), 'ab') as fh:
        fh.write(b'<connection>')
        while True:
            b = c.recv(65536)
            if not b:
                break
            fh.write(b)
    c.close()
EOF
python3 "$E21L/up.py" "$E21L/up" & UP21P=$!; BG+=("$UP21P")
waitfor '[ -s "$E21L/up/path" ]' 200; UP21=$(cat "$E21L/up/path")
K21L=$W/K21L
PATH="$E21L/bin:$PATH" CLAUDE_CODE_MESSAGING_SOCKET="$UP21" CLAUDE_CODE_MESSAGING_TOKEN=upper-token CLAUDE_CODE_SESSION_ID=upper-session \
  CLAUDE_CODE_BRIDGE_SESSION_ID=upper-bridge CLAUDE_CODE_CHILD_SESSION=1 CLAUDE_PID=$UP21P CLAUDECODE=1 "$ME/kernel" "$K21L" > "$W/kernel21l.log" 2>&1 & K21LP=$!; BG+=("$K21LP")
waitfor '[ -S "$K21L/.sock" ]' 200
x "$C" "$K21L" kernel exec "$S"; X21L=$K21L/kernel/procs/$(printf '%s\n' "$OUT" | tail -1)
waitfor '[ -S "$X21L/.sock" ]' 200
EV21L=$X21L/eca/a2a/events.jsonl
P21L=$(procof "$X21L" | head -1)
c "21.21 (the agent runs with the live session's inbox socket in its env, as from under a live Claude Code)" bash -c '[ -n "$0" ] && tr "\0" "\n" < /proc/$0/environ | grep -qxF "CLAUDE_CODE_MESSAGING_SOCKET=$1"' "$P21L" "$UP21"
xt "21.21 ... (agent llm set <eca-llm> claude --a2a --a2a-wait 2)" 0 '' "$C" "$X21L" agent llm set "$ME/eca-llm" claude --a2a --a2a-wait 2
xt "21.21 eca open -> 0" 0 '' "$C" "$X21L" eca open
c "21.21 ... the screen's CLI got none of the live session's names (socket, token, ids, pid, CLAUDECODE): eca open takes them away" waitfor 'grep -qx "screen none" "$E21L/inherited.log" 2>/dev/null' 200
c "21.21 ... the SessionStart hook kept the screen's own inbox" waitfor 'grep -q "\"ev\": \"start\", \"socket\": \"$E21L/inbox-" "$EV21L"' 200
xt "21.21 ask hello -> the answer of the screen's CLI" 0 '^cli: aos-notify: hello$' "$C" "$X21L" agent ask hello
c "21.21 ... it went into the screen's own inbox" grep -qx 'aos-notify|hello|idle' "$E21L/got.log"
c "21.21 ... the live session's inbox got nothing (not one byte, no connection)" [ ! -e "$E21L/up/bytes" ]
xt "21.21 (eca close)" 0 '' "$C" "$X21L" eca close
echo inherit > "$E21L/mode"
xt "21.21 a CLI that sets no inbox of its own (its hook gets the env it was started with): eca open -> 0" 0 '' "$C" "$X21L" eca open
c "21.21 ... its SessionStart kept no inbox (the live session's socket never reached it)" waitfor '[ "$(grep -c "\"ev\": \"start\"" "$EV21L" 2>/dev/null)" = 1 ] && grep -q "\"ev\": \"start\", \"socket\": \"\"" "$EV21L"' 200
x "$C" "$X21L" agent ask hello again
t "21.21 ... ask -> blocked (3): the CLI has told no inbox yet" T 'told no inbox yet'
xt "21.21 ... (agent ctl cancel)" 0 '' "$C" "$X21L" agent ctl cancel
xt "21.21 ... (eca close)" 0 '' "$C" "$X21L" eca close
echo normal > "$E21L/mode"
xt "21.21 no screen: ask -> claude -p answers" 0 '^cli -p: hello by p$' "$C" "$X21L" agent ask hello by p
c "21.21 ... claude -p got none of the live session's names (eca-llm takes them away)" grep -qx "p none" "$E21L/inherited.log"
c "21.21 ... (every CLI started here got none)" [ "$(grep -cv " none\$" "$E21L/inherited.log")" = 0 ]
"$C" "$K21L" kernel rm --kill "$(basename "$X21L")" > /dev/null
kill "$K21LP" 2>/dev/null; waitfor '! kill -0 $K21LP 2>/dev/null' 200
c "21.21 ... at the end still nothing reached the live session's inbox" [ ! -e "$E21L/up/bytes" ]
kill "$UP21P" 2>/dev/null

# --- hole 179 (choice a): a word starting with - is a flag wherever it is; after -- all is words; one quoted argument is one word ---
newagent; A21=$P; waitfor '[ -S "$A21/.sock" ]' 200
T1=$(date +%s%N)
xt "21.11 hole 179: agent ask hi -t 5 -> the words are hi (and -t 5 the timeout)" 0 '^echo: hi$' "$C" "$A21" agent ask hi -t 5
xt "21.11 ... one-shot S agent ask \"fix the -t bug\" (one argument, S runs itself) -> the words as they are" 0 '^echo: fix the -t bug$' "$CX" "$S" agent ask "fix the -t bug"
# round 17 (request spec rule 3a, the user's paragraph 262): over a .sock the caller puts the double quotes back,
# so one quoted argument is one argument there too (round 16 got 2 here: the line was split on blanks)
xt "21.11 ... the running agent (over .sock): agent ask \"fix the -t bug\" -> the words as they are (round 17: rule 3a)" 0 '^echo: fix the -t bug$' "$C" "$A21" agent ask "fix the -t bug"
IN='fix the -t bug' xt "21.11 ... the same words on stdin (agent rule 1) -> as they are" 0 '^echo: fix the -t bug$' "$C" "$A21" agent ask
xt "21.11 ... agent ask -- fix the -t bug -> after --, all is words" 0 '^echo: fix the -t bug$' "$C" "$A21" agent ask -- fix the -t bug
xt "21.11 ... agent ask hi -t 5 there -> a flag among the words eats its value; the words: hi there" 0 '^echo: hi there$' "$C" "$A21" agent ask hi -t 5 there
xt "21.11 ... agent ask hi -x -> 2 (an unknown flag is a usage error)" E2 'unrecognized arguments: -x' "$C" "$A21" agent ask hi -x
xt "21.11 ... agent ask hi --model haiku -> 2 (a flag ask does not know)" E2 'unrecognized' "$C" "$A21" agent ask hi --model haiku
xt "21.11 ... say note --queue -> the words note, --queue a flag" 0 '^m[0-9]+$' "$C" "$A21" agent say note --queue
SQ21=$(printf '%s\n' "$OUT" | tail -1)
xt "21.11 ... (its answer: echo: note)" 0 '^echo: note$' "$C" "$A21" agent listen "$SQ21"
xt "21.11 ... a --from after the words counts as given" 0 '^echo: hi$' env AOS_AGENT_SELF=/some/self "$C" "$A21" agent ask hi --from /given/one
"$C" "$A21" agent history ls > "$W/h21.txt" 2>&1
c "21.11 ... (in the history: from /given/one)" grep -q "user (from /given/one)${TAB}hi" "$W/h21.txt"
xt "21.11 ... --from only after -- is words: nothing is added any more" 0 '^echo: tell --from x$' env AOS_AGENT_SELF=/some/self "$C" "$A21" agent ask -- tell --from x
"$C" "$A21" agent history ls > "$W/h21.txt" 2>&1
c "21.11 ... (in the history: the words as they are; no from)" bash -c 'grep -q "tell --from x" "$0" && ! grep -q "(from /some/self)" "$0"' "$W/h21.txt"
xt "21.11 ... one-shot S agent ask hi -t 5 -> hi too" 0 '^echo: hi$' "$CX" "$S" agent ask hi -t 5
# the same rule for the other subcommands that take words (goal set, mail send, compact): goal set here
newagent; G21=$P; IG21=$ID; waitfor '[ -S "$G21/.sock" ]' 200
xt "21.11 ... goal set keep going -n 2 now -> 0 (a flag among the words)" 0 '' "$C" "$G21" agent goal set keep going -n 2 now
x "$C" "$G21" agent goal
c "21.11 ... goal: nudges 2, the text keep going now" bash -c 'printf "%s\n" "$0" | grep -qx "nudges: 2" && printf "%s\n" "$0" | grep -q "keep going now"' "$OUT"
xt "21.11 ... goal set -- step -n 2 -> the words as they are (after --)" 0 '' "$C" "$G21" agent goal set -- step -n 2
x "$C" "$G21" agent goal
c "21.11 ... goal: nudges 3 (the default), the text step -n 2" bash -c 'printf "%s\n" "$0" | grep -qx "nudges: 3" && printf "%s\n" "$0" | grep -q "step -n 2"' "$OUT"
xt "21.11 ... goal set hi -x -> 2" E2 'unrecognized arguments: -x' "$C" "$G21" agent goal set hi -x
"$C" "$G21" agent goal clear > /dev/null; "$C" "$K" kernel kill "$IG21" > /dev/null

# --- hole 181 (choice a): only a tool's stdout goes to the model; stderr is dropped (the log says how many bytes) ---
cat > "$W/errtool21" <<'EOF'
#!/bin/sh
# errtool21: a tool for section 21: prints one line on stdout and one on stderr; {"fail": true} exits 5
if [ "$1" = tooldef ]; then echo '{"name": "errtool", "description": "Out and err.", "inputSchema": {"type": "object", "properties": {"fail": {"type": "boolean"}}}}'; exit 0; fi
a=$(cat); echo "out line"; echo "secret on stderr" >&2
case "$a" in *true*) exit 5;; esac
EOF
chmod +x "$W/errtool21"
xt "21.12 (tools add errtool)" 0 '' "$C" "$A21" agent tools add "$W/errtool21"
xt "21.12 hole 181: the model gets the tool's stdout only" 0 '^tool results: out line$' "$C" "$A21" agent ask 'use errtool {}'
xt "21.12 ... a tool that fails (exit 5): the model still gets error (exit 5) and its stdout, no stderr" 0 '^tool results: error \(exit 5\): out line$' "$C" "$A21" agent ask 'use errtool {"fail": true}'
c "21.12 ... (nowhere in the history)" bash -c '! "$0" "$1" agent history ls -a -j | grep -q "secret on stderr"' "$C" "$A21"
IN='{}' xt "21.12 ... agent tools call errtool (tools-call): stdout only" 0 '^out line$' "$C" "$A21" agent tools call errtool
c "21.12 ... (one line, no stderr)" [ "$(lines)" = 1 ]
c "21.12 ... the agent's log says a tool wrote on stderr (how many bytes, not what)" bash -c 'grep -q "tool errtool: 17 bytes on stderr, not given to the model" "$0/log" && ! grep -q "secret on stderr" "$0/log"' "$A21"
"$C" "$K" kernel rm --kill "$(basename "$A21")" > /dev/null

kill "$K21P" 2>/dev/null; waitfor '! kill -0 $K21P 2>/dev/null' 200
c "21.13 the stand-in screens are gone (no inbox socket process of section 21 left)" bash -c '! pgrep -f "$0/bin/claude" > /dev/null' "$E21"
