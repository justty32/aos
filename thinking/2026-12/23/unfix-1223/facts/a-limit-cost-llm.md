This file lists places in limit, cost, llm and claim specs and their code where one policy is fixed (collected for unfix-1223).

Paths: S=proto9/spec, L=proto9/lib, K=L/llm/kernel. "impl" = the text says it is only the standard implementation; "spec" = binds every conforming one. kern = write your own llm kernel. No = not changeable.

## Fixings, most important first

|id|where (spec; code)|quote / constant|chosen today|change today|default/ours?|kind|
|--|--|--|--|--|--|--|
|1|S/llm/kernel/main.md:130; K/llmkline.py:161|"first-come, first-sent"; no priority|FIFO queue; hard-wired in code|manual `move_to` only; else kern|spec|P|
|2|S/llm/kernel/hook.md:52, :24; K/llmkbase.py:12 EVENTS|"hooks can block but cannot change arguments"; only `before_call`|no hook can pick model, reorder, delay, or see the result|no; kern|spec|P (content privacy part S)|
|3|S/llm/costs/price.md:13; tokens/readme.md:23|`A = (in*price.in + out*price.out)/1000000`|money = in+out only; no cache read/write price, though ledger records both (tokens.md:26) and readings drop them (tokens.md:60)|no; new price/type format|spec of `llm.price/v1`|P|
|4|S/llm/kernel/impl/main.md:55-61; K/llmklimit.py:11-13|KIND running, calls, in, out, sec, stdin|closed set of readings, windows, actions; no money, no reader-supplied reading; unknown name breaks the table|no; kern or hook|impl|P|
|5|S/impl/std/limit/main.md:56, :68; L/base/aos_limit.py:6; K/llmklimit.py:13|`then`: wait, refuse, warn; used "`refuse`, not `wait`"|3 actions; no degrade/ask/queue-until-reset for day limits|no; hook can only block|impl|P|
|6|S/impl/std/limit/main.md:81; K/llmklimit.py:101-102|"refuse all calls covered by limits until it is fixed"|one bad row stops every call|no|impl|S (scope is P)|
|7|S/llm/kernel/impl/main.md:76-79; K/llmkpick.py:178-183|"first model not blocked"; "never picks a model on its own"|fallback = list order, on limit refusal only; not on failure, price, load|preset order; else kern|impl|P|
|8|S/llm/kernel/main.md:170|"return 1 immediately without requeueing"|no retry/failover by the line, even on "too fast"|no (another llm behind a name may retry itself)|spec|P|
|9|S/llm/kernel/main.md:133; K/llmkline.py:90|"Waiting calls have no timeout."|wait forever; caller cannot say a deadline|caller disconnects; `drop`|spec|P|
|10|S/llm/kernel/impl/main.md:111; K/llmkline.py:151-160|`each` wait "holds up the calls behind it too"|head-of-line blocking across callers|no; kern|impl|P|
|11|S/llm/main.md:62; kernel/main.md:94|"there is no streaming"|one complete reply|no|spec|F|
|12|S/llm/kernel/main.md:67, :99; K/llmkconf.py:265-266|"There is no default model."|every call names a preset or model|presets/fsm files; no default setting|spec|P|
|13|K/llmkbase.py:13; K/llmkconf.py:67|`LIMIT = 2`|2 concurrent sends|`conf.json` "limit"; `running` row; conf read only at part start|impl, "ours"|P (changeable)|
|14|K/llmkbase.py:14; K/llmkconf.py:153; L/llm/oaicli.py:277, :15|`MODEL_TIMEOUT = 300`; `--timeout` 120; `CONNECT_TIMEOUT = 10`|model cut times; not per call via kernel flags|per model "timeout"; openai `--timeout`; connect: no|300 "ours"; 10 in S/llm/impl.md:38|P|
|15|S/impl/std/limit/main.md:103; K/llmkused.py:14|"One UTC day"|day window is UTC; no hour/week/sliding window|no|impl (ways.md:63 argues it)|P|
|16|S/llm/kernel/tokens.md:84; impl/main.md:104; K/llmkused.py:57|"taking `in` and `out` as 0"|unreported usage is free for `in`/`out` limits (conversion instead refuses, tokens/readme.md:25)|limit `calls`|spec (totals), impl (limits)|P|
|17|S/impl/std/limit/main.md:63; ways.md:61|"Ask no model and use no randomness"|judging cannot consult an agent or person|hook may block only|impl|P (predictability)|
|18|S/impl/std/limit/main.md:69, :67; K/llmklimit.py:14|"not estimated future usage"; `KNOWN = ('calls',)`|in/out/sec can overshoot (impl/main.md:72)|no|impl|P|
|19|S/llm/kernel/hook.md:69|missing hook: "let the call through"|fail open, quota hooks too|no; use limits.json|spec (from proc/hook)|P/S|
|20|S/impl/std/limit/main.md:73-75; K/llmklimit.py:57|exit 5 "will not help"|every limit/hook/drop block is 5, though day limits reset (`resets` only in text)|no|5 is impl for limits; spec for hook/drop|F|
|21|S/llm/kernel/impl/notify.md:19, :40, :46; K/llmknconf.py:11-18|5 waiting, 180 s, 5/3/10 per 600 s, 600/21600/1800/7200 s|when worker and window are told|thresholds: `notify.json`, `window.json`; which conditions, who, wording: kern|impl, defaults named|P (changeable)|
|22|S/llm/kernel/impl/notify.md:84; K/llmktell.py:12-13|`KEEP = 50`, `RETRY = 60`|kept letters, retry pace|no|impl|P (minor)|
|23|S/claim/risk.md:30|"No cost pays for it" (`never` needs consent)|one gate rule, three levels (:24-26)|names the authority only; no code found in L or tool|spec|S (levels P)|
|24|S/claim/risk.md:34|"the strictest wins"|how accepted-risk settings combine|no|spec|P/S|
|25|S/claim/write.md:13; function.md:29|absent means `owner`; "does not call it again on its own"|3 write modes; check before repeat|`write_mode`; `traits.idempotent`|spec, default named|S|
|26|S/cost/type/main.md:92; L/base/aos_stat.py:20, :320|"default timeout of 5 seconds"|type program time cap|function argument in code; no caller setting seen|default named|P (minor)|
|27|S/cost/money/readme.md:19; time/readme.md:29|"six decimal places, half to even"; `sec/3600`|rounding|no|spec|F|
|28|S/cost/money/readme.md:15|`basis` only "api"; never add to cash|2 kinds of money; subscription quota has no own unit|no|spec|F/S|
|29|S/llm/kernel/queue.md:56; main.md:145|"it does not keep the queue"; kill after "at most 5 seconds" (K/llmkbase.py:15 `KILL_GRACE = 3`)|waiting calls die on restart; sent calls are cut|no|spec; 3 s "ours"|P|

