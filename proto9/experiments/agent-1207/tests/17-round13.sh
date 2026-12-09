# tests/17-round13.sh: run.sh section 17 (round 13: the llm kernel, llm-kernel.md 0.2.0, since round 14 0.3.0, ./llm-kernel; the user area, user.md 0.2.0, ./user-brain and ./aos-user); sourced by run.sh in order, it goes on from the state the sections before it left (the kernel $K, newagent, the test .sock servers). Every wait polls a condition (the machine is often loaded). Not a script of its own.
echo; echo "# 17. round 13: the llm kernel (llm kernel 0.2.0) and the user area (user area 0.2.0)"

# --- the llm kernel L: a source folder whose .exec is ./llm-kernel and whose llm/conf.json lists the models ---
req() { printf '{"system": "", "history": [{"role": "user", "text": "%s"}], "tools": [], "round": [{"id": "m1", "text": "%s"}]}' "$1" "$1"; }
K17F=sk-fast-R13-9q8w7e; K17O=sk-oai-R13-1a2b3c; K17E=sk-echo-R13-x1y2z3
mkdir -p "$W/keys" "$W/oai17"; chmod 700 "$W/keys"
( umask 077; echo "$K17F" > "$W/keys/fast.key"; echo "$K17O" > "$W/keys/oai.key"; echo "$K17E" > "$W/keys/echo.key" )
echo "sk-open-R13" > "$W/keys/open.key"; chmod 644 "$W/keys/open.key"
cat > "$W/keyecho" <<EOF
#!/bin/sh
# keyecho: an llm for section 17 (run by the llm kernel): "leak" prints the key it got and fails; "many" prints 30 lines and exits 7; else it says whether LLM_API_KEY is its key (llm kernel rule 9)
in=\$(cat)
case "\$in" in
  *leak*) echo "upstream said: bad key \$LLM_API_KEY"; exit 1;;
  *many*) for i in \$(seq 30); do echo "line \$i"; done; exit 7;;
esac
if [ "\$LLM_API_KEY" = "$K17E" ]; then k=yes; else k=no; fi
printf '{"text": "my key came in my env: %s"}\n' "\$k"
EOF
chmod +x "$W/keyecho"
python3 -I "$W/fakeoai.py" "$W/oai17" > "$W/fakeoai17.log" 2>&1 & FO17=$!; BG+=("$FO17")
waitfor '[ -s "$W/oai17/oai.port" ]' 200 || echo "fakeoai (17) did not come up"
OAI17=http://127.0.0.1:$(cat "$W/oai17/oai.port")/v1/chat/completions
LS=$W/lk; mkdir -p "$LS/llm"; ln -s "$ME/llm-kernel" "$LS/.exec"
cat > "$LS/llm/conf.json" <<EOF
{"limit": 2,
 "models": [
  {"name": "fast", "about": "the fake model (quick)", "llm": ["$ME/fake-llm"], "key_file": "$W/keys/fast.key", "efforts": ["low", "medium", "high"]},
  {"name": "small", "about": "the fake model, temperature only", "llm": ["$ME/fake-llm"], "flags": ["temperature"]},
  {"name": "keyed", "about": "a model that shows its key", "llm": ["$W/keyecho"], "key_file": "$W/keys/echo.key", "flags": []},
  {"name": "web", "about": "an OpenAI-style upstream L asks itself", "openai": {"url": "$OAI17", "model": "upstream-real-name-7"}, "key_file": "$W/keys/oai.key", "flags": ["temperature", "max_tokens"]},
  {"name": "sock", "about": "an llm over .sock", "llm": ["$W/sk/llm-ok.sock"], "key_file": "$W/keys/fast.key", "flags": []},
  {"name": "gone", "about": "an llm that is not there", "llm": ["$W/no-such-llm"], "flags": []},
  {"name": "openkey", "about": "its key file is 644", "llm": ["$ME/fake-llm"], "key_file": "$W/keys/open.key"}
 ],
 "presets": [
  {"name": "quick", "model": "fast", "args": ["--temperature", "0.2", "--effort", "high"]},
  {"name": "smallp", "model": "small", "args": ["--temperature", "0.5"]},
  {"name": "-x", "model": "fast", "args": []}
 ]}
EOF
x "$C" "$K" kernel exec "$LS"; L17=$K/kernel/procs/$(printf '%s\n' "$OUT" | tail -1)
t "17.1 llm kernel 定位: L is a proc -- kernel exec <a source folder whose .exec is llm-kernel> -> 0" 0 '^lk$'
waitfor '[ -S "$L17/.sock" ]' 200      # kernel exec does not wait for the .sock
LPID=$(procof "$L17")
xt "17.1 ... L state: running (the proc's state; llm kernel 0.3.0 定位: idle / busy are the llm domain's own now)" 0 '^running$' "$C" "$L17" state
xt "17.1 ... L llm status: the first line is idle (nothing sent or waiting; llm kernel 0.3.0 定位)" 0 '^idle$' "$C" "$L17" llm status
c "17.1 ... the readable file L/llm/status is the same, and L llm state (= llm status) too" bash -c '[ "$(cat "$0/llm/status")" = idle ] && [ "$("$1" "$0" llm state)" = idle ]' "$L17" "$C"
xt "17.1 ... L log: <time> llm: up ... (proc rules 11, 14)" 0 "^$TS llm: up: $L17 " "$C" "$L17" log
c "17.1 ... a model whose key file is open to others is left out, a preset named -x too (both said in L/log)" bash -c 'grep -q "llm: model .openkey. left out: its key file .* is open to others" "$0/log" && grep -q "llm: preset .-x. left out" "$0/log"' "$L17"      # 規範沒寫，原型取的（洞 134）
xt "17.1 ... layout-check: L's top holds .sock state log llm/ only (base spec 0.2.0 call rule 9)" 0 '^ok$' "$ME/layout-check" "$L17"
c "17.1 ... (its top: .sock llm log state)" bash -c '[ "$(ls -A "$0" | tr "\n" " ")" = ".sock llm log state " ]' "$L17"
xt "17.1 ... L/llm <sub> is the same call (L/llm/.sock; base spec call rule 4)" 0 '^running 0/2 waiting 0$' "$C" "$L17/llm" queue
xt "17.1 ... a call L does not know -> 2, nothing done (proc rule 6)" 2 'unknown call' "$C" "$L17" agent status
xt "17.1 ... llm with no command -> 2, the first line 'llm kernel <L>: ' (llm kernel rule 5)" 2 "^llm kernel $L17: no command" "$C" "$L17" llm
xt "17.2 llm kernel 第1條: llm models: one a line, name TAB a sentence (no default model; the upstream's real name not shown)" 0 "^fast${TAB}the fake model \\(quick\\)$" "$C" "$L17" llm models
c "17.2 ... 6 models (openkey left out), in the order of the list; upstream-real-name-7 not in it" bash -c '[ "$(printf "%s\n" "$0" | cut -f1 | tr "\n" " ")" = "fast small keyed web sock gone " ] && ! printf "%s" "$0" | grep -q upstream-real' "$OUT"
c "17.2 ... the readable file L/llm/models is the same" bash -c '[ "$("$0" "$1/llm/models")" = "$2" ]' "$C" "$L17" "$OUT"
xt "17.3 llm kernel 第2條: llm presets: preset TAB model TAB its flags as argv" 0 "^quick${TAB}fast${TAB}--temperature 0\\.2 --effort high$" "$C" "$L17" llm presets
c "17.3 ... smallp too, -x not (a preset name does not start with -); L/llm/presets is the same" bash -c 'printf "%s\n" "$0" | grep -qx "smallp${1}small${1}--temperature 0.5" && [ "$(printf "%s\n" "$0" | wc -l)" = 2 ] && [ "$("$2" "$3/llm/presets")" = "$0" ]' "$OUT" "$TAB" "$C" "$L17"

