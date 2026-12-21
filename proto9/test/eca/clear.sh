#!/usr/bin/env bash
# clear.sh: harness eca-clear: agent clear on an eca forgets the CLI conversation (session.json, claude/recap.json), so the next round starts a new session with no recap; history rm --all is refused.
# Boots a root of its own at <work>/r and starts src/eca-claude with a stub `claude` first on PATH (logs its argv and stdin, answers a result per message; never a real CLI).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-clear "$1" "$2"
rm -rf "$W"; mkdir -p "$W/stub"; W=$(realpath "$W")
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT
cat > "$W/stub/claude" <<PY
#!/usr/bin/env python3
# stub claude: logs the argv and every stdin line to $W/claude.log, answers each stream-json user message with a result
import json, sys
log = open("$W/claude.log", "a")
log.write("ARGV " + json.dumps(sys.argv[1:]) + "\n"); log.flush()
for line in sys.stdin:
    log.write("IN " + line); log.flush()
    try:
        m = json.loads(line)
    except ValueError:
        continue
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "stub ok", "num_turns": 1,
                      "usage": {"input_tokens": 5, "output_tokens": 2}, "user_message_uuids": [m.get("uuid")]}), flush=True)
PY
chmod +x "$W/stub/claude"
export PATH="$W/stub:$PATH"
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq -- "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
if ! out=$(aos-boot "$R" 2>&1); then echo "FAIL boot"; echo "$out" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; fi
R=$(realpath "$R")
if ! N=$(aos req "$R" kernel exec --log eca.log "$H/src/eca-claude" 2>&1); then echo "FAIL exec"; echo "$N" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; fi
P=$R/kernel/procs/$N
for i in $(seq 100); do aos req "$P" agent status >/dev/null 2>&1 && break; sleep 0.1; done
A() { aos req "$P" agent "$@" </dev/null 2>&1; }
argvs() { grep '^ARGV ' "$W/claude.log" 2>/dev/null | sed 's/"--append-system-prompt".*//'; }      # one line per CLI start, up to the system text
sess() { sed -n 's/.*"session": *"\([^"]*\)".*/\1/p' "$P/eca/session.json" 2>/dev/null; }

# (a) an eca that has not run a round has no CLI conversation: clear is 0, nothing is made
chk never-run-llm '^\$AOS_HOME/lib/agent/eca/eca-llm claude' "$(A llm)"
A clear >/dev/null; chk never-run-clear-rc '^0$' "$?"
chk never-run-no-session '^none$' "$([ -e "$P/eca/session.json" ] && echo there || echo none)"
chk never-run-no-cli '^none$' "$([ -e "$W/claude.log" ] && echo called || echo none)"

# (b) a conversation the CLI is on (session.json) and a recap owed (claude/recap.json): clear forgets both
mkdir -p "$P/eca/claude"
printf '{"cli": "claude", "session": "old-id"}\n' > "$P/eca/session.json"
printf '{"lost": "old-id", "why": "the CLI has no saved conversation under that id"}\n' > "$P/eca/claude/recap.json"
A clear >/dev/null; chk clear-rc '^0$' "$?"
chk clear-session-gone '^none$' "$([ -e "$P/eca/session.json" ] && echo there || echo none)"
chk clear-recap-gone '^none$' "$([ -e "$P/eca/claude/recap.json" ] && echo there || echo none)"
chk clear-history-empty '^$' "$(A history ls -a)"
# history rm --all is refused on an eca (clear is the one way to empty its conversation); history is not changed
chk rm-all-refused-rc '^2$' "$(A history rm --all >/dev/null; echo $?)"
chk rm-all-refused-text 'agent clear' "$(A history rm --all)"

# (c) the next round: the CLI is started on a new conversation (--session-id <new>, not --resume old-id), with no recap
chk round '^stub ok$' "$(A ask -t 20 hi)"
first=$(argvs | head -1)
chk round-argv-new-session '"--session-id", "[0-9a-f-]{36}"' "$first"
chk round-argv-no-resume '^none$' "$(printf '%s' "$first" | grep -q -- '--resume' && echo resume || echo none)"
chk round-argv-not-old-id '^none$' "$(grep -q old-id "$W/claude.log" && echo old-id || echo none)"
chk round-stdin-has-hi '"content": "[^"]*hi' "$(grep '^IN ' "$W/claude.log" | head -1)"
chk round-no-recap '^none$' "$(grep -q 'could not be continued' "$W/claude.log" && echo recap || echo none)"
new=$(sess)
chk round-session-kept '^[0-9a-f-]{36}$' "$new"
chk round-session-new '^1$' "$([ -n "$new" ] && [ "$new" != old-id ] && echo 1)"
chk round-session-in-argv "$new" "$first"
chk history-after-round '^1	user	hi$' "$(A history ls -a | sed -n 1p)"

# (d) the control: the same two files without a clear are what the CLI is told to continue, with the recap (so the checks above can fail)
printf '{"cli": "claude", "session": "old-id"}\n' > "$P/eca/session.json"
printf '{"lost": "old-id", "why": "the CLI has no saved conversation under that id"}\n' > "$P/eca/claude/recap.json"
chk round2 '^stub ok$' "$(A ask -t 20 again)"
chk control-resume-old-id '"--resume", "old-id"' "$(argvs | tail -1)"
chk control-recap-sent '^recap$' "$(grep '^IN ' "$W/claude.log" | tail -1 | grep -q 'could not be continued' && echo recap)"
# and a clear after it: the third round is a new conversation again
A clear >/dev/null; chk clear2-rc '^0$' "$?"
chk clear2-session-gone '^none$' "$([ -e "$P/eca/session.json" ] && echo there || echo none)"
chk round3 '^stub ok$' "$(A ask -t 20 third)"
last=$(argvs | tail -1)
chk round3-new-session '"--session-id", "[0-9a-f-]{36}"' "$last"
chk round3-not-resume '^none$' "$(printf '%s' "$last" | grep -q -- '--resume' && echo resume || echo none)"
chk round3-session-differs "^1$" "$([ "$(sess)" != "$new" ] && echo 1)"
chk round3-history '^1	user	third$' "$(A history ls -a | sed -n 1p)"
finish
