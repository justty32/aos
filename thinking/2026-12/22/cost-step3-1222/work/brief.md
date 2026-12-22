Design brief for cost-step3-1222 (resource framework step 3: eca-kernel readings, plus the time-type fix), for fable, astra and argon.

# Brief: step 3 of the resource framework

You are designing, not writing code. Answer in English, plain and short. The user decides direction; where C/Unix/plan9 precedent answers a question, decide by precedent and say which. If something is a real direction question only the user can answer, name it as such with options and consequences; do not pick.

## What is already fixed (read, do not reopen)

- Plan, step 3: `thinking/2026-12/22/resource-framework-1222/plan.md` "Step 3" (and "Amendments", amendment 6). Design: same folder, `design.md` §3, §4 (the `--again` line), §7 (the claim example uses `eca.load/v1` and `eca.scope/v1`). Step 3 is ONLY: types `eca.scope/v1` (`cpu_usec` counter, `mem` gauge, `mem_peak` peak; the ledger's `cpu_sec` projected x1e6) and `eca.load/v1` (`running`, `mem` gauges) under `proto9/spec/agent/eca/kernel/costs/`; the eca-kernel answers `eca-kernel readings <format>` and bare `readings` exits 2 naming the formats; `cpu_usec` reads the cgroup counter only, epoch = the cgroup's life; booked CPU (rebased by `--again`) is not offered live, it stays in the ledger; tests `test/eca/stat.sh`. Step 4 (attention) is out.
- Contract (step 1, shipped): `proto9/spec/cost/type/main.md` (kinds table, type.json keys), `stat.md` (stat, snapshot, diff, readings). Lib `proto9/lib/base/aos_stat.py` (full; new code goes in new modules).
- Step 2 (shipped, the model to follow): `proto9/spec/llm/costs/` (tokens type folder with type.json, samples.json, decl/check-tokens), `proto9/spec/llm/kernel/tokens.md` "llm readings", `proto9/lib/llm/kernel/llmkstat.py`, `proto9/test/llm/stat.sh`. Its README: `thinking/2026-12/22/cost-step2-1222/README.md`.
- The user's newest direction (`thinking/2026-12/22/rf-talk-1222/README.md`, "他定的"): time and money are the bottom types, cpu/mem/net are hard resources above them; a composite is not one number; a value may carry extra keys and may expand into an object. Step 3 must not conflict with these. If it would, say so.
- No behaviour change in any existing reply, ledger, `limits.json`, exit code (plan "Ground rules").

## Facts from the code (opus checked)

- eca-kernel code: `proto9/lib/agent/eca/kernel/`. Words are dispatched in `ecakdom.py`, help rows in `ecakhelp.py`. Measuring is `ecakmeasure.py`: reads `memory.current`, `memory.peak`, `cpu.stat usage_usec` of each held slot's scope every 10 s (and when the scope line comes, and once at the end if the scope still exists). An entry (see `ecakturn.py` header) holds `scope` (cgroup folder), `usage` (slot's cpu, rebased), `base`, `mem`, `peak`.
- Scopes: eca-run starts each CLI with `systemd-run --user --scope --collect --slice=aos-eca.slice --unit=aos-eca-<n>-<pid of eca-run>` (`proto9/spec/agent/eca/kernel/impl/run.md`). After K restarts, eca-run sends `take --again` and the same scope line again: same cgroup, new slot number, booked cpu rebased (`impl/main.md` "The ledger").
- Ledger `K/eca-kernel/ledger/<UTC day>`: t, from, cli, how, wait, sec, mem_peak, cpu_sec (3 decimals), rc, measured. Spec: `proto9/spec/agent/eca/kernel/impl/main.md` "Readings", "Measuring", "The ledger".
- `systemd-run --user --scope` works on this WSL, so a test can make a real scope and burn real cpu.

## Questions to answer (each: your answer, and why, one or two lines)

1. `eca.scope/v1`: fields and kinds as the plan says? Any label (e.g. `cli`)? `compare` fields? Scalar (rf-talk: a composite is not one number)? Any `to` (e.g. cpu time to `cost.time/v1`)? Keep to the plan unless something is wrong.
2. `eca.scope/v1` snapshot: what is `series` (must survive `--again`: not the slot number), what is `epoch` ("the cgroup's life": how to tell a recreated cgroup of the same path; reboot), what is `at`? Read the cgroup fresh at the request, or use K's last 10 s reading? Which scopes are listed (held, orphan, unmeasured)? A scope that vanished between listing and reading?
3. `eca.load/v1`: one line for the whole K? Its series and epoch (gauges only)? `running` counted how (held + orphans; not the asking caller)? `mem` from the same fresh reads as the scope lines?
4. Ledger projection: where is it written (type readme?), is a lib function needed now (plan: "projected x1e6"), what about `mem` (ledger has none) and rebased `cpu_sec` (a ledger row is a per-run stat, never a snapshot)?
5. Spec layout: `costs/readme.md`, `costs/scope/`, `costs/load/` each with type.json, samples.json, decl/? Where the `readings` word is specified (main.md of the eca kernel, or a new branch page like llm's tokens.md)? The interface list `[{"format":...,"via":"readings"}]`.
6. **The time-type hole** (must fix in this step). `proto9/spec/cost/time/readme.md` says `sec` is "elapsed time" but its kind is `counter`, and counters merge side by side as a sum: two parallel 10 s jobs merge to 20 s. That is work time, not wall time. Unix keeps real and user apart (`time`, `getrusage`); a wait-time merge takes the max. Decide which `sec` is (or split into two fields), say how a wall-clock span is expressed (e.g. the snapshot `at` of a diff), and keep step 1/2 types and samples valid. Consider step 4 (attention: reading seconds of one person) and money conversion at an hourly rate.
7. Tests for `test/eca/stat.sh` (plan line), smallest set that proves the design.
8. Anything in the plan's step 3 that is wrong or missing.

Keep your draft under about 6 KB.
