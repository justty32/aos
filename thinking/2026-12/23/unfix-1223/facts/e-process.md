This file records how 12-23 design questions were asked, his own words on fixing things, and where the CSV trial stops or judges (paths under repo/aos; S=~/aos/scratch).

## 1. What forces a single pick
L=me-hu-1223, D=direction-1223, F=fixed-addr-1223, A=S/<line>/ask-argon.
- D S/brief.md:28 "forks.md (the real forks for him, numbered, options and consequences, a recommendation each)"
- A-s2 (D:21, F:21, L:17) "options (a) (b) (c)… and your recommendation. Leave out what has a plain answer or a precedent"
- A-s3 (D,F,L :7) "your final position, one or two lines each"; (:19) "at most five/three questions… options (a) (b) (c), your recommendation"
- F A-s3:12 "Pick one, say what he would type and see, and why not the others first"
- L A-s2:14 "Then say which you recommend"
- thinking/2026-12/23/D/forks.md:1 "a recommendation where at least two agree"; F,L forks.md:1 "only where all three agree"
- D/forks.md:15, delegation described as a cost: "Follows: free, but callers meet different rules in different places."
- wf/workflows/common/user.md:9 "要他判斷的用選項框，一框一題"; :20 "方向裁決（擺選項與後果，他拍板）"; :21 "有慣例可循的…自己定…只問無明顯答案的方向題"
- wf/workflows/dispatch/aos-teams/08-誰做什麼.md:15 "問題與選項照發、附預設建議"; :20 "收斂成一份或幾個真正的岔路給他裁"
- same folder 09-五件常做的事.md:20 "用選項框問…不先照自己的推薦做"
Pulling the other way: F A-s2:8, L A-s2:3 "lay out real options and consequences, do not decide for him".
Nothing read asks "can this be left to the caller/kernel, or be a default?" (read: 08, 09:20, user.md, planning.md, the ask files by grep; aos-teams 02 by grep, 07 partly; proto9/spec/spec/writing.md has wording/layout rules only).

## 2. Every question (20)
Del = "each kernel/caller decides" or "both, default X" offered on his page.
| q | options 甲/乙/丙(/丁) | Del | designers | he answered |
|---|---|---|---|---|
|D1 forecast may refuse?|no/yes/each kernel|丙|甲 (all 3)|「丙 各 kernel 自己決定」|
|D2 unstoppable cost runs?|never/approved only/warn|no|none|「自由」|
|D3 who adopts growth?|him/auto if checks pass/auto, checks too|no|甲 then 乙|「自由。應該說這也算是一種cost…」|
|D4 which version wins?|one score/minima then cheapest/he picks|no|乙|「丁 不訂死」|
|D5 which attention unit?|interrupts/decisions/minutes|no|乙+show 甲|free text: 「我要花時間看、花時間想、花時間給意見…」|
|D6 cap hit mid-task?|stop/warn+wrap/pause+ask|no|乙 (fable 甲)|「丁 不訂死」|
|D7 the two final things?|set+network/a builder/other|no|甲|「甲+乙。或者說甲就是乙的一種」|
|F1 who else gets a name?|services/a few/every agent|no|甲|「甲 先只有服務」|
|F2 who makes links?|recipe/service posts/boot list/by hand|no|甲 (all 3)|「乙 服務自己掛、自己收」|
|F3 how to write the root?|full path/short form/mount|no|甲 (2)|not found|
|F4 what to try first?|scratch trees/live move|no|甲 (2:1)|not found|
|F5 show srv in mnt?|folder/no/annotate|no|none|not found|
|L1 which merge shape?|one front/queue only/keep two|no|甲 (all 3)|甲 (paraphrase)|
|L2 when merge?|now/when needed/later|no|none|甲 (paraphrase)|
|L3 name hu?|one version/forever/now|no|none (2:1 甲)|丙, hu gone at once (paraphrase)|
|L4 add me mode?|yes/no|no|none (2:1 甲)|甲 (paraphrase)|
|L5 rounds outside queue?|import/count|no|none|both: import once, then count (paraphrase)|
|E1 only background left?|answer now/wait N min/forbid|no|甲|「三題都甲」|
|E2 stopgap first?|yes/no|no|yes|「甲」(same)|
|E3 busy screen 30s?|wait/longer/leave|no (乙 = existing --a2a-wait)|甲|「甲」(same)|
Sources: D answers D/rulings.md:11-17; F1,F2 srv-self-1223/README.md:7 (name too: 「甲 就叫 srv」); L me-merge-1223/plan.md:5 and `git show a41acd00a:wf/HANDOFF.md`:40 (verbatim not found); E eca-bg-1223/README.md:44.

Counts: delegation offered 1 of 20 (D1); "both, default X" 0; designers recommended delegation 0 of 20.
- D: of the 6 with a recommendation he took it as offered in 0 (D7: 甲 plus 乙); D1,D2,D4,D6 answered by not fixing (「自由」「不訂死」「各 kernel」), D3 「自由」+trust as a cost.
- D4/D6 「丁 不訂死」: D/給他看.md lists only 甲乙丙. [U] whether the option box added 丁 or he typed it (rulings.md:7 allows either).
- A "Configurable" option existed in a draft (me-hu-1223/draft-argon.md:64 "(c) Configurable. Flexible; extra knob.", on confirm text) and did not reach his page (settled as "Stays as it is", agreed.md:45).