# --- llm call (rule 3) ---
IN=$(req 'show args') xt "17.4 llm kernel 第3條: llm call <preset>: the model gets the preset's flags" 0 '^\{"text": "args=--temperature 0\.2 --effort high"' "$C" "$L17" llm call quick --from tester
c "17.4 ... the reply is the model's {\"text\", \"usage\"} (llm介面第4條; llm kernel 第11條 usage passed on)" python3 -c 'import json,sys; d=json.loads(sys.argv[1]); assert set(d) == {"text", "usage"} and d["usage"]["in"] > 0, d' "$OUT"
IN=$(req 'show args') xt "17.4 ... flags after the preset win over its values" 0 'args=--temperature 0\.7 --effort high' "$C" "$L17" llm call quick --temperature 0.7
IN=$(req 'show args') xt "17.4 ... --model swaps the preset's model, its other flags still go (smallp --model fast)" 0 'args=--temperature 0\.5"' "$C" "$L17" llm call smallp --model fast
IN=$(req 'show args') xt "17.4 ... no preset: --model <name> [flags]; --top-p, --top-k, --max-tokens, --effort=... too" 0 'args=--top-p 0\.9 --top-k 5 --max-tokens 64 --effort low"' "$C" "$L17" llm call --model fast --top-p 0.9 --top-k 5 --max-tokens 64 --effort=low
IN=$(req 'show round') xt "17.4 ... keys of stdin L does not know (round) go on as they are" 0 'round=\[\{\\"id\\": \\"m1\\"' "$C" "$L17" llm call --model fast
IN=$(req hi) xt "17.4 ... no preset and no --model -> 2 (there is no default model)" 2 "^llm kernel $L17: give a preset or --model" "$C" "$L17" llm call
IN=$(req hi) xt "17.4 ... an unknown preset -> 2: 'unknown preset \"x\"; presets: quick, smallp' (llm kernel 第5條's example)" 2 "^llm kernel $L17: unknown preset \"x\"; presets: quick, smallp$" "$C" "$L17" llm call x
IN=$(req hi) xt "17.4 ... a model not in the list -> 2 (openkey was left out)" 2 'unknown model "openkey"' "$C" "$L17" llm call --model openkey
IN=$(req hi) xt "17.4 ... a flag L does not know -> 2 (not dropped quietly)" 2 'unknown flag "--seed"' "$C" "$L17" llm call --model fast --seed 3
IN=$(req hi) xt "17.4 ... a flag that model does not take -> 2 (small takes --temperature only)" 2 'model "small" does not take --top-p' "$C" "$L17" llm call --model small --top-p 0.5
IN=$(req hi) xt "17.4 ... preset + flags as the model sees them: quick --model small -> 2 (quick's --effort)" 2 'model "small" does not take --effort' "$C" "$L17" llm call quick --model small
IN=$(req hi) xt "17.4 ... an --effort that model does not take -> 2 (fast: low, medium, high)" 2 'takes --effort low\|medium\|high, not "max"' "$C" "$L17" llm call --model fast --effort max
IN=$(req hi) xt "17.4 ... --temperature not a number -> 2" 2 '--temperature takes a number' "$C" "$L17" llm call --model fast --temperature warm
IN=$(req hi) xt "17.4 ... --from over 256 characters -> 2" 2 '--from is a name of 1 to 256' "$C" "$L17" llm call --model fast --from "$(printf 'a%.0s' $(seq 257))"
IN='not json' xt "17.4 ... stdin not JSON -> 2" 2 'stdin is not JSON' "$C" "$L17" llm call --model fast
IN='[1, 2]' xt "17.4 ... stdin JSON but not an object -> 2" 2 'stdin is not a JSON object' "$C" "$L17" llm call --model fast

# --- exit codes (rule 5) ---
IN=$(req llmfail) xt "17.5 llm kernel 第5條: the model failed -> 1: 'model \"fast\" failed (exit 1):' then what it printed" 1 "^llm kernel $L17: model \"fast\" failed \\(exit 1\\):$" "$C" "$L17" llm call --model fast
c "17.5 ... (its line follows)" bash -c 'printf "%s\n" "$0" | sed -n 2p | grep -qx "fake-llm: asked to fail (llmfail)"' "$OUT"
IN=$(req park) xt "17.5 ... the model exits 3 -> 3, passed back as it is (llm介面第5條)" 3 '^fake-llm: taken, no answer yet \(park\)$' "$C" "$L17" llm call --model fast      # 規範沒寫，原型取的（洞 137）
IN=$(req many) xt "17.5 ... another non-0 (7) -> 1, at most 20 lines of what it printed" 1 'model "keyed" failed \(exit 7\):' "$C" "$L17" llm call --model keyed      # 規範沒寫，原型取的（洞 138）
c "17.5 ... (lines 1-20 then a note: 22 lines in all)" bash -c 'printf "%s\n" "$0" | sed -n 21p | grep -qx "line 20" && printf "%s\n" "$0" | tail -1 | grep -q "10 more lines not shown" && [ "$(printf "%s\n" "$0" | wc -l)" = 22 ]' "$OUT"
IN=$(req hi) xt "17.5 ... a model that cannot be called -> 1 (says which)" 1 "^llm kernel $L17: model \"gone\" could not be called" "$C" "$L17" llm call --model gone
IN=$(req hi) xt "17.5 ... a model over .sock (another llm's root) answers" 0 'from the sock llm' "$C" "$L17" llm call --model sock

