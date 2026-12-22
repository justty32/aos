This file is a fact sheet of what aos already has, plus short outside prior art, for four future-looking topics of the resource framework (line resource-futures-1222).

Paths are relative to /home/guanyu/repo/aos. Gathered 2026-12-22, read-only; one-line summaries come from file heads, not full reads.

## T1. The user's attention and understanding as a resource

Already in repo:
- `proto9/spec/agent/attention/` (readme, main, standard, as-attention, butler, impl, main-user, decl/, test/): the spec. One queue in front of the user for everything agents want read or answered. Agents call `U attention ask|notify` with a fixed-format item. It rejects items that miss the user's standard, counts reading cost, queues in fixed order and hands over small batches. The readme's "Why": attention is the scarcest thing in the tree, so make it a cost like tokens, with an account per asker.
- `proto9/spec/agent/attention/standard.md:49-98`: reading-cost unit. `chars` counts one per Chinese character or foreign word, excluding code, paths and numbers. Also `lines`, `terms`, `figures`, `options`. Limits: item chars/lines, waiting asks, asks/notes/high/do taken, `chars_used`, `tr_chars` (chars translated for the user).
- `proto9/lib/agent/attention/` (attention_core, _item, _limit, _calls, _fwd, _lang, _host...): implementation. Per-X storage: `attention/items/<id>.json`, `state.json`, `ledger/<UTC date>.jsonl`. Event kinds: in, bad, over, shown, answer, receipt, held, screened, proxied.
- Charging: `--origin` else the absolute root in `--from`; forwarded letters charge the original sender (`main.md:25-34`, `as-attention.md:27-42`).
- `thinking/2026-12/21/resource-framework-1221/survey/attention.md`: survey of the above. Only reading size is counted. There is no model of what the user already knows, no value-of-answer, no time-of-day or device signal.
- `proto9/lib/llm/userstate.py`, `proto9/lib/llm/human-llm`, `proto9/src/human/`: the user as a (slow) llm endpoint.
- `wf/workflows/common/user.md` (user preference rules): Traditional Chinese, plain, short, conclusion first (l.9). Judgment items as option boxes, one question per box. Docs for agents in English (l.57). Pending decisions go to a desktop HTML page (l.59). Away: record in `wf/progress.json` "waiting for user", don't nag, don't pre-act (l.23). Quota tight: stop and tell, don't switch accounts. Hand off at ~30% context (l.76). Reads via `mnt` (l.36). There is no phone/desk distinction recorded in this file.
- `proto9/spec/agent/attention/butler.md` plus `proto9/src/eca-butler/`: butler that screens or holds letters for the user.
- Not found: any record of which concepts the user knows or has seen explained; any notification channel beyond the queue.

Prior art:
- Cognitive load theory (Sweller): intrinsic/extraneous/germane load. Small batches and fixed formats are extraneous-load cuts.
- Knowledge tracing (BKT, DKT, Elo-style) and spaced repetition (SM-2, FSRS): per-concept mastery estimate, decaying with time, to decide what to re-explain.
- Horvitz et al., Lumiere and attention-aware systems: expected cost of interruption versus expected value of information, deferred by context.
- OS Focus modes / Do Not Disturb, notification digests (iOS Summary): schedule and device-aware batching.
- Alert fatigue and on-call practice (PagerDuty severity, escalation): rate-limit and tier the pages.

## T2. Agent uncertainty and rating

Already in repo:
- `wf/workflows/team-model.md` plus `team-model/{01-一角色三層,02-二聰明度分級總分,grades.md,speed.md,plans.md,context.md,probe-2026-10-09.json}`: three role layers, a user-set total-score grade table ("聰明度分級", 2026-08-30, Claude price and ability as baseline), a token-burn speed table, and per-model handling notes. All figures are the user's felt numbers, dated, not measured.
- `wf/workflows/dispatch/aos-teams/08-誰做什麼.md`, `07-預設流程與agent-fsm.md`, `09-五件常做的事.md`, `10-交件檔.md`: who does what. Handoff rules: one agent one job, hand off at ~60 rounds or ~100k context (`user.md:64`).
- `proto9/spec/agent/main/ctl.md`: round exit codes. Exit 3 means a round was parked. Line 108: an unfinished round (running / stopped by failed llm call / parked / queued by `ctl retry`) gives exit 1 and lists ids. `ctl retry` and a stopped round are the retry mechanism. Failed llm call stops the round (`agentround.py:202`: a reply with a bad image counts as not readable, exit 0 style).
- `proto9/spec/agent/tokens.md`, `proto9/lib/agent/agenttools.py`, `agenthist.py`: per-agent `in/out/cache_read/cache_write/fresh/ctx/turns`, `calls` (exit-0 readable) vs `known` (valid usage). These are call-level facts, not task-level.
- `thinking/2026-12/22/agent-ops-1222/work/drafts/{argon,astra,fable}-r1/r2.md` (+ `facts-*.md`, `live-snapshot.md`, `quotes.md`): agent-ops design round. fable-r2 P1-P10: `round:` line in `agent/status` (mechanical, plus optional self-reported `agent progress "3 of 8"`); `owes: [{from,at}]` observed on B's row; opt-in on-failure policy file, unlisted = `never`; default on stuck proc = report and notify once, no kill, via an open item at the user's attention node; `exec --stopped`. This is liveness and supervision, not quality rating.
- `wf/tools/commit_queue*.py`, `progress-view`, `wf/progress.json`: task and commit records. Commit messages carry test results and a "how to verify" line (e.g. fulltest-1222: B 2870 pass/48 fail vs H 2916/21, all 2000 ms timeouts, no new breakage). Outcomes exist as prose; not structured per agent/model.
- Not found: any per-model or per-agent success/failure table, eval set, score, confidence field, or auto-routing rule. Dispatch is by a human-written grade table.

