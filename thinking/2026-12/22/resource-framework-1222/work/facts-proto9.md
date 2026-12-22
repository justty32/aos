This file checks the five December 21 resource surveys against current proto9 and records the current output formats.

## Survey corrections

Relative paths are under `proto9/`.

- `limit-and-old-cost.md`: Shared table and `readings` advice still hold (`lib/base/aoslimit.py:83`, `:109`, `:129`; `spec/impl/std/limit/ways.md`, "A cost interface"). The ECA validator gives no units, but the spec defines `mem` as bytes and `cpu` as cores over the last sample interval (`spec/agent/eca/kernel/impl/main.md`, "Readings of the eca kernel").
- `llm-kernel.md`: Ledger and limits still hold (`lib/llm/kernel/llmkledger.py:11`, `lib/llm/kernel/llmklimit.py:89`). `llm presets` now prints name TAB model(s) TAB argv TAB `about` (empty if absent; model lists are comma-joined; `lib/llm/kernel/llmkconf.py:189`, `:204`; `spec/llm/kernel/main.md`, "llm presets").
- `eca-kernel.md`: Limits and ledger still hold (`lib/agent/eca/kernel/ecaklimit.py:15`, `lib/agent/eca/kernel/ecakledger.py:14`). Outside K, `eca peek usage` shows `agent tokens`; `aos-eca-usage` reports Claude account quota percentages (`spec/agent/eca/main-screen.md`, "peek"; `spec/agent/eca/eca-usage.md`, "Output of eca-usage").
- `attention.md`: `readings` is one JSON line of persisted totals plus current waiting asks; `limit status` prints number TAB rule JSON TAB `used N` or `judged a call` (`lib/agent/attention/attention_calls.py:240`, `:261`). Used limits sum `in`/`record` rows: UTC day, retained rows since start, or all retained days. `tr_chars` uses the translation ledger; only `day` filters by time (`lib/agent/attention/attention_queue.py:100`, `lib/agent/attention/attention_core.py:47`, `lib/agent/attention/attention_fwd.py:69`). Duplicates reaching dedup are not charged again; a replacement note is charged without credit for the old note (`lib/agent/attention/attention_calls.py:104`, `:119`).
- `proc-and-agent-usage.md`: Namespace ceilings and `tokens -j` still hold (`spec/proc/ns/main.md`, "mem and cpu: usage limits"; `lib/agent/agentusage.py:53`). `usage` is saved and restored in `X/agent/save.json` (`lib/agent/agentsave.py:43`, `:75`, `:94`). An exit-0 readable reply counts even if a returned image is rejected (`spec/agent/image/image-gen.md`, "Returned images that are rejected").

## Exact shapes

- Shipped limits row (`lib/agent/attention/limits.json:1`):
  `{"cost": "chars", "who": "each", "per": "call", "max": 500, "then": "warn"}`
- Recorded LLM row (`/home/guanyu/aos/run/root/kernel/procs/llm-local/llm/ledger/2026-12-21:1`):
  `{"t": "2026-12-21T03:11:11Z", "from": "alt", "preset": "work", "model": "smart-good", "in": 28, "out": 189, "sec": 3.915, "rc": 0}`
- Recorded ECA row (`/home/guanyu/aos/run/root/kernel/procs/eca-kernel/eca-kernel/ledger/2026-12-22:1`):
  `{"t": "2026-12-22T00:08:57Z", "from": "/home/guanyu/aos/run/root/kernel/procs/repo-aos/kernel/procs/alt", "cli": "claude", "how": "turn", "wait": 0.0, "sec": 8.817, "mem_peak": 142573568, "cpu_sec": 0.124, "rc": null}`
  Only a granted, never measured slot adds `"measured": false` (`lib/agent/eca/kernel/ecakledger.py:24`).
- Attention success first line, reconstructed from `/home/guanyu/aos/run/root/kernel/procs/user/attention/ledger/2026-12-18.jsonl:10` and `lib/agent/attention/attention_calls.py:94` (live stdout UNVERIFIED):
  `cost {"chars": 2, "lines": 1, "terms": 0, "figures": 0, "options": 0}`
- `agent tokens -j` fresh-state line from `lib/agent/agent_state.py:79` and `lib/agent/agentusage.py:53` (live stdout UNVERIFIED):
  `{"last": null, "total": {"calls": 0, "known": 0, "in": 0, "out": 0}}`

Image-gen copies non-null upstream `tool_usage` to `usage.tool_usage` if base token usage is accepted. It is not added to model `in`/`out`; `cached` and `cache_read` are model cache counts. No new LLM ledger or agent total keys; raw agent `last` can retain it (`lib/llm/openai-image-gen:67`, `lib/llm/kernel/llmkledger.py:11`, `lib/agent/agentusage.py:23`, `:39`).

## Spec quotes

`spec/impl/std/limit/main.md`, "Cost is the difference of two readings":
> Cost is a later reading minus an earlier one.
>
> Each cost keeps its own unit; do not combine costs into one number.

`spec/impl/std/limit/ways.md`, "A cost interface" (advice per opening):
> An object can report readings by answering `readings` with one JSON line on stdout: keys name readings; values give numbers so far.
>
> Cost between two moments is the difference between two answers. Subtract numeric readings; a nonnumeric reading defines how to compare two values.
>
> Reported readings are unverified.

`spec/agent/attention/main.md`, "status":
> `U attention limit ls|status` and `U attention readings` are the calls of aos-spec/impl/std/limit.

`spec/agent/attention/main.md`, "ask and notify":
> On success stdout holds `cost {...}` (what the item costs to read, as JSON), zero or more `note <name>: ...` lines, one line with the user-state, how many wait and how long an answer usually takes, and last the item's id.

`spec/base/main.md`, "The seven base operations":
> stat, read, write, create, remove, wstat, exec.

`spec/agent/compact/impl.md`, "Time limit before the model call":
> The 300 cannot be changed; the llm limit is the one in force when compact is accepted, and the budget is fixed then (a later `agent llm timeout` does not move it).

`spec/llm/impl.md`, "When drawing fails":
> Do not add the image generation tool's usage to `in` and `out` in the reply's `"usage"`; put it unchanged under another key in `"usage"`.

## Removed cost system

No legacy hits in the inspected surfaces (`lib/base/cmd/aossubcmd.py:4`, `lib/base/cmd/aosops.py:12`, `lib/base/aosmt.py:6`; `spec/base/index.md`, "base: contents"; `spec/agent/eca/main-screen.md`, "The screen's slot"). UNVERIFIED: exhaustive hits for `aos cost`, `.cost`, `.aoscost`, `.aos/cost`, `AOS_OP=cost`, and exhaustive spec quote coverage; only targeted listings and reads were available.