# --- keys (rules 6-10) ---
: > "$W/l17.outs"
IN=$(req hi) xt "17.6 llm kernel 第9條: a self-executed model gets its key in its env (LLM_API_KEY here)" 0 'my key came in my env: yes' "$C" "$L17" llm call --model keyed; printf '%s\n' "$OUT" >> "$W/l17.outs"      # 規範沒寫，原型取的（洞 136）
IN=$(req leak) xt "17.6 llm kernel 第8條: what a failed model printed comes back with its key as ***" 1 'upstream said: bad key \*\*\*$' "$C" "$L17" llm call --model keyed; printf '%s\n' "$OUT" >> "$W/l17.outs"
IN=$(req 'hello web') xt "17.6 llm kernel 第1條: a model L asks itself (OpenAI chat completions) answers {\"text\"}" 0 '^\{"text": "final: hello web"\}$' "$C" "$L17" llm call --model web --temperature 0.1 --max-tokens 50 --from webber; printf '%s\n' "$OUT" >> "$W/l17.outs"
c "17.6 ... the upstream got the key in its Authorization header only, its real model name, the flags" python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); b=d["body"]; assert d["auth"] == "Bearer " + sys.argv[2] and b["model"] == "upstream-real-name-7" and b["temperature"] == 0.1 and b["max_tokens"] == 50 and sys.argv[2] not in json.dumps(b), d' "$W/oai17/oai.req" "$K17O"
c "17.6 ... llm kernel 第11條: the upstream sent no usage, so the reply has no \"usage\"" bash -c '! printf "%s" "$0" | grep -q usage' "$OUT"
c "17.6 llm kernel 第6條: the key files are outside every root, 0600" bash -c '[ "$(stat -c %a "$0/keys/fast.key")" = 600 -a "$(stat -c %a "$0/keys/oai.key")" = 600 ]' "$W"
c "17.6 llm kernel 第7條: no key in L's argv, state, log, anything under L/llm/, nor in what the calls printed" bash -c 'for k in "$1" "$2" "$3"; do grep -qF -- "$k" "$0/state" "$0/log" "$4" && exit 1; grep -rqF -- "$k" "$0/llm" && exit 1; tr "\0" " " < "/proc/$5/cmdline" | grep -qF -- "$k" && exit 1; done; exit 0' "$L17" "$K17F" "$K17O" "$K17E" "$W/l17.outs" "$LPID"
xt "17.6 ... L has no call that takes or prints a key (llm key -> 2)" 2 'unknown call "llm key"' "$C" "$L17" llm key

# --- the queue (rule 4) ---
"$C" "$L17" llm call --model fast --from qa < <(req 'slow 2') > "$W/q17.a" 2>&1 & QA=$!
waitfor '"$C" "$L17" llm queue | grep -q "^running 1/2 waiting 0$"' 200
"$C" "$L17" llm call --model fast --from qb < <(req 'slow 2') > "$W/q17.b" 2>&1 & QB=$!
waitfor '"$C" "$L17" llm queue | grep -q "^running 2/2 waiting 0$"' 200
"$C" "$L17" llm call --model small --from qc < <(req 'slow 1') > "$W/q17.c" 2>&1 & QC=$!
waitfor '"$C" "$L17" llm queue | grep -q "^running 2/2 waiting 1$"' 200
xt "17.7 llm kernel 第4條: at most 2 sending (limit 2 in conf.json); the third waits: llm queue 'running 2/2 waiting 1'" 0 '^running 2/2 waiting 1$' "$C" "$L17" llm queue
c "17.7 ... then one line each: running TAB seconds TAB model TAB the name it gave, the running first (qa, qb), then qc waiting" bash -c 'printf "%s\n" "$0" | sed -n "2,4p" | cut -f1,3,4 | tr "\n\t" "| " | grep -qx "running fast qa|running fast qb|waiting small qc|" && printf "%s\n" "$0" | sed -n 2p | cut -f2 | grep -qx "[0-9]*"' "$OUT"
xt "17.7 ... llm status busy while some are sent or wait (llm kernel 0.3.0 定位)" 0 '^busy$' "$C" "$L17" llm status
xt "17.7 ... (the proc's state stays running)" 0 '^running$' "$C" "$L17" state
wait $QA $QB $QC
c "17.7 ... all three answered (the third after one of the first two: first come, first sent)" bash -c 'grep -q "echo: slow 2" "$0/q17.a" && grep -q "echo: slow 2" "$0/q17.b" && grep -q "echo: slow 1" "$0/q17.c"' "$W"
waitfor '[ "$(cat "$L17/llm/status")" = idle ]' 100
xt "17.7 ... idle again: queue 'running 0/2 waiting 0'" 0 '^running 0/2 waiting 0$' "$C" "$L17" llm queue
"$C" "$L17" llm call --model fast --from h1 < <(req 'slow 4') > /dev/null 2>&1 & QA=$!
"$C" "$L17" llm call --model fast --from h2 < <(req 'slow 4') > /dev/null 2>&1 & QB=$!
waitfor '"$C" "$L17" llm queue | grep -q "^running 2/2 "' 200
"$C" "$L17" llm call --model fast --from hgone < <(req 'hi') > /dev/null 2>&1 & QC=$!
waitfor '"$C" "$L17" llm queue | grep -q "waiting 1$"' 200
kill -9 $QC; wait $QC 2>/dev/null
c "17.7 ... a waiting caller that hangs up is taken out of the queue" waitfor '"$C" "$L17" llm queue | grep -q "^running 2/2 waiting 0$"' 100
T17=$(date +%s); kill -9 $QA; wait $QA 2>/dev/null
c "17.7 ... a running one whose caller hangs up: the model's side is cut (its ledger line comes long before the 4 s)" waitfor 'grep -q "\"from\": \"h1\".*\"rc\": null" "$L17/llm/ledger/$(date -u +%F)"' 60
c "17.7 ... (both got a ledger line with rc null: llm kernel 第12條 the caller hung up)" bash -c 'grep -q "\"from\": \"hgone\".*\"rc\": null" "$0/llm/ledger/$(date -u +%F)" && [ $(( $(date +%s) - $1 )) -lt 4 ]' "$L17" "$T17"
wait $QB

