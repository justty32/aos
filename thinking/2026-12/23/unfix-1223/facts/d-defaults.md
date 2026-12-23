This file lists where proto9's shipped defaults, code constants and agent-facing rules fix one policy, and which settings inherit down a tree (paths are under proto9/; quotes are excerpts; kind P/F/S/?).

## Fixings, most important first
"Said" = does the text itself call it a default or only ours.

|id|path:line|constant / quote|chosen today|change how|said|kind|
|-|-|-|-|-|-|-|
|D1|lib/agent/agentbaseconst.py:18|`TOOL_TIMEOUT = 300`|every tool call cut at 300 s|not at all|"ours (no spec)"|P|
|D2|src/eca-claude/agent/llm:1|`claude --dangerously-skip-permissions`|shipped eca asks no permission; guard is off by default (D3)|`agent llm set`, own source|no|P|
|D3|lib/agent/eca/guard/eca-guard-hook:72; ecaguard.py:22-23|`off when it is missing`; `REPOS = ['~/repo/']`|no guard; scratch/repo places fixed|per agent X/eca/guard/{mode,conf.json}; not attached if the llm line has own `--settings`|default|P|
|D4|src/eca-butler/agent/llm:1, src/eca-translator/agent/llm:1|`--model claude-opus-5-6` / `claude-sonnet-5-6`|vendor and model per source|`agent llm set`, `src merge`, own source; no alias via llm kernel|no|P|
|D5|lib/agent/agentbaseconst.py:18-19|`LLM_TIMEOUT 300`, `ECA_LLM_TIMEOUT = 10800`|two limits, picked by "is an eca"|per agent `agent llm timeout`, S/agent/llm-timeout|default|P|
|D6|lib/llm/kernel/llmkbase.py:13-14|`LIMIT = 2`, `MODEL_TIMEOUT = 300`|2 calls in flight; cut at 300 s|llm conf.json `limit`, per-model `timeout`|"ours ... unless"|P|
|D7|lib/llm/oaicli.py:277|`'--timeout', ... default=120`|OpenAI adapter waits 120 s (under D6's 300)|`--timeout` in the model line|no|P|
|D8|lib/proc/watch/watchact.py:28-29|`grace_sec 60, probe_fails 3, background_sec 300`; `tries 3, window_sec 600`|when a proc counts as dead, restart budget|watch policy file `timing`,`budget` (one per kernel)|merged defaults|P|
|D9|lib/proc/kernel/kernlib.py:22-23|`KILL_WAIT = 5`, `KERNEL_WAIT = 20`|SIGTERM->SIGKILL delay for every proc|not at all|cites spec|P|
|D10|lib/agent/agentbaseconst.py:21,22,35; compact/compact_idle:14|`ASK_TIMEOUT 600`, `GOAL_NUDGES 3`, `COMPACT_KEEP = 6`, idle `1h`|ask wait, nudges, entries kept, idle compact|`ask -t`, `goal set -n`, `compact -k`, X/agent/compact_idle (hook not hung by default)|defaults|P|
|D11|lib/agent/agentbaseconst.py:34|`COMPACT_WAIT = 300`|compact waits min(llm limit, 300)|only downward via llm timeout|no|P|
|D12|lib/proc/ns/nsinner.py:11-13|`NPROC = 256`, `FSIZE = 1 << 30`, `OOM_ADJ = 1000`|every shut-in proc|none found in lib/proc/ns|no|P/S|
|D13|lib/agent/eca/ecasleep.py:12-13|`SHORT_S = 30`, `LONG_S = 600`|an eca's `sleep` over 600 s is not slept|not found [U]; own /usr/bin/sleep path|cites CLI cap|P|
|D14|install/eca-claude-system.md:4|"Never wait for something that may not happen"; "give it a short time limit"|how every eca waits: aos timer, end turn|only edit the agent's system text|no|P|
|D15|install/system.md:7|"starting agents under you is normal work needing no approval"|any letter may trigger spawning, no cost cap stated|edit system text|no|P|
|D16|install/eca-butler-system.md:7,56,72|"Handle one at a time"; "Only when ALL five hold"; "Never call the user"|how the butler screens, answers, escalates|user's own copy of the text|facts/windows left to the copy; rules no|P|
|D17|install/eca-translator-system.md:3; eca-butler-system.md:38|"Traditional Chinese as written in Taiwan"; "Notes are always in Traditional Chinese"|user's language written into prompts (standard.json `lang` is null)|edit system text|no|P|
|D18|lib/agent/butler/mailtranslate.py:17-19|`MAX_CHARS 6000`, `OPENING 1500`, `TIMEOUT 120`|translation cut and wait|<butler>/translate.json (max_chars, timeout, translator, model; not OPENING)|defaults|P|
|D19|lib/agent/butler/mailcopy.py:22; attention/attention_fwd.py:27|`PER_HOUR = 10`, `'butler_wait', 600`|brake per sender; wait before passing unscreened|mail_copy 3rd word; attention/conf.json|no|P|
|D20|lib/agent/attention/limits.json:1-9|`asks all day 14`, `high each day 0`, all `"then": "warn"`|the user's attention budget|FOLDER/limits.json (replaces whole), standard.json (key by key)|"shipped ... until"|P|
|D21|lib/agent/mail/mailgaterules.py:2|no rules file = every letter `"hold"`|how letters interrupt (when mail_gate hung)|$AOS_MAIL_GATE_RULES, S/agent/mail-gate.json|yes|P|
|D22|lib/agent/mail/maildoor.py:19-24; mailspool.py:14,17-18|`BOX_LETTERS = 2000`, `MAIL_MAX = 1 << 20`|mailbox and letter caps|not at all|"ours"|S|
|D23|lib/agent/agentbaseconst.py:32-33; image/agentmedia.py:11|5 MiB, 8 pictures, 25 MP|attachment caps|not at all|"the limits are ours"|P/S|
|D24|lib/agent/eca/kernel/ecakhold.py:11-13|`REACH_FOR = 30`, `RETRY_EVERY = 1`|eca-run gives up on the eca kernel|not at all|partly "ours"|P|
|D25|lib/base/aos_srv.py:6|`ROLES = ('eca-kernel', 'api-proxy', 'api-local')`|only these may have a fixed link|not at all: "a commit quoting his approval"|no|P|
|D26|lib/base/aos_log.py:13|`LOG_MAX, LOG_KEEP = 1 << 20, 64 << 10`|log trim|not at all|spec "Limits"|P/S|
|D27|lib/agent/eca/ecaopts.py:5,8|`A2A_WAIT = 30.0`; `A2A_CLIS = ('claude',)`|delivery wait; which CLIs have an inbox|`--a2a-wait`; list: code|"the implementation's"|P/F|
|D28|src/fsm-*/agent/llm:1|`--model smart-good` (and two capability names)|names an llm kernel must register|register them; change llm line|capability only|F|

## Inheritance down a tree of kernels
Inherited from a parent kernel:
- `kernel exec --env`: saved per proc, laid over the kernel's own env (lib/proc/kernel/kernlib.py:253), so it flows down "level by level" (spec/proc/kernel/exec.md:105). This carries `AOS_LLM_KERNEL` (spec/llm/kernel/main-detail.md:58), `AOS_USER_KERNEL`, and whatever else is in env: `AOS_SRV` (lib/base/aos_srv.py:11), `AOS_MAIL_GATE_RULES` (mailgaterules.py:77), `AOS_A2A_COMPACT_MAX` (eca-a2a/ecaa2a.py:36), `AOS_MEWEB_PORT` (attention/meweb:54), `AOS_MTPP` (base/aos_mt.py:155). An agent's tools and llm get a copy of its env (lib/agent/agenttools.py:69,79). This is nearly the only downward mechanism, it is fixed at exec time, and it reaches env names only.

Found by position in the tree (lookup, not inheritance of settings):
- user node: nearest `kernel/procs/user` going up from the agent (tool/lib/aos_tool/userask.py:24-29), only in the user_ask/user_notify tools.
- fixed links: `<top root>/kernel/srv/<role>`, top found textually (lib/base/aos_srv.py, `top_of`; lib/proc/kernel/kernsrv.py:1-4). One tree-wide set; a middle kernel does not override it.
- one level only: butler = child `kernel/procs/butler` (attention/attention_fwd.py:25); translator = sibling under the butler's kernel (butler/mailtranslate.py:30-31).

Copied, not inherited: `exec --like` copies target, cwd, env, ns, log of a sibling (spec/proc/kernel/exec.md:48). Shared by source folder, not by tree: S/llm/conf.json fallback (llm/kernel/llmkconf.py:29), S/agent/mail-gate.json.

Not inherited (read from X or its source only; a child does not see the parent's): llm timeout, llm conf/window.json, kernel/conf.json (registry), eca guard mode/conf.json, attention conf/standard/limits, translate.json, leave-conf.json, compact_idle, watch policy, hooks, ext lists. No setting is read from an ancestor's `as/` or metatable: metatable lookup looks only in the folder itself (lib/base/aos_mt.py:189-196). `--ns` limits over nested procs: [U].

## wf/ rules on aos behaviour
- wf/workflows/dev-env/08-看門狗.md (the company live tree's policy): 「它不是 proc，只看那個 kernel 的直接下層」; 被 kill 或正常結束的不動; `not_woken` 只寄信、不自己起; 一份政策檔有 `never`+`restart` 組合就整份不跑.
- wf/workflows/dev-env/07-換版.md:11: watcher for an upgrade is 「臨時、一次性」 (「不要長期掛」).
- wf/workflows/dev-env/09-整理活樹.md:13-15: shared procs are addressed by root `kernel/srv/<角色>` links.
- wf/ otherwise is mostly rules on how agents work for the user (not listed; only grep-scanned).

## Already done well
- lib/proc/watch/watchact.py:74,77: `merged with defaults` — `{**TIMING, **timing}`.
- lib/agent/eca/guard/ecaguard.py:22: `X/eca/guard/conf.json "scratch" overrides`.
- lib/llm/kernel/llmkbase.py:13: `at most 2 sending at once unless conf.json says "limit"`.
- lib/agent/attention/attention_std.py:1: `the shipped standard.json with the node's own file laid over it, key by key`.
- lib/base/aos_srv.py:4: `DEFAULT = 'kernel/srv'      # the one place this name is written` (`$AOS_SRV` over it).
- src/fsm-text/agent/llm:1: capability name plus `$AOS_LLM_KERNEL`; the model is chosen outside.
- lib/agent/compact/compact_idle:2: `shipped as sugar, not hung by default`.
- wf/workflows/common/conventions/01-程式碼慣例.md:15: 「以後都不要寫死，就用預設」.
