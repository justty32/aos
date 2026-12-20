This is (superseded 12-20, history only) opus's review of fable's plan for res-kernel-1220: verdict, issues ranked, recommended fixes, and the questions to put to him.

# res-kernel-1220 / review

← [README](README.md) | [fable](fable.md) | [brief](brief.md)

> Superseded 12-20: he threw this plan out and gave his own design (eca-llm asks the eca kernel named in the eca agent's llm line; see [README](README.md) "他的設計"). Kept as history only.


Refs checked by a sonnet against the working tree (HEAD baebd503f): all resolve; three line numbers are off by one or two (`eca/kernel/main.md:33,35` are at 32,33; the boot-shell advice is `main-detail.md:19`). Live tree only listed.

## Verdict

Sound frame, sign off with changes. §1 (spec fixes the answer, its three outcomes and its visibility, not the method) honours 「不限制怎麼找」 and 「少用環境變數」 well, and the walk is real precedent (`userask.py:20-29`: env first, then nearest `kernel/procs/user`, skips X, goes to `/`). But the plan flips the eca default from opt-in to automatic and files that under "settled"; that is the main thing he must choose.

## Issues, ranked

1. **Default flips from "only who asks" to "everyone below", called settled.** Today K counts only those who ask (`eca/kernel/main.md:33`). With way 3 every eca under root is counted: `main`, `fable`, `opus`, `astra`, `argon` (all at `run/kernel/procs/repo-aos/kernel/procs/`) and `llm-proxy`. Q4 ("voluntary, settled by aos") and Q3 ("unreachable refuses, he accepted 12-19") were answered for an opt-in world; they do not carry over. This is a direction question in disguise.
2. **`main` can be starved or stopped.** K down: every eca turn fails, the window included, and he must type a shell command. That breaks 「不把操作丟回給他」. K up but full (claude 5): `main` waits behind the agents it dispatched. A good refusal message is not enough. Either `main` and `llm-proxy` are exempt from day one (decided before step 4, not "at step 4"), or the default is opt-in.
3. **Env beats the walk, so "nearest wins" is false.** `--env` is inherited level by level (`exec.md:80`): an outer level's `AOS_ECA_KERNEL` overrides a team's own nearer `eca-kernel`, and an empty one exempts a whole subtree, not one proc. Fix (precedent: a kernel drops the inherited `AOS_KERNEL`, `proc/kernel/impl.md:38`): order own file, then walk, then env; env only for callers with no X (a shell by hand). Then exemption is the own file only.
4. **His question may mean the placement, not only the variable.** 「爲啥root kernel要有aos eca kernel」 was read as "why does root carry the env var". Under way 3, eca-kernel sitting under root *is* the binding for the whole tree. If he objected to root binding everything, way 3 repeats it in another form. The window should state this consequence in the question, not assume.
5. **Names.** `none` clashes: `slot: none` already means "no slot held" (`agentecaslot.py:71`, `main-screen.md:67`). `X/eca/kernel` sits beside every instance's `X/kernel/` folder and inside `X/eca/`, which holds runtime state (`session.json`, `slot`, `usage.jsonl`), not settings. `aosnear.py` / `near`, `own|env|above`, `spec/proc/kernel/family.md`: no clash found. Names stay his.
6. **"Removes six of eight faults" overstates.** Fault 2 (whole subtree counted) is not removed, it becomes the default; fault 8 (shut-in) gets a silent run-free hole that fable notes.
7. **Screen pane is not "stays".** `agentecaopen.py:91` copies the agent's own env value; with the walk, `slot_take`/`slot_env` must carry the resolved K. Small, but step 1 must list it.
8. **Sizes.** Step 1 touches `agentecaslot.py` (6.9 KB) and `agentecaopen.py` (7.3 KB), both near the 8 KB cap: count a split, about a day, not half. Steps 2, 3, 5, 7 are realistic. Step 6 hides a naming decision (llm's conventional name); fine as "his when reached".

## Recommended fixes to the plan

- Move "who is counted by default" and "how `main`/`llm-proxy` are exempt" into 要他裁, before step 4.
- Precedence: own file, walk, env (env for no-X callers only).
- Do not reuse `none` on the `slot:` line; pick a word that cannot be read as "no slot".
- Step 1: include the screen-pane handoff and the file splits; step 3: add "main exempt still runs with K stopped" and "env from an outer level does not override a nearer K".
- Fix the three line numbers.

## Questions for him (one box each)

1. **Where does "this subtree's eca goes to K" live?**
   - A. K's place in the kernel's proc table (the name `eca-kernel` under a kernel binds everything below): no new file; placement means binding. *(recommended)*
   - B. A small settings file per kernel level, looked up upward: his 「設定檔」 literally; can say "none" for a subtree; one more thing that can disagree with the tree.
   - C. Both, file wins.
2. **Who is counted by default?**
   - A. Every eca below a K, except named exemptions (`main`, `llm-proxy`): the 5-CLI cap holds for the whole computer; exempt ones never wait or fail. *(recommended)*
   - B. Every eca below a K, no exemption: strictest cap; when K is stopped or full, the window also stops and he has to start K from a shell.
   - C. Only ecas that say they want to be counted (today's rule): nothing can block the window; the cap covers only those who opted in.
3. **How is one proc exempted (or pointed elsewhere)?**
   - A. A one-line file in its own folder (name his; `X/eca/kernel` was proposed but is easy to confuse with `X/kernel/`): changes without a restart. *(recommended)*
   - B. Only an empty env var at start: no new name, but it needs a new exec and it also exempts everything that proc starts.
4. **Should `aos-boot` drop `AOS_ECA_KERNEL`, `AOS_LLM_KERNEL`, `AOS_USER_KERNEL` from the boot shell?**
   - A. Yes: root carries nothing it does not use; anyone relying on the boot shell must use `--env` (the live agents already do). *(recommended)*
   - B. No: a shell export still reaches the whole tree, as today.