# --- the ledger and tokens (rules 11-14) ---
LG=$L17/llm/ledger/$(date -u +%F)
N0=$(wc -l < "$LG")
IN=$(req 'usage 100 20') x "$C" "$L17" llm call quick --from acct
IN=$(req 'usage 100 20') x "$C" "$L17" llm call --model fast --from acct
IN=$(req 'nousage') x "$C" "$L17" llm call --model fast --from acct
IN=$(req hi) x "$C" "$L17" llm call --model fast --from acct --seed 1
c "17.8 llm kernel 第12條: one JSON line per call that ended in L/llm/ledger/<UTC date>; a bad call (2) adds none" [ "$(wc -l < "$LG")" = $((N0 + 3)) ]
c "17.8 ... a line: t (UTC), from, preset (or null), model, in, out, sec, rc; no usage: in, out null" python3 -c 'import json,re,sys; L=[json.loads(l) for l in open(sys.argv[1]).read().splitlines()[-3:]]; a,b,c=L; assert list(a) == ["t", "from", "preset", "model", "in", "out", "sec", "rc"] and re.fullmatch(sys.argv[2], a["t"]) and a["from"] == "acct" and a["preset"] == "quick" and a["model"] == "fast" and (a["in"], a["out"], a["rc"]) == (100, 20, 0) and b["preset"] is None and c["in"] is None and c["out"] is None and isinstance(a["sec"], float), L' "$LG" "$TS"      # 規範沒寫，原型取的（洞 141）
c "17.8 ... no conversation in it (the texts said are not there)" bash -c '! grep -q "slow\|hello web\|usage 100" "$0"' "$LG"
c "17.8 ... a call with no --from is written as -" grep -q '"from": "-"' "$LG"
xt "17.8 llm kernel 第13條: llm tokens: model TAB name TAB calls TAB in TAB out; no usage counts as 0" 0 "^fast${TAB}acct${TAB}3${TAB}200${TAB}40$" "$C" "$L17" llm tokens
c "17.8 ... the last line: total TAB - TAB calls TAB in TAB out (the sum of the lines above)" python3 -c 'import sys; R=[l.split("\t") for l in sys.argv[1].splitlines()]; t=R[-1]; assert t[:2] == ["total", "-"] and [int(x) for x in t[2:]] == [sum(int(r[k]) for r in R[:-1]) for k in (2, 3, 4)], R' "$OUT"
echo 'not json at all' >> "$LG"; echo '{"model": 3}' >> "$LG"
xt "17.8 ... lines it cannot read are skipped: '(2 bad lines skipped)' before total" 0 '^\(2 bad lines skipped\)$' "$C" "$L17" llm tokens      # 規範沒寫，原型取的（洞 142）
c "17.8 ... (it is the line just before total)" bash -c 'printf "%s\n" "$0" | tail -2 | head -1 | grep -qx "(2 bad lines skipped)"' "$OUT"
xt "17.8 ... --day <another day>: that day's file (none: total 0)" 0 "^total${TAB}-${TAB}0${TAB}0${TAB}0$" "$C" "$L17" llm tokens --day 2001-01-01
xt "17.8 ... --day not YYYY-MM-DD -> 2" 2 '--day is YYYY-MM-DD' "$C" "$L17" llm tokens --day today

# --- hooks (hook介面; llm kernel rules 15-19) ---
cat > "$W/h/lhook" <<EOF
#!/bin/sh
# lhook: notify hook for the llm kernel: keeps each event JSON (one line) and AOS_HOOK_EVENT in $W/lhook.log
e=\$(cat); printf '%s %s\n' "\$AOS_HOOK_EVENT" "\$e" >> "$W/lhook.log"
EOF
cat > "$W/h/no-mallory" <<'EOF'
#!/bin/sh
# no-mallory: blockable before_call hook: blocks the calls that say --from mallory
if grep -q '"from": "mallory"'; then echo "no calls for mallory"; exit 1; fi
EOF
cat > "$W/h/quota" <<EOF
#!/bin/sh
# quota: blockable before_call hook (llm kernel rule 18): asks L llm tokens how many out tokens the caller's name used today; 40 or more blocks
f=\$(python3 -c 'import json,sys; print(json.load(sys.stdin)["from"])')
used=\$("$C" "$L17" llm tokens | awk -F'\t' -v f="\$f" '\$2 == f {s += \$5} END {print s + 0}')
if [ "\$used" -ge 40 ]; then echo "quota: \$f used \$used tokens today"; exit 1; fi
EOF
printf '#!/bin/sh\n# changer: blockable hook that lets it through printing new args (llm kernel rule 16: not looked at)\ncat >/dev/null; echo '"'"'{"args": {"temperature": 9}}'"'"'\n' > "$W/h/changer"
cp "$W/h/no-mallory" "$W/h/vanish"
chmod +x "$W/h/lhook" "$W/h/no-mallory" "$W/h/quota" "$W/h/changer" "$W/h/vanish"
xt "17.9 hook介面第7條 (L llm hook): no hooks: hook ls prints nothing" 0 '^$' "$C" "$L17" llm hook ls
xt "17.9 llm kernel 第15條: a hook on an event other than before_call -> non-0, the events listed" 1 'the events of the llm kernel are: before_call$' "$C" "$L17" llm hook after_call add "$W/h/lhook"
xt "17.9 hook介面第4條: a relative target -> non-0, use an absolute path" 2 'relative path.*realpath' "$C" "$L17" llm hook before_call add h/lhook
xt "17.9 hook介面第4條: L llm hook before_call add <abs> -> its name" 0 '^lhook$' "$C" "$L17" llm hook before_call add "$W/h/lhook"
xt "17.9 ... -b: a blockable one" 0 '^no-mallory$' "$C" "$L17" llm hook before_call add -b "$W/h/no-mallory"
xt "17.9 ... the same name again -> non-0 (use --name)" 1 'already on before_call' "$C" "$L17" llm hook before_call add -b "$W/h/no-mallory"
xt "17.9 hook介面第6、7條: hook ls 'before_call TAB 2'" 0 "^before_call${TAB}2$" "$C" "$L17" llm hook ls
xt "17.9 ... hook before_call ls: name TAB notify|blockable TAB target" 0 "^no-mallory${TAB}blockable${TAB}$W/h/no-mallory$" "$C" "$L17" llm hook before_call ls
xt "17.9 ... hook ls -a: event TAB name TAB kind TAB target" 0 "^before_call${TAB}lhook${TAB}notify${TAB}$W/h/lhook$" "$C" "$L17" llm hook ls -a
IN=$(req 'show args') xt "17.9 ... a call goes through them" 0 'args=--temperature 0\.7 --effort high' "$C" "$L17" llm call quick --temperature 0.7 --from evuser
c "17.9 llm kernel 第15條: the event JSON: {llm, from, preset, model, args}; args keys without -- and with _ (no model, from); no conversation; AOS_HOOK_EVENT=before_call" waitfor 'python3 -c "import json,sys; l=[x for x in open(sys.argv[1]) if \"evuser\" in x][-1]; ev, j = l.split(\" \", 1); d=json.loads(j); assert ev == \"before_call\" and d == {\"llm\": sys.argv[2], \"from\": \"evuser\", \"preset\": \"quick\", \"model\": \"fast\", \"args\": {\"temperature\": 0.7, \"effort\": \"high\"}}, d" "$W/lhook.log" "$L17" 2>/dev/null' 100
IN=$(req hi) x "$C" "$L17" llm call --model fast --top-k 3 --top-p 0.5 --max-tokens 9
c "17.9 ... no preset: preset null, from -; args {top_k, top_p, max_tokens} with numbers" waitfor 'python3 -c "import json,sys; d=json.loads(open(sys.argv[1]).read().splitlines()[-1].split(\" \", 1)[1]); assert d[\"preset\"] is None and d[\"from\"] == \"-\" and d[\"args\"] == {\"top_k\": 3, \"top_p\": 0.5, \"max_tokens\": 9}, d" "$W/lhook.log" 2>/dev/null' 100
NE=$(wc -l < "$W/lhook.log")
IN=$(req hi) x "$C" "$L17" llm call --model fast --seed 3
sleep 0.3
c "17.9 ... a bad call (2) is answered 2 at once and fires no event" [ "$RC" = 2 -a "$(wc -l < "$W/lhook.log")" = "$NE" ]
N0=$(wc -l < "$LG")
IN=$(req hi) xt "17.10 llm kernel 第17條: a blockable hook blocks -> 5: 'blocked by before_call hook no-mallory: <its reason>'" 5 "^llm kernel $L17: blocked by before_call hook no-mallory: no calls for mallory$" "$C" "$L17" llm call --model fast --from mallory
c "17.10 ... not sent; one ledger line with rc 5, in and out null" bash -c '[ "$(wc -l < "$0")" = $(($1 + 1)) ] && tail -1 "$0" | grep -q "\"from\": \"mallory\", \"preset\": null, \"model\": \"fast\", \"in\": null, \"out\": null, .*\"rc\": 5}"' "$LG" "$N0"
xt "17.10 ... llm kernel 第16條: a blockable hook that exits 0 changes nothing (its stdout is not read)" 0 '^changer$' "$C" "$L17" llm hook before_call add -b "$W/h/changer"
IN=$(req 'show args') xt "17.10 ... (the model still gets --temperature 0.2)" 0 'args=--temperature 0\.2 --effort high' "$C" "$L17" llm call quick
xt "17.10 llm kernel 第18條: a quota hook (it asks L llm tokens itself)" 0 '^quota$' "$C" "$L17" llm hook before_call add -b -t 20 "$W/h/quota"
IN=$(req hi) xt "17.10 ... acct used 40 out tokens today -> blocked, 5" 5 'blocked by before_call hook quota: quota: acct used 40 tokens today' "$C" "$L17" llm call --model fast --from acct
IN=$(req hi) xt "17.10 ... another name goes through (a name is only what the caller says)" 0 'echo: hi' "$C" "$L17" llm call --model fast --from acct2
xt "17.11 hook介面第12條: a blockable hook that cannot be started ..." 0 '^vanish$' "$C" "$L17" llm hook before_call add -b "$W/h/vanish"
rm "$W/h/vanish"
N0=$(wc -l < "$LG")
IN=$(req hi) xt "17.11 llm kernel 第19條: ... its file gone: the call goes through (not blocked)" 0 'echo: hi' "$C" "$L17" llm call --model fast --from vanisher
c "17.11 ... one English warning line in L/log: '<time> llm: before_call hook vanish could not be started (...); let the call through'" grep -qE "^$TS llm: before_call hook vanish could not be started \\($W/h/vanish: no such file\\); let the call through$" "$L17/log"
c "17.11 ... the ledger as usual (rc 0)" bash -c '[ "$(wc -l < "$0")" = $(($1 + 1)) ] && tail -1 "$0" | grep -q "\"from\": \"vanisher\".*\"rc\": 0}"' "$LG" "$N0"
xt "17.11 hook介面第5條: hook before_call rm <name>" 0 '' "$C" "$L17" llm hook before_call rm vanish
xt "17.11 ... rm a name that is not there -> non-0" 1 'no hook "vanish"' "$C" "$L17" llm hook before_call rm vanish
"$C" "$L17" llm hook before_call rm quota >/dev/null; "$C" "$L17" llm hook before_call rm changer >/dev/null
xt "17.11 ... two left: hook ls 'before_call TAB 2'" 0 "^before_call${TAB}2\$" "$C" "$L17" llm hook ls

