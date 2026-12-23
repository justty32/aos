Collected "fixings" in proto9 agent/attention/eca/compact/goal/mail/wca (working tree, 12-23), most important first.
Paths under proto9/. L=lib/agent/ A=lib/agent/attention/ S=spec/agent/. "dflt?" = does the text call it a default/ours.

## Attention: the five questions
- Counted: asks, notes, high, do, chars_used, translated chars (day/run/total); waiting asks (now); chars, lines (per call). "Char"=1 per Chinese char or foreign word, code/names 0 (A/attention_item.py:135, :141; A/attention_limit.py:14; A/attention_queue.py:10, :111). terms/figures/options totalled (A/attention_core.py:59) but not limitable.
- Who sets: whoever edits the node's attention/limits.json (replaces the shipped one whole, A/attention_limit.py:23). Calls only `limit ls|status` (A/attention_calls.py:246); no `limit set`. S/attention/standard.md:11 "Both are the user's".
- At limit: refuse/wait -> exit 5, not queued (A/attention_calls.py:86-92); wait = refuse (A/attention_limit.py:6). warn -> ledger line only (A/attention_calls.py:97-98); the printed reply (:93) omits it, though A/attention_limit.py:5 says "warn is told to the caller's ledger". All shipped rows are warn (A/limits.json:1-9). Forwarded letters/talk are never judged against limits (A/attention_fwd.py:77-93).
- His time: only wall clock from `shown` to answer (A/attention_user.py:139, :144, :146); feeds median "usual answer", per kind, 30 days, >=5 samples (A/attention_queue.py:127). Includes away time; `next` stamps a whole batch at once (A/attention_user.py:37-39); none for drop, later, or answers given via hu (A/attention_fwd.py:301). No separate reading/thinking time, no per-asker sum, no time limit reading.
- success/trust/approve/adopt: none found (word grep of lib/agent, S). Nearest: `answer --recommended|--all` (A/attention_user.py:168); the ledger does not record whether the recommendation was taken (:144). Only approval text: butler/confirm.txt. level is self-claimed (S/attention/main.md:31).

