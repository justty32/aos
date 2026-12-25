#!/usr/bin/env bash
# line.sh: harness eca-line: eca-llm's --env and --merge-settings on every start of the CLI, `agent llm` hiding the values, and the eca guard at a start that cannot take it.
# Boots a root of its own at <work>/r with one eca-claude per case and stub claude, codex, pi, agy first on PATH (line-stub.py; never a real CLI); its screens on a private $TMUX_TMPDIR.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-line "$1" "$2"
rm -rf "$W"; mkdir -p "$W/unit" "$W/stub" "$W/starts" "$W/work" "$W/conf" "$W/conf2/projects/p" "$W/home2"; W=$(realpath "$W")
R=$W/r
T=$(mktemp -d /tmp/ecal.XXXXXX)      # short: tmux sockets
SCREENS=()
cleanup() {
  local s
  aos-shutdown "$R" >/dev/null 2>&1
  [ -z "${TA-}" ] || rm -rf "$TA" "$TB"
  for s in "$T"/tmux-*/aos-eca-*; do [ -S "$s" ] && tmux -S "$s" kill-server 2>/dev/null; done
  rm -rf "$T"
}
trap cleanup EXIT
for c in claude codex pi agy; do cp "$HERE/line-stub.py" "$W/stub/$c"; chmod +x "$W/stub/$c"; done
export PATH="$W/stub:$PATH" TMUX_TMPDIR="$T" CLAUDE_CONFIG_DIR="$W/conf"
unset TMUX TMPDIR
LLM=$H/lib/agent/eca/eca-llm
REQ='{"round":[{"text":"hi"}]}'

chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq -- "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | tail -n 8 | cut -c1-400 | sed 's/^/  | /'; fi
}
nohas() {   # nohas NAME REGEX GOT: GOT must not match
  if printf '%s\n' "$3" | grep -Eq -- "$2"; then fail=$((fail+1)); echo "FAIL $1"; printf '  must not match /%s/\n  got: %s\n' "$2" "$3" | cut -c1-400 | sed 's/^/  | /'
  else pass=$((pass+1)); echo "PASS $1"; fi
}
got=$(python3 "$HERE/line-unit.py" "$H" "$W/unit" 2>&1 </dev/null); chk unit '^ok [0-9]+$' "$got"
out=$(aos-boot "$R" 2>&1) || { echo "FAIL boot"; echo "$out" | sed 's/^/  | /'; echo "$NAME: 0 pass, 1 fail"; exit 1; }
R=$(realpath "$R")
mk() {   # mk NAME: a fresh eca; sets P
  local got i
  got=$(aos req "$R" kernel exec --name "$1" --log log --cwd "$W/work" "$H/src/eca-claude" 2>&1) || { echo "FAIL exec-$1: $got"; fail=$((fail+1)); }
  P=$R/kernel/procs/$1
  for i in $(seq 100); do aos req "$P" agent status >/dev/null 2>&1 && break; sleep 0.1; done
}
A() { aos req "$P" agent "$@" </dev/null 2>&1; }
ECA() { aos req "$P" eca "$@" </dev/null 2>&1; }
line() { A llm set "$H/lib/agent/eca/eca-llm" "$@"; }
log() { cat "$P/log"; }
llm() { echo "$REQ" | AOS_AGENT_SELF="$P" "$LLM" "$@" 2>&1; }      # one direct llm call for the agent at P
reset() { rm -f "$W"/starts/*; }
nstarts() { ls "$W/starts" | grep -c json; }
st() {   # st EXPR [CLI [KIND]]: python EXPR over s, the newest start (of CLI, of KIND); "none" with none
  python3 - "$W/starts" "$1" "${2-}" "${3-}" <<'PY'
import glob, json, sys
d, expr, cli, kind = sys.argv[1:]
all_ = [json.load(open(p)) for p in sorted(glob.glob(d + '/*.json'))]
got = [s for s in all_ if (not cli or s['cli'] == cli) and (not kind or s['kind'] == kind)]
print('none' if not got else eval(expr, {'s': got[-1]}))
PY
}
mode() { mkdir -p "$P/eca/guard"; echo "$1" > "$P/eca/guard/mode"; }
waitfor() { local n=$(($1*10)); shift; for i in $(seq "$n"); do "$@" >/dev/null 2>&1 && return 0; sleep 0.1; done; return 1; }
failed() { A status | grep -q 'llm failed'; }
opened() {   # opened NAME: eca open, then the screen's stub has started
  reset; OUT=$(ECA open); chk "$1-open" 'aos-eca-' "$OUT"; waitfor 10 sh -c "grep -l '\"kind\": \"screen\"' '$W'/starts/*.json"
}
closed() { ECA close >/dev/null; }

# ---- --env off screen and in the screen ----
mk env
reset; o=$(llm claude --env T_A=1 --env=T_B=two --env T_A=3 --env 'T_C=~/x' --env 'T_D=$T_A'); chk env-claude-ok '"stub ok"' "$o"
chk env-claude-values "^3 two ~/x$" "$(st "' '.join(s['env'].get(k, '-') for k in ('T_A','T_B','T_C'))" claude)"
nohas env-claude-not-flags "'--env'" "$(st "s['argv']" claude)"
chk env-tilde-warn 'warning: --env T_C T_D: a value starting with "~/" or "\$" is not expanded' "$(log)"
for c in codex pi agy; do
  reset; o=$(llm $c --env T_A=$c); chk env-$c-ok 'stub ok|"text"' "$o"
  chk env-$c-value "^$c\$" "$(st "s['env'].get('T_A', '-')" $c)"
  nohas env-$c-not-flags "'--env'" "$(st "s['argv']" $c)"
done
line claude --env T_A=scr --env "HOME=$W/home2" --env 'T_S=x;'
opened env-screen
chk env-screen-value "^scr $W/home2\$" "$(st "s['env'].get('T_A', '-') + ' ' + s['env'].get('HOME', '-')" claude screen)"
chk env-screen-a2a 'crossSessionInbound.*accept' "$(st "s['settings']" claude screen)"
chk env-screen-carried 'teammateMode' "$(st "s['settings']" claude screen)"
chk env-screen-semicolon '^x;$' "$(st "s['env'].get('T_S', '-')" claude screen)"
nohas env-screen-not-flags "'--env'" "$(st "s['argv']" claude screen)"
peek=$(ECA peek status)
chk peek-env '^env: HOME T_A T_S$' "$peek"
nohas peek-env-no-value 'scr|home2' "$(echo "$peek" | grep '^env:')"
closed

# ---- TMPDIR: a folder of each eca's own ("The CLI's temp folder" in aos-spec/agent/eca/impl/line) ----
tmpdir() { st "s['env'].get('TMPDIR', '-')" "$@"; }
own() { echo "/tmp/aos-eca-$(printf %s "$1" | sha1sum | cut -c1-10)"; }
mk tmp2; TB=$(own "$P"); mk tmp1; TA=$(own "$P"); P1=$P
for c in claude codex pi agy; do reset; llm $c >/dev/null; chk "tmp-$c" "^$TA\$" "$(tmpdir $c)"; done
chk tmp-mode '^700 directory$' "$(stat -c '%a %F' "$TA")"
echo keep > "$TA/ed.py"
line claude; opened tmp-screen; chk tmp-screen "^$TA\$" "$(tmpdir claude screen)"; closed
chk tmp-kept '^keep$' "$(cat "$TA/ed.py")"
reset; AOS_AGENT_SELF=$R/kernel/procs/tmp2 "$LLM" claude <<<"$REQ" >/dev/null; chk tmp-other "^$TB\$" "$(tmpdir claude)"
chk tmp-two-folders '^1$' "$([ "$TA" != "$TB" ] && [ -d "$TB" ] && [ ! -e "$TB/ed.py" ] && echo 1)"
reset; llm claude --env TMPDIR=/tmp/theirs >/dev/null; chk tmp-line-wins '^/tmp/theirs$' "$(tmpdir claude)"
reset; TMPDIR=$W llm claude >/dev/null; chk tmp-env-wins "^$W\$" "$(tmpdir claude)"
reset; TMPDIR=$TB llm claude >/dev/null; chk tmp-env-of-another-eca "^$TA\$" "$(tmpdir claude)"
aos req "$R" kernel exec --name tmp3 --env "TMPDIR=$W" --log log --cwd "$W/work" "$H/src/eca-claude" >/dev/null 2>&1; P=$R/kernel/procs/tmp3
waitfor 10 aos req "$P" agent status
line claude; opened tmp-proc; chk tmp-proc-env-wins "^$W\$" "$(tmpdir claude screen)"; closed
P=$P1; rm -rf "$TB"; ln -s "$W" "$TB"; P=$R/kernel/procs/tmp2
reset; llm claude >/dev/null; chk tmp-link-refused '^/tmp$' "$(tmpdir claude)"
chk tmp-link-warns 'warning: no temp folder of its own for the CLI .*is not a folder of this account' "$(log)"
rm -f "$TB"; reset; llm claude >/dev/null
aos req "$R" kernel kill tmp2 >/dev/null; aos req "$R" kernel kill tmp1 >/dev/null
chk tmp-stop-empty-gone '^gone$' "$([ -e "$TB" ] || echo gone)"
chk tmp-stop-full-stays '^keep$' "$(cat "$TA/ed.py")"

# ---- a changed --env starts a new CLI ----
mk stay
line claude --env T_A=one
reset; chk stay-first '^stub ok$' "$(A ask -t 20 'BG go')"
chk stay-second '^stub ok$' "$(A ask -t 20 again)"
chk stay-same-cli '^1$' "$(nstarts)"
line claude --env T_A=two
chk stay-third '^stub ok$' "$(A ask -t 20 more)"
chk stay-new-cli '^2 two$' "$(nstarts) $(st "s['env'].get('T_A', '-')" claude)"
chk stay-why 'started differently \(env\)' "$(log)"

# ---- names and values eca-llm refuses ----
mk bad
line claude
for w in PATH=/x LD_PRELOAD=sekret.so DYLD_X=1 SHELL=sekret BASH_ENV=sekret NODE_OPTIONS=sekret PYTHONPATH=sekret AOS_X=sekret \
         CLAUDE_CODE_SESSION_ID=sekret CLAUDE_CODE_DISABLE_CRON=sekret CLAUDE_CODE_PLUGIN_DIRS=sekret 1BAD=sekret sekretword; do
  reset; o=$(llm claude --env "$w"); rc=$?; n=${w%%=*}
  chk "refused-$n" '^2 0 error: eca-llm: --env' "$rc $(nstarts) $o"
  nohas "refused-$n-no-value" 'sekret' "$o"
done
chk refused-way 'kernel exec --env' "$(llm claude --env PATH=/x)"
reset; o=$(llm claude --env 'T_A=***'); rc=$?; chk refused-stars '^2 0 .*"\*\*\*" is what' "$rc $(nstarts) $o"
line claude --env PATH=/x
o=$(ECA open); rc=$?; chk refused-open '^1 error: eca open: --env may not set PATH.*nothing opened' "$rc $o"
chk refused-open-none 'screen: closed' "$(ECA peek status)"
closed

# ---- agent llm hides the values ----
mk mask
line claude --a2a-wait 5 --env T_KEY=sekret1 --env=T_TWO=sekret2 --model m
got=$(A llm)
chk mask-shown -- '--a2a-wait 5 --env T_KEY=\*\*\* --env=T_TWO=\*\*\* --model m$' "$got"
nohas mask-no-value sekret "$got"
line claude --env PATH=sekret3
nohas mask-bad-line sekret "$(A llm) $(ECA peek status)"
broken() {   # broken NAME WHY ARGS...: a line written wrong with a value "sekret" in it: open refuses with WHY, and the value shows nowhere
  local name=$1 why=$2 o; shift 2
  line claude "$@"
  o=$(ECA open); chk "broken-$name" "eca open: $why.*nothing opened" "$o"
  nohas "broken-$name-no-value" sekret "$o $(A llm) $(ECA peek status) $(llm claude "$@") $(log)"
}
broken env-twice '--env wants NAME=VALUE' --env --env T_K=sekret
broken env-space '--env wants NAME=VALUE' --env T_K sekret
broken kernel '--eca-kernel wants' --eca-kernel --env=T_K=sekret
broken merge '--merge-settings wants' --merge-settings --env=T_K=sekret
broken wait '--a2a-wait wants' --a2a-wait --env=T_K=sekret
line claude --model m --env T_K=after
chk mask-only-own -- '--model m --env T_K=\*\*\*$' "$(A llm)"
line claude --model m --env T_K=sekret4 --env=T_J=sekret5
chk mask-peek-cli '^cli: claude --model m --env T_K=\*\*\* --env=T_J=\*\*\*$' "$(ECA peek status)"
# one of eca-llm's own flags behind a flag of the CLI: refused with a sentence, nothing started; codex's own --env <ENV_ID> goes to codex
o=$(ECA open); rc=$?; chk misplaced-open "^1 error: eca open: --env is eca-llm's own flag.*right after \"claude\".*nothing opened" "$rc $o"; ECA close >/dev/null
for w in '--env T_K=sekret' --env=T_K=sekret --no-a2a '--eca-kernel /x' '--a2a-wait 5' --fresh; do
  reset; o=$(llm claude --model m $w); rc=$?; f=${w%%[ =]*}
  chk "misplaced${w%% *}" "^2 0 error: eca-llm: $f is eca-llm's own flag" "$rc $(nstarts) $o"; nohas "misplaced-value${w%% *}" sekret "$o"
done
for c in codex pi agy; do reset; o=$(llm $c --model m --env T_K=sekret); rc=$?; chk "misplaced-$c" '^2 0 error: eca-llm: --env is' "$rc $(nstarts) $o"; done
reset; o=$(llm codex --cloud --env abc); chk env-codex-own 'stub ok' "$o"; chk env-codex-own-argv "'--cloud', '--env', 'abc'" "$(st "s['argv']" codex)"
reset; o=$(llm claude --model m -- --env T_K=x); chk after-dashes '"stub ok"' "$o"
chk help-tty-key 'tty \[<rows> <cols> <TERM> \[<key>\]\]' "$(ECA help)"

# ---- CLAUDE_CONFIG_DIR of the line is where the conversation is looked for ----
mk conf
line claude --env "CLAUDE_CONFIG_DIR=$W/conf2"
mkdir -p "$P/eca"
printf '{"cli": "claude", "session": "old-id"}\n' > "$P/eca/session.json"
: > "$W/conf2/projects/p/old-id.jsonl"
opened conf
chk conf-resume "'--resume', 'old-id'" "$(st "s['argv']" claude screen)"
closed
gate=$(python3 -c 'import sys; sys.path.insert(0, sys.argv[1] + "/lib/base"); import aos_path, mailgatefree; print(mailgatefree.conversation(sys.argv[2]))' "$H" "$P" 2>&1)
chk conf-mail-gate "^$W/conf2/projects/p/old-id.jsonl\$" "$gate"
line claude --env "CLAUDE_CONFIG_DIR=$W/conf2" --eca-kernel '$AOS_KERNEL/x'
gate=$(python3 -c 'import sys; sys.path.insert(0, sys.argv[1] + "/lib/base"); import aos_path, mailgatefree; print(mailgatefree.conversation(sys.argv[2]))' "$H" "$P" 2>&1)
chk conf-mail-gate-unreplaced "^$W/conf2/projects/p/old-id.jsonl\$" "$gate"

# ---- --merge-settings ----
THEIRS=$W/theirs.json
cat > "$THEIRS" <<'JSON'
{"permissions": {"allow": ["Read(/tmp/theirs/**)"]}, "autoMemoryEnabled": true,
 "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "true theirs-hook"}]}],
           "Stop": [{"hooks": [{"type": "command", "command": "true theirs-stop"}]}]}}
JSON
mk merge
reset; o=$(llm claude --claude-carried --merge-settings "$THEIRS"); chk merge-ok '"stub ok"' "$o"
chk merge-permissions 'theirs/\*\*' "$(st "s['settings'].get('permissions')" claude)"
chk merge-both-hooks '^True True$' "$(st "'%s %s' % ('theirs-stop' in str(s['settings']['hooks']['Stop']), 'ecaclaudehook' in str(s['settings']['hooks']['Stop']))" claude)"
chk merge-ours-first 'ecaclaudehook' "$(st "s['settings']['hooks']['Stop'][0]" claude)"
chk merge-ours-wins '^False$' "$(st "s['settings']['autoMemoryEnabled']" claude)"
chk merge-ours-warn 'warning: --merge-settings: .*win over.*autoMemoryEnabled' "$(log)"
line claude --merge-settings="$THEIRS"
opened merge-screen
chk merge-screen 'theirs/\*\*.*' "$(st "s['settings'].get('permissions')" claude screen)"
chk merge-screen-hooks 'theirs-hook' "$(st "s['settings']['hooks']" claude screen)"
closed
mk plain
line claude --merge-settings "$THEIRS"
A ext ls >/dev/null; ECA ext rm claude >/dev/null
reset; chk merge-plain-ask '^stub ok$' "$(A ask -t 20 hi)"
chk merge-plain-own-file "^$THEIRS\$" "$(st "s['settings_path']" claude)"

refuse() {   # refuse NAME WANT ARGS...: the call fails with WANT, no CLI started
  local name=$1 want=$2 o rc; shift 2; reset; o=$(llm claude --claude-carried "$@"); rc=$?
  chk "$name" "$want" "$rc $(nstarts) $o"
}
echo '{"disableAllHooks": true}' > "$W/off.json"; echo 'not json' > "$W/bad.json"; echo '{"hooks": {"Stop": 1}}' > "$W/badhooks.json"
echo '{"env": {"PATH": "sekret"}}' > "$W/badenv.json"
python3 -c 'print("{\"zzz\": " + "[" * 300 + "]" * 300 + "}")' > "$W/deep.json"
refuse merge-disable-hooks '^1 0 .*disableAllHooks.*not started' --merge-settings "$W/off.json"
refuse merge-bad-file '^1 0 .*as JSON.*not started' --merge-settings "$W/bad.json"
refuse merge-deep '^1 0 .*as JSON .nested more than 100 deep.*not started' --merge-settings "$W/deep.json"
refuse merge-no-file '^1 0 .*cannot read it.*not started' --merge-settings "$W/nothing.json"
refuse merge-bad-hooks '^1 0 .*hooks\..Stop. is not.*not started' --merge-settings "$W/badhooks.json"
refuse merge-env-name '^1 0 .*may not set .PATH..*not started' --merge-settings "$W/badenv.json"
nohas merge-env-no-value sekret "$(llm claude --merge-settings "$W/badenv.json")"
echo '{"model": 5}' > "$W/badtype.json"; echo '{"statusLine": {}}' > "$W/unknown.json"
refuse merge-bad-type '^1 0 .*its model is not a non-empty string.*not started' --merge-settings "$W/badtype.json"
reset; o=$(llm claude --claude-carried --merge-settings "$W/unknown.json"); chk merge-unknown-off '"stub ok"' "$o"
chk merge-unknown-warn "warning: --merge-settings: 'statusLine': not checked by aos" "$(log)"
python3 - "$W" <<'PY'
import json, sys
def put(name, doc):
    with open(f'{sys.argv[1]}/{name}.json', 'w') as fh:
        json.dump(doc, fh)
hook = {'type': 'command', 'command': 'true'}
put('hookkey', {'hooks': {'Stop': [{'hooks': [dict(hook, **{'async': 'yes'})]}]}})
put('bigtimeout', {'hooks': {'Stop': [{'hooks': [dict(hook, timeout=10 ** 400)]}]}})
put('bigdays', {'cleanupPeriodDays': 10 ** 400})
put('automode', {'permissions': {'defaultMode': 'auto'}})
PY
refuse merge-big-timeout '^1 0 .*hooks\[0\]\.timeout is not a number over 0.*not started' --merge-settings "$W/bigtimeout.json"
refuse merge-big-days '^1 0 .*cleanupPeriodDays is not a whole number.*not started' --merge-settings "$W/bigdays.json"
reset; o=$(llm claude --claude-carried --merge-settings "$W/hookkey.json"); chk merge-hook-key-off '"stub ok"' "$o"
chk merge-hook-key-warn "warning: --merge-settings: hooks\.'Stop'\[0\]\.hooks\[0\]\.'async': not checked by aos" "$(log)"
reset; o=$(llm claude --claude-carried --merge-settings "$W/automode.json"); chk merge-mode-auto-off '"stub ok"' "$o"
chk merge-mode-auto-warn "warning: --merge-settings: permissions\.defaultMode 'auto': not checked by aos" "$(log)"
refuse merge-both-flags '^2 0 .*use one of them' --merge-settings "$THEIRS" --settings "$THEIRS"
refuse merge-relative '^2 0 .*absolute path' --merge-settings theirs.json
reset; o=$(llm codex --merge-settings "$THEIRS"); rc=$?; chk merge-not-claude '^2 0 .*only for claude' "$rc $(nstarts) $o"
mk openbad
line claude --merge-settings "$W/off.json"
o=$(ECA open); rc=$?; chk merge-open-refused '^1 .*disableAllHooks.*nothing opened' "$rc $o"
chk merge-open-nothing '^none$' "$(ls "$P"/eca/session.json "$P"/eca/a2a/settings.json 2>/dev/null || echo none)"
mk own
reset; o=$(llm claude --claude-carried --settings "$THEIRS"); chk own-ok '"stub ok"' "$o"
chk own-as-before "^$THEIRS\$" "$(st "s['settings_path']" claude)"
chk own-warn 'has its own --settings' "$(log)"

# ---- the guard at a start that cannot take it ----
mk guard
mode block
for c in codex pi agy; do
  reset; o=$(llm $c); rc=$?
  chk "block-$c" "^1 0 .*$c has no hook before a tool step.*not started: run Claude Code, or set the mode" "$rc $(nstarts) $o"
done
reset; o=$(echo '{"history":[{"role":"user","text":"sum"}]}' | AOS_AGENT_SELF="$P" "$LLM" codex 2>&1); rc=$?
chk block-compact-call '^1 0 .*no hook before' "$rc $(nstarts) $o"
chk block-no-session '^none$' "$([ -e "$P/eca/session.json" ] && echo there || echo none)"
line codex
o=$(ECA open); rc=$?; chk block-open '^1 error: eca open: codex has no hook before.*nothing opened' "$rc $o"
reset; A say hi >/dev/null; waitfor 15 failed
chk block-status 'llm failed: .*codex has no hook before' "$(A status)"
mk glog
mode log
for c in codex pi; do
  reset; o=$(llm $c); chk "log-$c-runs" 'stub ok' "$o"
  chk "log-$c-warns" "warning: $c has no hook before a tool step.*without the guard" "$(log)"
done
mk goff
mode off
reset; o=$(llm codex); chk off-runs 'stub ok' "$o"
nohas off-no-warn 'no hook before' "$(log)"
mk genv
mode block
reset; o=$(llm claude --env T_A=sekret --env T_B=x); rc=$?
chk block-env '^1 0 .*--env T_A T_B.*not started: give them to the whole proc with kernel exec --env' "$rc $(nstarts) $o"
nohas block-env-no-value sekret "$o"
line claude --env T_A=sekret
o=$(ECA open); rc=$?; chk block-env-open '^1 error: eca open: .*--env T_A.*nothing opened' "$rc $o"
reset; o=$(llm claude --claude-carried --merge-settings "$THEIRS"); chk block-merge-runs '"stub ok"' "$o"
chk block-merge-guard '^True True$' "$(st "'%s %s' % ('eca-guard-hook' in str(s['settings']['hooks']['PreToolUse']), 'theirs-hook' in str(s['settings']['hooks']['PreToolUse']))" claude)"
reset; o=$(llm claude --merge-settings "$THEIRS"); chk block-merge-guard-only '^True True$' "$(st "'%s %s' % ('eca-guard-hook' in str(s['settings']), 'theirs-hook' in str(s['settings']))" claude)"
refuse block-merge-unknown "^1 0 .*'statusLine': aos does not know its type.*not started" --merge-settings "$W/unknown.json"
refuse block-merge-hook-key "^1 0 .*hooks\[0\]\.'async': aos does not know its type.*not started" --merge-settings "$W/hookkey.json"
refuse block-merge-mode-auto "^1 0 .*permissions\.defaultMode 'auto': aos does not know its type.*not started" --merge-settings "$W/automode.json"
echo '{"env": {"T_Z": "sekret"}}' > "$W/env.json"
refuse block-merge-env '^1 0 .*"env" sets .T_Z..*not started' --merge-settings "$W/env.json"
line claude --merge-settings "$THEIRS"
opened block-merge
chk block-peek '^guard: block$' "$(ECA peek status)"
chk block-peek-settings "^settings: $THEIRS, merged under aos's own\$" "$(ECA peek status)"
closed
mode log
reset; o=$(llm claude --env T_A=1); chk log-env-runs '"stub ok"' "$o"
chk log-env-guard 'eca-guard-hook' "$(st "s['settings']" claude)"
mk gpeek
mode block
line codex
chk peek-noguard-cli '^guard: block; not attached: codex has no hook before' "$(ECA peek status)"
line claude --settings "$THEIRS"
chk peek-noguard-own "^guard: block; not attached: the CLI's flags have their own --settings\$" "$(ECA peek status)"
line claude --env T_A=sekret
chk peek-noguard-env '^guard: block; not attached: the llm line gives the CLI env of its own \(--env T_A\)' "$(ECA peek status)"
mk early      # a refusal of open comes before --wait: the running round is not waited for
line claude
reset; A say SLOW >/dev/null; waitfor 10 sh -c "grep -l '\"cli\": \"claude\"' '$W'/starts/*.json"
mode block
line claude --env T_A=x
t0=$SECONDS; o=$(ECA open --wait 40); rc=$?; chk open-before-wait '^1 [0-9] error: eca open: .*--env T_A.*nothing opened' "$rc $((SECONDS - t0 > 9 ? 99 : SECONDS - t0)) $o"
A ctl cancel >/dev/null
mk forked      # a forked agent: its first round, which gives the recap, runs: open says that, not that the recap is owed
line claude
mkdir -p "$P/eca"; echo 'you were forked' > "$P/eca/fork-recap.txt"
o=$(ECA open); rc=$?; chk open-recap-idle '^1 error: eca open: .*its recap has not been given.*nothing opened' "$rc $o"
reset; A say SLOW >/dev/null; waitfor 10 sh -c "grep -l '\"cli\": \"claude\"' '$W'/starts/*.json"
o=$(ECA open); rc=$?; chk open-recap-round '^1 .*a round is running without the screen.*Nothing opened' "$rc $o"
nohas open-recap-round-only 'recap' "$o"
A ctl cancel >/dev/null
mk gself
mode block
line codex
A ext rm llm-self >/dev/null
reset; A say hi >/dev/null; waitfor 15 failed
chk selfless-codex 'llm failed: .*codex has no hook before' "$(A status)"
chk selfless-codex-none '^0$' "$(nstarts)"
finish