# --- an agent whose llm is L (rule 3: X agent llm set /abs/L llm call <preset> --from <its name>) ---
newagent; P17=$P
xt "17.12 llm kernel 第3條: X agent llm set <L> llm call quick --from <X>" 0 '' "$C" "$P17" agent llm set "$L17" llm call quick --from "$P17"
xt "17.12 ... the agent asks through L (llm介面: L's call is an llm)" 0 '^echo: through the kernel$' "$C" "$P17" agent ask through the kernel
c "17.12 ... L's ledger has the call under the agent's name" grep -q "\"from\": \"$P17\", \"preset\": \"quick\", \"model\": \"fast\"" "$LG"
xt "17.12 ... and the usage L passed on reached the agent (agent tokens)" 0 "^last${TAB}[1-9]" "$C" "$P17" agent tokens
xt "17.12 ... L's 3 reaches the agent as 3: the round is parked (agent rule 30)" 3 'fake-llm: taken, no answer yet \(park\)' "$C" "$P17" agent ask park
xt "17.12 ... L's 5 (blocked by mallory's hook) is a failed llm call for the agent" 0 '' "$C" "$P17" agent llm set "$L17" llm call --model fast --from mallory
xt "17.12 ... (the ask ends with 3: the round stopped, llm failed with L's reason)" 3 'blocked by before_call hook no-mallory' "$C" "$P17" agent ask hi again      # 規範沒寫，原型取的（洞 144）
"$C" "$P17" agent ctl cancel > /dev/null 2>&1