## Fixings
| id | path:line | quote / constant | chosen | change? | dflt? | kind |
|---|---|---|---|---|---|---|
|1|S/impl.md:43; L/agentbaseconst.py:18|"at most 300 seconds; this cannot be changed"|every tool call killed at 300 s|no (one constant, all tools, all agents)|"ours"|P|
|2|L/agentround.py:125|`while True:` round loop|no cap on model/tool steps, tokens or cost per round|no setting; only a before_llm blocking hook|no|P|
|3|S/main/llm.md:34, :55|"sent along the next time someone speaks"; "does not retry"|failed round stays, merges into next message, shares one answer (L/agentround.py:37-42)|ctl cancel/retry; a hook could retry; merge itself no|no (spec must)|P (bad for function-like calls)|
|4|L/agentround.py:109-117; S/main/main.md:59|absorb unless `queue`|new messages join the running round by default|per message `--queue`; no per-agent setting|"Accept --queue"|P|
|5|A/attention_queue.py:44-48, :8|"Fixed rules, no model"|order: level, clean, deadline, short, figure, FIFO, then topic|not at all (S/attention/standard.md:71)|no|P|
|6|A/attention_limit.py:14-17|KIND/PER/THEN tables|the only readings: size and count; no time, success, trust, per-topic|code edit|"measured here"|P|
|7|butler/confirm.txt:1-3 (L/butler/); butlerwrap.py:7, :25; A/attention_core.py:66-72|"push, deleting files, sending anything outside... confirm once more"|every user letter and answer wraps the same danger list; receiver must ask again|edit the installed file only; `path=` arg never passed; no per-asker/per-user choice|"fixed"|P (the "not authorization" marks are S)|
|8|A/attention_item.py:13-15, :99, :105|KINDS decide/review/do/open; LEVELS 3; 'ascii'; 2-4 options; 1-5 steps|item shapes|no|no|P (names F)|
|9|A/attention_item.py:80|`need.get('need') == 'zh'`|only language rule is Chinese; other values do nothing|standard.json turns on/off, share|shipped off|P|
|10|A/attention_item.py:135-149|zh char 1, word 1, code 0, figure 0 unless mostly Chinese|how reading cost is measured|no|no|P|
|11|A/attention_fwd.py:107|"nothing in the title is read"|every incoming letter = open ask (reply=notice)|replace hook mail_to_user / butler|no|P|
|12|A/standard.json:14; A/attention_queue.py:65-89|batch 3 asks, 5 notes, 500 chars, more x3; low only counted|batch size; low hidden|sizes yes (standard.json); low rule no|shipped|P|
|13|A/attention_fwd.py:27|butler_wait 600, copy_per_hour 10|wait, copy brake; default butler = child named "butler" (:25-26)|attention/conf.json|impl "ours"|P|
|14|A/attention_core.py:21; A/attention_calls.py:18|SWEEP 15 s; listen 600 s|timings|sweep no; listen -t|"ours"/default|P|
|15|L/agentbaseconst.py:18-19; L/agenttimeout.py:13-16|LLM 300, eca 10800; kill, no retry (S/timeout.md:25)|per-call limit by eca-or-not|`agent llm timeout`, source file|yes, default|P (already open)|
|16|L/agentbaseconst.py:18, :21|HOOK_TIMEOUT 60; ASK 600|hook, ask waits|hook add -t; ask -t|defaults|P|
|17|S/tokens.md:94, :62|"no command that resets total"; "does not define a per-call record"|only last+total per agent; no per-caller/per-task cost|own notify hook on llm|says write your own|P|
|18|L/goal/agentgoal.py:81-82, :91; L/agentbaseconst.py:22|`if tools > 0` = progress; nudges 3, max none|progress = any tool call; no success check|-n, -m; judge: no (replace done hook)|N default|P|
|19|L/compact/agentcompact.py:144; L/agentbaseconst.py:34-38|COMPACT_WAIT 300; KEEP 6; fixed English COMPACT_ASK, own llm (S/compact/main.md:60)|how to summarise, by whom|-k, extra note; prompt/model/wait no|K default|P|
|20|L/compact/compact_auto:26; compact_idle:14|100000; 1h|auto thresholds|file in X/agent; not hung by default|"sugar"|P|
|21|S/wca/long.md:15, :18|"compact -k 0"; "Compact only once per round"|forced compact+retry, then cut oldest (:23)|compact ext on/off only|no|P|
|22|src/eca-claude/agent/llm:1|`--dangerously-skip-permissions`|shipped eca asks no permission|edit llm line|no|P/S|
|23|L/eca/ecaagy.py:131-143|"every tool is let run once"|agy: auto-allow all|no|"as a Claude Code eca"|P/S|
|24|L/eca/ecaargv.py:23, :28, :67, :109|mcp__aos pre-allowed; codex "approve"; pi --no-approve|approval of aos tools per CLI|extra CLI flags only|no|P|
|25|src/eca-butler/agent/llm:1; src/eca-translator/agent/llm:1|claude-opus-5-6; claude-sonnet-5-6|models of butler, translator|edit llm line|notes.md|P|
|26|L/eca/guard/ecaguard.py:21; S/eca/guard.md:48|3 rules; "the step passes"|rule set; fail-open; Claude+Bash only|mode off/log/block, scratch dirs; rules no; off by default|ours|P|
|27|S/eca/main.md:62|"change nothing... return exit code 2"|eca: no history rm/set/summarize|no|no|F (CLI owns conversation)|
|28|S/eca/kernel/main.md:98-99|"never starts, signals... or kills"; no slot taken back from idle screen|admission only; idle holds slot|write own eca kernel|"up to the implementation" at :92|P|
|29|L/eca/kernel/ecakjudge.py:43-71; ecaklimit.py:9|running/mem/cpu; FIFO|no token/money/trust reading; order first-come (move_to by hand)|limits.json rows|no file = no limits|P|
|30|L/eca/kernel/ecakhold.py:11|REACH_FOR 30|give up if eca kernel unreachable: no CLI start|no|impl|P|
|31|L/butler/mailcopy.py:22; mailtranslate.py:17-19|10/h; 6000, 1500 chars, 120 s|copy brake; truncation|brake no; translate.json: max_chars, timeout (opening 1500 no)|partly|P|
|32|S/fork.md:15, :21|"FSM or eca"; refuse with open rounds/queue|which nodes can fork, when|no|no|? (safety of copying state)|

## Already done well
- S/timeout.md:20 "Other specs can give their agents a different default."
- S/main/llm.md:16 "Changing model or effort means using the same path with different arguments."
- S/tokens.md:62 (no ledger in spec) "register a notify hook on `llm` and `tool` and write it yourself"
- A/limits.json: every "then" is "warn"; S/attention/standard.md:11 "block nothing, and the node's own files tighten them"
- S/attention/main-user.md:20 "How the batch is laid out... is the caller's business"; :71 "What an asker does with the state is the asker's choice."
- S/eca/kernel/main.md:92 "How many slots there are... is up to the implementation."
- S/eca/main.md:50 "Which CLIs can do this, and how, is up to the implementation."
- L/mail/mail_gate:2 "can stand in for mail_notify" (rules file; replaceable hook)

## Not read
eca screen/a2a/steps/claude-extension code and specs beyond greps; timer, image, aos-mcp, llm-self, tools-call; hook/park/source specs (skimmed by grep); meweb; butler leave; maildoor/spool caps (lib/agent/mail/maildoor.py:23 has 2000 letters/32 MiB, noted only); tests [U]. Nothing was run.