Related, outside my area or being edited by others today: L/agent/attention/attention_limit.py:6 takes `wait` as `refuse` (second copy of the table logic); L/agent/attention/limits.json holds default caps (all `warn`; replaceable per folder). L/agent/eca/kernel/ecaklimit.py also subclasses L/base/aos_limit.py (spec/agent/eca being edited; not collected). L/proc/kernel likewise not collected.

Missing rather than fixed: no producer for `llm.price/v1` (price.md:23) or `cost.hourly/v1` (hourly.md:19), so money and time cost cannot be seen today without one.

## Already done well

1. S/impl/std/readme.md:7 "Decisions about limits, costs, models, and order belong to the implementation."
2. S/impl/std/limit/readme.md:11 "The specs require none of this."
3. S/llm/kernel/main.md:48 "How to record models and change the list is up to the implementation."
4. S/llm/kernel/main.md:132 "The implementation chooses a configurable limit and decides whether to add other kinds"
5. S/llm/kernel/main.md:158 which back-end exit codes to preserve: "The implementation decides"
6. S/llm/kernel/tokens.md:68 "An implementation may enforce usage limits; it decides how."
7. S/llm/impl.md:7 "another implementation may ship other llms, choose other names, or accept other flags."
8. S/claim/risk.md:9 "does not define where accepted levels are kept, how gates are read ... or how chance and loss are combined."

Not read: S/impl/cpp, S/impl/py (language rules), S/impl/main.md counted as code style, cost/concept subfolders beyond their index, decl checkers, test files; most of K (watch, note, hold, stat) only by grep; openai-image-gen, hu, human-llm by grep.