# --- stopping (rule 4, proc rule 5) and starting again ---
"$C" "$L17" llm call --model fast --from s1 < <(req 'slow 2') > "$W/s17.a" 2>&1 & QA=$!
"$C" "$L17" llm call --model fast --from s2 < <(req 'slow 2') > "$W/s17.b" 2>&1 & QB=$!
waitfor '"$C" "$L17" llm queue | grep -q "^running 2/2 "' 200
"$C" "$L17" llm call --model fast --from s3 < <(req 'hi') > "$W/s17.c" 2>&1 & QC=$!
waitfor '"$C" "$L17" llm queue | grep -q "waiting 1$"' 200
xt "17.13 proc rule 1: L ctl stop -> 0" 0 '' "$C" "$L17" ctl stop
wait $QC; QCR=$?
c "17.13 llm kernel 第4條: the waiting one gets 'stopping', 1, at once" bash -c '[ "$0" = 1 ] && grep -qx "llm kernel $1: stopping" "$2"' "$QCR" "$L17" "$W/s17.c"
IN=$(req hi) xt "17.13 ... a new one while stopping: 'stopping', 1" 1 "^llm kernel $L17: stopping$" "$C" "$L17" llm call --model fast      # 規範沒寫，原型取的（洞 139）
xt "17.13 ... state: stopping" 0 '^stopping$' "$C" "$L17" state
xt "17.13 ... llm status: stopping too (llm kernel 0.3.0 定位)" 0 '^stopping$' "$C" "$L17" llm status
wait $QA; QAR=$?; wait $QB; QBR=$?
c "17.13 ... the ones being sent are answered first (0)" bash -c '[ "$0" = 0 -a "$1" = 0 ] && grep -q "echo: slow 2" "$2" && grep -q "echo: slow 2" "$3"' "$QAR" "$QBR" "$W/s17.a" "$W/s17.b"
c "17.13 ... then L ends: kernel ls -l says stopped, its .sock taken away" waitfor 'lsl "$K" "lk${TAB}stopped${TAB}$LS" && [ ! -e "$L17/.sock" ]' 200
c "17.13 ... its log: stopping, stopped" bash -c 'grep -qE "^$1 llm: stopping$" "$0/log" && grep -qE "^$1 llm: stopped$" "$0/log"' "$L17" "$TS"
xt "17.14 kernel start <L> -> 0" 0 '' "$C" "$K" kernel start lk
waitfor '[ -S "$L17/.sock" ]' 200
xt "17.14 llm kernel hook: the hooks are still on after a restart" 0 "^before_call${TAB}lhook${TAB}notify${TAB}$W/h/lhook$" "$C" "$L17" llm hook ls -a
xt "17.14 ... llm tokens still adds up the same ledger (acct: 4 calls now, the blocked one too)" 0 "^fast${TAB}acct${TAB}4${TAB}200${TAB}40$" "$C" "$L17" llm tokens      # 規範沒寫，原型取的（洞 142）
"$C" "$L17" llm call --model fast --max-tokens 4242 --from k1 < <(req 'slow 30') > "$W/s17.k" 2>&1 & QA=$!
waitfor '"$C" "$L17" llm queue | grep -q "^running 1/2 "' 200
T17=$(date +%s)
xt "17.15 llm kernel 第4條: kernel kill while one is sent (it would take 30 s) -> 0" 0 '' "$C" "$K" kernel kill lk
wait $QA; QAR=$?
c "17.15 ... the model's side is cut: the caller gets 'stopping', 1 (with the trailer), within the 5 s" bash -c '[ "$0" = 1 ] && grep -qx "llm kernel $1: stopping" "$2" && [ $(( $(date +%s) - $3 )) -le 6 ]' "$QAR" "$L17" "$W/s17.k" "$T17"      # 規範沒寫，原型取的（洞 140）
c "17.15 ... its ledger line says rc 1" grep -q '"from": "k1".*"rc": 1}' "$LG"
c "17.15 ... its fake-llm (--max-tokens 4242) is not left running" bash -c '! pgrep -f "$0/fake-llm --max-tokens 4242" > /dev/null' "$ME"
"$C" "$K" kernel start lk > /dev/null; waitfor '[ -S "$L17/.sock" ]' 200

