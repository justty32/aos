What the CSV trial (thinking/2026-12/23/csv-trial-1223) records, what it limits or judges, and where a decider could plug in; collected for unfix-1223, read, not run.

# CSV trial (thinking/2026-12/23/csv-trial-1223; read, not run)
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