Prior art:
- SWE-bench (Verified/Live), METR time-horizon: task-level resolve rates, success by task length (50% horizon).
- Elo / Bradley-Terry / TrueSkill (LMArena): pairwise or outcome ratings with uncertainty (sigma).
- Contextual bandits / Thompson sampling for model routing; RouteLLM, FrugalGPT, Martian: pick the cheap model unless predicted to fail.
- Multi-agent reliability: error compounding (0.9^n), verifier/judge agents, majority vote, MAST failure taxonomy.
- Calibration (Brier score, conformal prediction), self-reported confidence being poorly calibrated.

## T3. Cost: money, tokens, accounts, providers, local models, cache, latency

Already in repo:
- `proto9/spec/cost/` (new, uncommitted): `readme.md` (cost types, stats, assessments; no policy, discovery, enforcement or registry), `type/{main,main-detail,stat}.md` (kinds counter/gauge/peak/last/floor/label; ops add/sub/merge/compare/scalar/convert), `claim/readme.md` (assessments, self-claim files, measurer calls), `money/` (amounts, currency exchange), `time/` (elapsed seconds to money via `hourly.md`). Format names look like `llm.tokens/v1`. Stated principle: declared conversions let callers supply a rate and keep raw readings; predictions (assessments) kept apart from measurements.
- `proto9/lib/base/aos_stat.py` (new, uncommitted): applies cost-type ops to stats. OpError for refusals, Broken for program failures. Orders smaller/equal/bigger/incomparable. Test `proto9/test/misc/p-cost.sh`.
- `proto9/spec/llm/kernel/tokens.md`, `llm/kernel/queue.md`; `proto9/lib/llm/kernel/` (llmkhold, llmkquiet, llmkline, llmklimit): llm kernel ledger. Per call: `calls`, `in`, `out`, `sec` (receipt to completion, incl. hooks and waiting). Queue shows `running` and waiting count. `hold`/`go` pause dispatch. Spec requires scheduling and accounting, not quotas. Limits via shared `LimitTable` (`proto9/lib/base/aoslimit.py`).
- `proto9/spec/impl/std/limit/{main,readme,ways}.md` (modified, uncommitted): the generic limit standard.
- `proto9/lib/agent/eca/kernel/ecaklimit.py`, `proto9/lib/agent/eca/ecallmusage.py`; spec `proto9/spec/agent/eca/kernel/`: one slot per eca CLI process. Ledger records wait, hold seconds, peak bytes, CPU seconds. Counted: `running`, `mem`, `cpu`.
- `proto9/spec/agent/tokens.md`: agent usage keys `in, out, cache_read, cache_write, fresh, ctx, turns`. `cache_read/cache_write` already exist as measured fields.
- `proto9/spec/proc/ns/main.md:91-96`: namespace `mem` and `cpu` ceilings, not sampled usage.
- `proto9/lib/llm/oailib.py`, `oaicli.py`, `openai-text`, `openai-image(-gen)`, `fake-llm`, `human-llm`: provider adapters. `proto9/src/{llm,eca-claude,eca-translator,eca-kernel,fsm-text,fsm-image*}`: executables.
- `~/repo/llm_proxy/README.md`: LiteLLM proxy at `http://localhost:4000`. One OpenAI-compatible endpoint for DeepSeek cloud, ChatGPT Pro subscription, Anthropic and OpenAI keys, remote Ollama, local LM Studio. Switch model by name. Model list and depth limits in its `docs/reference/models.md`. Used by `~/repo/llmkit` `llms`.
- Accounts: `user.md:23`: `~/.claude-alt` second Claude account, allowed only to start eca (home machine, `kernel exec … --env CLAUDE_CONFIG_DIR=…`), otherwise on quota-tight stop and tell the user, do not switch.
- 1221 surveys: `thinking/2026-12/21/resource-framework-1221/survey/{llm-kernel,eca-kernel,proc-and-agent-usage,limit-and-old-cost}.md` (what is counted, units, storage, with line cites). Cost-step line: `thinking/2026-12/22/cost-step1-1222/`. Old design: `.../resource-framework-1221/old-cost/`. 12-22 framework: `thinking/2026-12/22/resource-framework-1222/`.
- `wf/workflows/team-model/speed.md`: token output speed times thinking time times parallelism: "any single factor misleads".
- Not found: a price table, money ledger in use, per-account quota tracking, cache-hit-rate use in routing, or latency SLOs. "qwen4/local" only appears via the llm_proxy model list.