# --- the user area: B (./user-brain, kernel exec) and bodies ---
x "$C" "$K" kernel exec "$ME/user-brain"; B17=$K/kernel/procs/$(printf '%s\n' "$OUT" | tail -1)
t "17.20 使用者專區 開頭: B is an aos proc (kernel exec ./user-brain) -> 0" 0 '^user-brain$'
waitfor '[ -S "$B17/.sock" ]' 200
xt "17.20 使用者專區第6條: state: running" 0 '^running$' "$C" "$B17" state
xt "17.20 ... B user <command> and B/user <command> are the same call" 0 '^$' "$C" "$B17/user" ls
xt "17.20 ... a command B does not know -> non-0" 2 'unknown call "user nope"' "$C" "$B17" user nope
newagent; U17=$P; newagent; X17=$P; newagent; U2=$P
x "$C" "$U17" agent llm; ULLM=$OUT
xt "17.21 使用者專區第1條: body add <relative path> -> non-0" 2 'relative path' "$C" "$B17" user body add kernel/procs/x
xt "17.21 ... body add <something that is not an agent> -> non-0" 1 '^error: cannot wear' "$C" "$B17" user body add "$L17"
"$C" "$U2" agent say 'slow 3' > /dev/null
waitfor '[ "$(ast "$U2")" = busy ]' 100
xt "17.21 ... body add <an agent that is not idle> -> non-0" 1 'it is not idle \(its status is "busy"\)' "$C" "$B17" user body add "$U2"
xt "17.21 ... body add <U> -> 0" 0 '^$' "$C" "$B17" user body add "$U17"
xt "17.21 ... U's llm is now <B> user brain --body <U> (agent rule 14)" 0 "^$B17 user brain --body $U17\$" "$C" "$U17" agent llm
xt "17.21 ... body add the same one again -> non-0" 1 'worn already' "$C" "$B17" user body add "$U17"
xt "17.21 ... body ls: U TAB ok TAB 0" 0 "^$U17${TAB}ok${TAB}0\$" "$C" "$B17" user body ls      # 規範沒寫，原型取的（洞 146）
"$C" "$B17" user watch > "$W/watch17.out" 2>&1 & WP=$!; BG+=("$WP")
sleep 0.3
xt "17.22 使用者專區第2條: an agent asks U: brain answers 3, so U parks the round and the ask ends with 3" 3 'no answer yet: queued as q1 \(1 waiting\)\.' "$C" "$U17" agent ask --from "$X17" 'are you there'
QID1=$(printf '%s\n' "$OUT" | tail -1)
c "17.22 ... (the round is parked in U: U is idle, the ask's text is brain's English)" eval '[ "$(ast "$U17")" = idle ]' 
xt "17.23 使用者專區第3條: ls: q TAB state TAB body TAB who asked TAB the first sentence" 0 "^q1${TAB}new${TAB}$U17${TAB}$X17${TAB}are you there\$" "$C" "$B17" user ls
c "17.23 使用者專區第5條: watch printed the new question (the same line as ls)" waitfor 'grep -qx "q1${TAB}new${TAB}$U17${TAB}$X17${TAB}are you there" "$W/watch17.out"' 100
xt "17.23 ... ls -j: JSON" 0 '' "$C" "$B17" user ls -j
c "17.23 ... (a list: id, state, body, items with id / from / text, opened)" python3 -c 'import json,sys; L=json.loads(sys.argv[1]); q=L[0]; assert q["id"] == "q1" and q["items"] == [{"id": sys.argv[2], "text": "are you there", "from": sys.argv[3]}] and q["state"] == "new", L' "$OUT" "$QID1" "$X17"      # 規範沒寫，原型取的（洞 152）
xt "17.23 ... show <q>: the body, each sentence's id, from and text, when it was opened" 0 "^--- $QID1 from $X17\$" "$C" "$B17" user show q1
c "17.23 ... (the whole question)" bash -c 'printf "%s\n" "$0" | grep -qx "body: $1" && printf "%s\n" "$0" | grep -qx "are you there" && printf "%s\n" "$0" | grep -qE "^opened: $2$"' "$OUT" "$U17" "$TS"
xt "17.23 ... show made it seen" 0 "^q1${TAB}seen${TAB}" "$C" "$B17" user ls
xt "17.23 ... show -c 2: also U's last 2 history entries" 0 'the last 2 entries of' "$C" "$B17" user show -c 2 q1
xt "17.23 ... show <no such question> -> non-0" 1 'no question "q99"' "$C" "$B17" user show q99
IN='yes, I am here' xt "17.24 使用者專區第3條: answer <q> (the answer on stdin) -> 0: U runs the round again" 0 '' "$C" "$B17" user answer q1
xt "17.24 ... the one who asked gets it with listen <id> (agent rule 31)" 0 '^yes, I am here$' "$C" "$U17" agent listen "$QID1"
xt "17.24 ... q1 is done: ls does not list it, ls -a does" 0 "^q1${TAB}done${TAB}" "$C" "$B17" user ls -a
c "17.24 ... (ls has nothing)" bash -c '[ -z "$("$0" "$1" user ls)" ]' "$C" "$B17"
xt "17.24 使用者專區第7條: the answer is U's assistant entry, with ids (agent rule 33)" 0 "\"role\": \"assistant\", \"text\": \"yes, I am here\", \"ids\": \[\"$QID1\"\]" "$C" "$U17" agent history ls -j -a
xt "17.24 ... answer it again -> non-0, not 3 (an answer cannot be changed)" 1 'answered already' "$C" "$B17" user answer q1 again
xt "17.24 ... answer <no such question> -> non-0" 1 'no question' "$C" "$B17" user answer q42 hi
IN='{"system": "", "history": [{"role": "user", "text": "direct"}], "tools": [], "round": [{"id": "zz1", "text": "direct", "from": "/someone"}]}' xt "17.25 使用者專區第2條: brain --body <U> with a round -> 3 'no answer yet: queued as q2 (1 waiting).'" 3 '^no answer yet: queued as q2 \(1 waiting\)\.$' "$C" "$B17" user brain --body "$U17"
c "17.25 ... it answers within 1 s (timed on its socket, Python's start not counted)" python3 -I -c 'import socket,sys,time; c=socket.socket(socket.AF_UNIX); c.connect(sys.argv[1]); t=time.time(); c.sendall(("user brain --body " + sys.argv[2] + "\n").encode() + b"{\"history\": [], \"round\": [{\"id\": \"zz1\", \"text\": \"direct\"}]}"); c.shutdown(socket.SHUT_WR); b=b"".join(iter(lambda: c.recv(65536), b"")); t=time.time()-t; assert b.endswith(b"\0exit 3\n") and t < 1.0, (b, t)' "$B17/.sock" "$U17"
IN='{"system": "", "history": [{"role": "user", "text": "direct"}], "tools": [], "round": [{"id": "zz1", "text": "direct"}, {"id": "zz2", "text": "more"}]}' xt "17.25 ... a round holding an open question's sentence and more: the same question, grown" 3 'queued as q2 \(1 waiting\)' "$C" "$B17" user brain --body "$U17"
xt "17.25 ... (show q2 has both sentences)" 0 '^--- zz2 from -$' "$C" "$B17" user show q2
IN='{"system": "", "history": [{"role": "assistant", "text": "x"}, {"role": "user", "text": "no round a"}, {"role": "user", "text": "no round b"}], "tools": []}' xt "17.25 ... no round in stdin: the user entries after the last assistant one are the question" 3 'queued as q3 \(2 waiting\)' "$C" "$B17" user brain --body "$U17"      # 規範沒寫，原型取的（洞 148）
xt "17.25 ... (q3: both)" 0 '^no round b$' "$C" "$B17" user show q3
IN='{}' xt "17.25 ... no --body -> non-0, not 3" 2 'body <U> is a must' "$C" "$B17" user brain
IN='{}' xt "17.25 ... a body not worn -> non-0, not 3" 1 'is not worn by this brain' "$C" "$B17" user brain --body "$X17"
xt "17.26 使用者專區第3條: answer a question whose round is not in U (zz1 never was) -> 1, gone, the answer dropped" 1 'q2 is gone: its round is not waiting' "$C" "$B17" user answer q2 'never mind'
xt "17.26 ... (ls -a: gone)" 0 "^q2${TAB}gone${TAB}" "$C" "$B17" user ls -a
xt "17.26 ... drop <q> with no ids (no round in its stdin: nothing to cancel in U) -> 0, dropped" 0 '' "$C" "$B17" user drop q3      # 規範沒寫，原型取的（洞 148）
xt "17.27 使用者專區第3條: drop <q>" 3 'queued as q4' "$C" "$U17" agent ask 'drop this one'
QID4=$(printf '%s\n' "$OUT" | tail -1)
xt "17.27 ... drop q4 -> 0: B calls U agent ctl cancel <id>" 0 '' "$C" "$B17" user drop q4
xt "17.27 ... the one who asked: listen gets cancelled (agent rule 11)" 1 'cancelled' "$C" "$U17" agent listen "$QID4"
xt "17.27 ... ls -a: dropped" 0 "^q4${TAB}dropped${TAB}" "$C" "$B17" user ls -a
xt "17.27 ... answer a dropped one -> non-0" 1 'q4 is dropped' "$C" "$B17" user answer q4 hi
xt "17.28 使用者專區第3條: a round someone cancelled in U ..." 3 'queued as q5' "$C" "$U17" agent ask 'cancel me'
QID5=$(printf '%s\n' "$OUT" | tail -1)
"$C" "$U17" agent ctl cancel "$QID5" > /dev/null
xt "17.28 ... answering it -> 1 (retry says it is not waiting): gone, the answer dropped" 1 'q5 is gone' "$C" "$B17" user answer q5 'too late'      # 規範沒寫，原型取的（洞 147）

# B stops and starts again (rule 6): rounds that stopped while it was down go on; numbering goes on
xt "17.29 使用者專區第6條 ..." 3 'queued as q6' "$C" "$U17" agent ask --from "$X17" 'first part'
QA6=$(printf '%s\n' "$OUT" | tail -1)
xt "17.29 ... B ctl stop -> 0" 0 '' "$C" "$B17" ctl stop
waitfor 'lsl "$K" "user-brain${TAB}stopped${TAB}$ME/user-brain"' 200
wait "$WP" 2>/dev/null
xt "17.29 ... B stopped: U's retry of the parked round cannot reach brain, so it stops (llm failed), the words kept" 0 '' "$C" "$U17" agent ctl retry
waitfor '[ "$(ast "$U17")" = idle ]' 100
xt "17.29 ... U says more: it goes with the stopped round (agent rule 14), still no brain" 0 '' "$C" "$U17" agent say --from "$X17" 'second part'
QB6=$(printf '%s\n' "$OUT" | tail -1)
waitfor '"$C" "$U17" agent status | grep -q "^idle"' 100
waitfor '[ "$("$C" "$U17" agent history ls -a | grep -c "second part")" = 1 ]' 100
c "17.29 ... (the llm_failed: U's history keeps both, no answer)" bash -c '"$0" "$1" agent history ls -a | grep -q "first part" && ! "$0" "$1" agent history ls -a -j | tail -1 | grep -q assistant' "$C" "$U17"
xt "17.29 ... kernel start B -> 0" 0 '' "$C" "$K" kernel start user-brain
waitfor '[ -S "$B17/.sock" ]' 200
c "17.29 ... B read its questions back and called U agent ctl retry: the round [first part, second part] grew q6" waitfor '"$C" "$B17" user show q6 2>/dev/null | grep -qx "second part"' 200
c "17.29 ... (its log: woke body <U>)" grep -q "user: woke body $U17: ctl retry exit 0" "$B17/log"      # 規範沒寫，原型取的（洞 151）
xt "17.29 ... one answer for the whole round" 0 '' "$C" "$B17" user answer q6 both parts heard
xt "17.29 ... listen <the second id> gets it (agent rule 3: one round, one answer)" 0 '^both parts heard$' "$C" "$U17" agent listen "$QB6"
xt "17.29 ... listen <the first id> too" 0 '^both parts heard$' "$C" "$U17" agent listen "$QA6"
xt "17.29 ... numbering goes on after a restart (q7 next)" 3 'queued as q7' "$C" "$U17" agent ask 'after the restart'
QID7=$(printf '%s\n' "$OUT" | tail -1)

