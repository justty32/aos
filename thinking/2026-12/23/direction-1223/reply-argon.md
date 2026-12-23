Argon's stage-3 reply on direction-1223: responses to fable and astra, positions A-K, and rulings for him.

# reply-argon

## To fable

- **Call-with-record (line 7): changed my mind.** One record (caller, tree, standard, spend, outcome) unifies caps,
measuring, debugger, and panel better than my wrapper.
- **"Look before" = admission (line 23): changed my mind (mostly).** Granting caller budget from measured remainders
fits limit/main.md:68; q771/q758 still want claim warnings on top (Q5-1c).
- **One-shot from & fsm-text (line 69): fact check.** src/fsm-text/agent/tools/ has read_file/write_file, but ask_once
uses Agent(None, S) (lib/agent/agent.py:148) and agentround.py:148-149 omits req['agent'] when self.proc is None,
logging from:"-" in the ledger. Use kernel exec.
- **Week-one cap={'out':20000} (lines 55,65): disagree.** limit/main.md:66 blocks used limits only on the next call
after overshoot; week one has no hard mid-call token cap -- disclose overshoot or cap by round/time.
- **shown->answered seconds (line 80): disagree.** Overnight delay is not 8 hours of attention (astra is right).
- **Template=behaviour & text=truth (lines 25,92): agree.** Read live edits back to versioned text before measuring.

## To astra

- **Ownership vs recipe vs call record (line 29): agree.** Separates as-kernel.md ownership, versioned recipe, and
call record for shared agents.
- **Attention code=0 & overnight (line 51): changed my mind.** Verified spec/agent/attention/standard.md:53,64 counts
code/paths as 0 chars; decisions + interruptions + sampled active minutes beat chars and raw wall time.
- **Held-out CSV & trade-off floors (lines 39,49,61): changed my mind.** Unseen cases curb Goodharting; floors on
success/grasp then cheapest (Q5-3b) beat weights.
- **Growth contract & adoption (lines 59,63): agree.** Keep I/O, allowed effects, ceilings (Q5-1b); human approves
first.
- **Inline CSV (line 37): disagree.** Tiny CSV files in scratch dirs stay simple and exercise fsm-text's real
read_file/write_file tools and isolation.
- **Caller-side stepper (line 32): agree.** Avoids blocking before_llm (which fails rounds, spec/agent/hook.md:75).
- **Line slip (line 25):** ask_once starts at lib/agent/agent.py:145 (144 is blank).

## Positions

- **A (look before / unknown):** Budget admission from measured remainders (hard rule) + claim warnings. Unknowns run
only under an explicit cap (disclosing soft overshoot).
- **B (CSV trial):** Fresh kernel-exec procs under scratch kernel, tiny CSV files in scratch dirs (in.csv->out.csv),
3-5 cases + 1 unseen x 3-5 runs, time + per-round token cap (noting overshoot), ranges + spend.
- **C (budget home):** Wrapper+hooks week one; propagated task-id in shared managers (llm-kernel, attention,
eca-kernel) long term, reserving shared allowance atomically.
- **D (one-shot):** Proc under caller's kernel (kept on cap/error, else cleaned); in-process ask_once is invisible,
uncapped, and logs from:"-" (agentround.py:148).
- **E (order & q778):** CSV slice -> extract starter set (behavioural kit) -> loose-text compiler targeting it. "Two
final things" (q778) = starter set + compiler (confirm).
- **F (mid-task cap):** Soft wrap-up/checkpoint then hard kill for batch/eval, keeping staged files and reporting
writes; pause+escalate opt-in for high-value runs.
- **G (growth):** Preserve takes/returns, allowed effects, ceilings; versioned text is truth (read back live edits
before measuring); user approves first, auto-adopt in-contract later.
- **H (success/runs/trade-offs):** Checkers now, sampled agent judges next; 3-5 runs over varied + unseen cases with
ranges; user floors on success/grasp, then cheapest.
- **I (attention unit):** Decisions requested + interruptions shown separately (not chars -- skips code,
standard.md:64 -- nor overnight wall time); sample active minutes later.
- **J (debugger & panel):** Streaming aos-top panel (deltas, rates, money, remaining budget, age) right after CSV
slice; caller-side stepper/replay next, not full tree time-travel.
- **K (measuring budget):** Separate capped budget from real work, always printed beside task cost.

## Only he can rule

1. **"Look before" (q771) & unknown costs:**
 (a) Budget admission from remainders; unknowns need an explicit cap -> fits limit/main.md:68.
 (b) Pre-run estimate gate from claims/history; refuses unknowns -> strict, slows "run first" (q772).
 (c) (a) as hard rule, (b) as warning -> safe exploration + early alerts. Rec: (c), ship (a) first.
2. **What survives growth & who adopts changes:**
 (a) Same I/O only; user approves every change -> flexible, high attention cost.
 (b) Same I/O + effects + ceilings; user approves first, auto-adopt checked changes later -> safe growth.
 (c) Optimiser alters checks and auto-adopts -> fast, risks moving goalposts. Rec: (b).
3. **Which improvement wins trade-offs (success, uncertainty, spend, grasp):**
 (a) Weighted score -> automatic, hides bad trades.
 (b) Floors on success and grasp, then cheapest (calibrate via side-by-side picks) -> clear.
 (c) Always show competing versions -> full control, drains attention. Rec: (b).
4. **In-flight cap hit mid-task:**
 (a) Hard stop (exit 5/kill), keep staged files -> exact bound, wastes near-done work.
 (b) Soft wrap-up/checkpoint, then hard kill -> salvages work, adds one knob.
 (c) Pause (sleep) and ask parent/user -> no waste, piles procs and spends attention. Rec: (b), (c) opt-in.
5. **Build order & q778/words.md confirmation:**
 (a) CSV slice -> extract starter set -> loose-text compiler (confirm two final things = kit+network).
 (b) Full starter set (templates, panel, debugger) before trials -> whole kit upfront, wrong-shape risk.
 (c) Loose-text compiler first -> demo on unproven base. Rec: (a), plus confirm words.md garbles.