Prior art:
- Provider prompt caching: cache reads roughly 0.1x input price, writes about 1.25x (5 min TTL) or 2x (1 h TTL). Cache-aware routing means keeping the prefix stable.
- OpenRouter: one API, per-model price/latency stats, provider fallback. LiteLLM: budgets, per-key spend, fallbacks.
- Batch APIs (about 50% off, 24 h): fit non-urgent agent work. Flex/priority tiers.
- Speculative or cascaded routing (FrugalGPT, draft-then-verify): cheap model first, escalate on low confidence.
- vLLM PagedAttention and automatic prefix caching, SGLang RadixAttention: local KV reuse, so the same prefix is nearly free on local models.
- FinOps showback/chargeback and cloud budgets with alerts: the account-per-asker pattern.

## T4. Code impact of agent-written C code

Already in repo:
- There is no C or C++ in `proto9/` (`proto9/src/*` holds `.exec`, `meta.json` launchers). The only C++ is old `proto8/cpp/` (aos-idle, aos-post, aos-loop, aos-lock, aos-util...), about 3.8k lines total. proto9 code is Python (`proto9/lib`, `proto9/tool`) plus shell tests.
- `proto9/spec/impl/cpp/{readme,main}.md`: C++ implementation spec. One project per folder, `include/aos/<name>.hpp` for what is shared, `src/main.cpp` as the entry that joins parts, plus builds, errors, ownership, processes, style, checks. `proto9/spec/impl/py/{main,os}.md` is the Python twin. `proto9/spec/impl/main.md` holds the rules for every language.
- `wf/tools/end_check_rules.py` (run by `wf/tools/end-check`): `CODE_EXT` includes `.c .cc .cpp .h .hpp`. Code files: max 900 lines and 24576 bytes (`CODE_LINES, CODE_BYTES`, l.9). `MAX_LINE = 200`. Docs read by people: README 4096 and other .md 8192 bytes. Docs for agents: 12288 and 24576 bytes. Workspace files: `README.md` and `now.md` 12288, `map.md` 24576. The user's rule (12-20): human-read limits are firm, agent-read ones may be 3x.
- `wf/tools/repo-check`, `repo_check_parts.py`, `find_big_lists.py`: other repo hygiene checks.
- `wf/tools/codemap`, `codemap_scan.py`, `codemap_render.py`: scans code to a map. This is the closest thing to a structure and coupling view.
- `wf/workflows/common/conventions/01-程式碼慣例.md`: coding conventions with the size rule.
- `proto9/test/run` (and `proto9/test/misc/*.sh`): test suite, used for before/after comparison (e.g. fulltest-1222: new failures = failures in new not in base). This is the change-impact practice in use. Nothing is measured per commit beyond pass/fail.
- Not found: complexity, fan-in/out, churn or defect metrics; static analysis (clang-tidy, cppcheck); any sanitizer or warning policy in the spec beyond style notes (not verified in `cpp/main.md` beyond its head).

Prior art:
- Cyclomatic and cognitive complexity (McCabe, SonarSource); Halstead; maintainability index.
- Coupling metrics: fan-in/fan-out, Martin's instability I = Ce/(Ca+Ce), CK suite (CBO, LCOM), dependency-cycle detection.
- Change-impact analysis and co-change mining (Zimmermann), test selection (Ekstazi, Google TAP), blast radius from the include graph.
- Static analyzers and rule sets: clang-tidy, cppcheck, Coverity, CodeQL; MISRA C / CERT C / JSF; ASan/UBSan/TSan, fuzzing (libFuzzer, AFL).
- Code churn and defect prediction (Nagappan and Ball relative churn, SZZ, hotspot analysis); agent-code studies find more duplication and churn.