# answer while U is stopped: 3, kept, sent later (at the latest on ls)
UID17=$(basename "$U17")
"$C" "$K" kernel kill "$UID17" > /dev/null
xt "17.30 使用者專區第3條: answer while U is stopped -> 3 (kept, not sent yet; do not answer again)" 3 'q7: the answer is kept but not sent yet' "$C" "$B17" user answer q7 'answered while you slept'
xt "17.30 ... ls: q7 answered" 0 "^q7${TAB}answered${TAB}" "$C" "$B17" user ls
xt "17.30 ... body ls: lost while U cannot be called" 0 "^$U17${TAB}lost${TAB}0\$" "$C" "$B17" user body ls
"$C" "$K" kernel start "$UID17" > /dev/null; waitfor '[ -S "$U17/.sock" ]' 200
xt "17.30 ... U is back; the next ls tries again" 0 '' "$C" "$B17" user ls
xt "17.30 ... the answer reaches the one who asked (listen)" 0 '^answered while you slept$' "$C" "$U17" agent listen "$QID7"
xt "17.30 ... q7 done" 0 "^q7${TAB}done${TAB}" "$C" "$B17" user ls -a

# the person talks first (rule 4), aos-user (rule 5)
xt "17.31 使用者專區第4條: say <to> [words]: B says it to <to> with --from <U>; its stdout and exit code" 0 '^m[0-9]+$' "$C" "$B17" user say "$X17" hello from the person
SID=$(printf '%s\n' "$OUT" | tail -1)
timeout 20 "$C" "$X17" agent listen "$SID" > /dev/null 2>&1      # answered before the next one is asked
xt "17.31 ... the other one's history: the words, from U" 0 "user \\(from $U17\\)${TAB}hello from the person" "$C" "$X17" agent history ls
xt "17.31 ... ask [-t S] <to> [words]: its answer" 0 '^echo: what is new$' "$C" "$B17" user ask -t 20 "$X17" what is new
IN='said on stdin' xt "17.31 ... the words on stdin" 0 '^echo: said on stdin$' "$C" "$B17" user ask "$X17"
xt "17.31 ... what the other one says and its exit code come back as they are (an empty ask: its 2)" 2 'empty message' "$C" "$B17" user ask "$X17"
xt "17.31 ... <to> must be absolute -> non-0" 2 'relative path' "$C" "$B17" user say procs/x hi
xt "17.31 ... --body <not worn> -> non-0" 1 'is not worn by this brain' "$C" "$B17" user say --body "$X17" "$X17" hi
waitfor '[ "$(ast "$U2")" = idle ]' 200
xt "17.32 使用者專區第1條: a second body: body add <U2> (idle now) -> 0" 0 '' "$C" "$B17" user body add "$U2"
xt "17.32 使用者專區第4條: two worn and no --body -> non-0" 1 '2 bodies are worn' "$C" "$B17" user say "$X17" hi
xt "17.32 ... with --body it goes (from U2)" 0 '^m[0-9]+$' "$C" "$B17" user say --body "$U2" "$X17" from the second body
xt "17.32 使用者專區第5條: aos-user <command> is \$AOS_USER user <command>" 0 "^$U17${TAB}ok${TAB}0\$" env AOS_USER="$B17" "$ME/aos-user" body ls
xt "17.32 ... no AOS_USER -> 2" 2 'AOS_USER is not set' env -u AOS_USER "$ME/aos-user" ls
"$C" "$U2" agent llm set "$ME/fake-llm" > /dev/null
xt "17.33 使用者專區第1條: body ls: lost when U's llm is not B any more (someone changed it)" 0 "^$U2${TAB}lost${TAB}0\$" "$C" "$B17" user body ls
xt "17.33 ... body rm <it>: taken off; its llm left as the other one set it (a note says so)" 0 '^note: .* is not this brain any more' "$C" "$B17" user body rm "$U2"      # 規範沒寫，原型取的（洞 145）
xt "17.33 使用者專區第1條: an open question first ..." 3 'queued as q8' "$C" "$U17" agent ask 'left open'
QID8=$(printf '%s\n' "$OUT" | tail -1)
xt "17.33 ... (q8 open) body rm <U> -> 0" 0 '^$' "$C" "$B17" user body rm "$U17"
xt "17.33 ... U's llm is the one it had before it was worn" 0 "^$ULLM\$" "$C" "$U17" agent llm
xt "17.33 ... its open question is gone" 0 "^q8${TAB}gone${TAB}" "$C" "$B17" user ls -a
xt "17.33 ... the round stays parked in U: ctl retry lets the model answer it" 0 '' "$C" "$U17" agent ctl retry
xt "17.33 ... (the model's answer)" 0 '^echo: left open$' "$C" "$U17" agent listen "$QID8"
xt "17.33 ... body rm <not worn> -> non-0" 1 'is not worn' "$C" "$B17" user body rm "$U17"
xt "17.34 使用者專區第6條: B's log: questions opened, answered, sent, dropped, gone; bodies added and removed (<time> user: ...)" 0 '' "$C" "$B17" log
c "17.34 ... (each kind of line is there)" bash -c 'for p in "q1 opened \\(body " "q1 answered$" "q1 sent to " "q4 dropped$" "q5 gone" "body added: " "body removed: "; do grep -qE "^$1 user: $p" "$0/log" || { echo "missing: $p"; exit 1; }; done' "$B17" "$TS"
c "17.34 ... no words said or answered in it (proc rule 15)" bash -c '! grep -q "are you there\|yes, I am here\|both parts heard\|answered while you slept" "$0/log"' "$B17"
c "17.34 ... the questions and answers are kept under B/user/ (layout-check ok)" bash -c '[ -f "$0/user/brain.json" ] && [ "$("$1" "$0")" = ok ]' "$B17" "$ME/layout-check"
kill "$FO17" 2>/dev/null; wait "$FO17" 2>/dev/null      # the fake OpenAI server of this section