## 3. His words (thinking/quotes/; 原=aos-原話, ua=user-advice; § = quote number)
Not fixing:
1. §756 12-21 原/第749段起.md:11 「換算匯率就自由一點，反正如果不服氣，那就自己弄自己的…我們不管。成本這塊就隨意，因爲kernel可能是判斷後選擇是否讓他跑…」
2. §758 12-21 原/第758段起.md:4 「aos的基礎就是千變萬化隨心所欲，只要符合界面那就啥都可以」
3. §389 12-10 原/第386段起.md:7 「我其實會希望自由概念貫穿一切」
4. §385 12-10 原/第282段起.md:12 「基礎界面規範，這是蓋樓原則，是自由」
5. §160 12-07 ua/agent-第156段起.md:8 「額度這塊先只記不擋…可以加上hook機制，要擋的話自己設」
6. §3 12-07 ua/agent-第1段起.md:6 「我覺得就是預設用甲，然後可以用--xxx來設定」
7. §57 12-07 ua/agent-第30段起.md:14 「預設甲。但可以在.aosm中設置。這種東西可以通用於很多領域」
8. §173 12-07 ua/agent-第165段起.md:10 「timeout這塊我希望可以設置，預設3秒」
9. §669 12-14 原/第555段起.md:16 「應該說，這是可以調整的設定」
10. §422 12-11 原/第386段起.md:9 「各自有各自的方法，只是我們提供一個通用lib…標準規範…常用的namespace」
11. §747 12-20 原/第739段起.md:12 「aos基本上是不管這個的，這只能使用者自行處理」
12. §189 12-07/08 ua/agent-第178段起.md:11 「不管，要擋用自己的hook」
13. 12-23 D/rulings.md:21 「分這個幹嘛，不要訂死」
14. 12-23 thinking/2026-12/23/tree-tidy-1223/02-design.md:60 「以後都不要寫死，就用預設」
Complexity, his time, being asked:
15. §233 12-08 原/第228段起.md:7 「着實有些複雜…雖然效能會有損失，但是簡單」
16. §457 12-12 原/第457段起.md:4 「一次性丟出來的資訊量不會把我砸暈…資訊量*理解難易度，你得幫我控管」
17. 12-23 D/rulings.md:15 「描述要盡量簡單讓我能看懂…選項這塊最好是勾選」
18. 12-19 (quoted in thinking/2026-12/19/layers-1219/brief.md:12) 「改意思這種東西他媽的還好意思問我，媽的蠢問題」
Pulling the other way (fix it / decide for him):
19. §756 same line: 「這太自由了。kernel或一些其他想要用的人不太方便用…盡量收斂到這邊」
20. §767 12-21 原/第758段起.md:13 「的確要有強制性的一些指令…但優先級不高」
21. §512 12-12 原/第502段起.md:11 claiming an interface without meeting it 「會對整個系統帶來混亂」 (to handle later)
22. §189 「第一版eca規範，他就是純純把他當LLM接口再用，其他東西管不著」 (small first version, extensions 「有需要的話」另開)
23. 「都按推薦」/「都按照推薦」: taken whole many times (28 grep hits in thinking/quotes, not all distinct), e.g. §160, §164, §173; also 12-23 「六題都甲」「三題都甲」.
24. §164 12-07 ua/agent-第156段起.md:11 「有需要的話再去提供…以後再說」 (against building knobs early)

wf/NORMS.md: no such path, none in git history. proto8/docs/NORMS.md is proto8's design rules (header: 只收使用者親口定下的), not size rules. Size now: wf/STRUCTURE/02-結構整理原則.md:8-14 (human docs 4/8 KB; programs 900 lines/24 KB; "觸發檢視的訊號、非硬性上限" :14, vs "超了就拆，不留超標" :8), AGENTS.md:20, common/user.md:74, tidy/content-trim.md:79. No general "keep it simple/few settings" rule found (grep only).

## 4. CSV trial (thinking/2026-12/23/csv-trial-1223; read, not run)
Parts: worker.toml (source, model, tools, task; unknown keys refused trial.py:47-48); cases/ (4, one `unseen`); trial.py runner; agentcall.py `call_agent`; tree.py scratch tree+llm kernel; table.py; check_rows.py; llm.conf.json (fake/luna/haiku, kernel limit 8). Run: `csv-trial [run|restore|show] [--runs --jobs --deadline --max-model-calls --max-total-calls --unseen --fake]` (trial.py:12-29).
Per call, one JSON line in calls.jsonl (agentcall.py:123, :195): id, started, source, model, tools, task, labels(case,run), folder, outcome (answered/deadline/max_model_calls/model_failed/start_failed), ended, answer, seconds, model_calls, tokens_in/out, calls_without_usage, check. Not history or tool use (notes.md last lines); no money.
Limits/decisions already there:
- runs 3, jobs 3, deadline 120 s, 12 calls/agent, 100 total: trial.py:19-23 (flags)
- per-agent llm limit row `calls, per run, then refuse`: agentcall.py:55
- start gate `sent < max_total_calls`: trial.py:121; unknown count booked as the cap: :134-135
- tokens measured only (README.md:66, waiting on his budget ruling)
- fixed: ready wait 30 s agentcall.py:139; booked wait 5 s :83
- "unusable run" (interrupted, not all run, or >50% failed): table.py:115-124
- keep rule: more seen passes and unseen not worse; or same per case and ≥10% fewer tokens: table.py:142-161 (in code, no flag)
- 95% Wilson z=1.96: table.py:23-24; overlap only warns: trial.py:162
Where a decider could plug in:
- `run_cli(caller=, tree_factory=)` trial.py:234 (Python only): wraps every call
- before each start: trial.py:121
- `check=` callable on call_agent: agentcall.py:102-103, :190 (judge a result)
- `_add_limit` row / llm kernel limits: agentcall.py:52-59
- keep or not: `judge()` trial.py:139 → `table.decide` :142
No decider/hook option on the command line.

Not read: draft/reply files beyond grep; fixed-addr/me-hu S/mk and page scripts beyond grep; aos-teams 07 mostly; quotes searched by keyword, not read through.
