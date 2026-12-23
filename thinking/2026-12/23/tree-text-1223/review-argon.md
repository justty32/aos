Argon's stage-5 review of tree-text-1223 (agreed.md, refusal.md, forks.md): findings, refusal-list verdict, and readiness call.

# review-argon

1. **`agreed.md` §3 (The process, as text) -- Process cannot execute as written and always halts at step 4.**
   *Wrong:* (a) Line 2 says `read_settings` reads `never contents`, yet line 5 passes `system text` without reading it, and line 3 groups all 45 nodes including 9 non-agents. (b) Line 4 stops if the forecast's high end exceeds `60k`, yet steps 5+6 worst-case is `108k-137k` (and step 5 alone plus ~`18k` prompt overhead hits `53k-61k`), and no node is "unclear" yet at step 4. (c) §3 ignores §2's default `--depth 1` and sets `0 questions to the user`, contradicting `forks.md` go-ahead #2 and §7's stop rule ("nodes he marks unclear on the rung 1 page"). (d) Step 8 drops §4's ledger check; the refusal block handles neither `stopped` (`left_behind`) nor `failed`; and "5 in a row refused by the same kernel" drops the step even on 5 `down` nodes instead of 5 equal refusals.
   *Fix:* Add `--depth` (default 1) to the process header; read `system text` only inside step 5 (`depth >= 2`); run step 4 per enabled rung with prompt overhead included (or raise the sample cap); handle `stopped`+`left_behind` and `failed` explicitly; change "5 in a row" to "5 equal refusals in a row".

2. **`agreed.md` §2 & §5 vs `facts/tree-numbers.md` -- Arithmetic contradictions and unflagged assumptions.**
   *Wrong:* (a) §5 row `+ tool 2` says `read_settings` `"returns no contents"` yet claims `"24k-32k in for the agent"` -- `24k-32k` (`95,530 B / 4..3`) includes `65,259 B` of system-text contents, whereas settings-only (`30,271 B`) is `7.6k-10.1k`. (b) §2 Rung 2 totals `95,530 B` (all 45 nodes' config + 35 system texts) with `36` answers, while omitting ~`18k` prompt overhead (`500 x 36`) from `35k-43k`. (c) §2 Rung 4 writes `"about 67k-145k hidden in each asked agent"` without noting that `67k-145k` is a mean over 33 agents (actual spread `10k-200k` per node) and that the eca/door half (`0.26M-2.6M`) is assumed, not measured (`tree-numbers.md` §6d).
   *Fix:* Change §5 `+ tool 2` to `7.6k-10.1k` (settings only) or state it passes system texts; include prompt overhead in §2's Rung 2 range; mark Rung 4's `67k-145k` as `"mean, 10k-200k spread; eca share assumed"`.

3. **`refusal.md` (Five kinds & Not refusals) -- Accept 5 kinds overall, fix three misclassifications and W2's temporary-agent gap.**
   *Wrong:* Splitting `busy` from `limit` passes the "different next move" rule (short slot wait vs quota reset/raise/shrink), so **5 kinds are sound**. Three bugs inside: (a) `busy` includes `upstream 429`, contradicting `Not refusals` six lines below (`"An upstream error or a lost reply: failed"`), and `llm` emits exit 1 for 429 (`facts/refusals.md` §1); (b) `down` includes `paused` agents, but today `agent ask` does not refuse paused agents -- it queues until timeout `124` (`facts/refusals.md` §1); (c) `down` includes `a broken limit table`, which is a broken config (`invalid`), not an unreachable target. Also, W2 asks about starting a temporary agent (`fresh` / `S agent ask`), whose timeout returns exit `124` *even if taken in* (`facts/refusals.md` §1), not exit 3; `refusal.md` omits this.
   *Fix:* Explicitly carve `429` out of `upstream error -> failed`; move `broken limit table` to `invalid`; note `ask_agent()` pre-checks `agent status` to emit `down` for `paused`; add one line on `S agent ask` exit `124` risking duplicate work.

4. **`agreed.md` §1 (`nodes.jsonl`) & §2-4 -- Over-fixed key, missing trace link, and incomplete four-bin open points.**
   *Wrong:* §1 fixes `written_at` in `nodes.jsonl` though `save.json` has no per-field write time (nearly always `null`), while omitting `call_id` (so a sentence cannot be traced to its `calls.jsonl` row and cost). Meanwhile, §1 `--view` omits `where seen` and `test`; §4 `ask_agent()` omits `chooser`, `where seen`, and `test`; §3 caps (`60k`, `900 s`, `5 in a row`) and §7's stop bar (`<5 unclear`) omit `chooser`, `where seen`, and `test`.
   *Fix:* Make `written_at` optional and add `call_id` to `nodes.jsonl`; add one compact open-points table in `agreed.md` giving default, chooser, where seen, and test for `--depth`, `--view`, `--model`, `ask_agent()`, caps, and the stop bar.

5. **`agreed.md` §2-3 & `forks.md` -- W1 model optimization, `@real` explanation, and Rung 1 preview are missing.**
   *Wrong:* W1 asks about optimizing with cheaper models, yet `agreed.md` never mentions `--model` or the three models at hand (`local` free 1-slot shared with a colleague, `luna` subscription proxy, `haiku` paid per token). Neither file explains why reading `~/aos/mnt` must cross `@real` into writable folders (`tree-numbers.md` §5), nor shows a 3-line sample of what Rung 1 actually prints.
   *Fix:* Add `--model` (default `luna`, local/haiku options) and a 4-line Rung 1 output sample in `agreed.md` §2, plus one sentence explaining `@real` read-only parsing so `forks.md` Go-ahead #1 is clear to a newcomer.

6. **`refusal.md` (`In the record`) -- Live-ask child row conflicts with `calls.jsonl` spend summation.**
   *Wrong:* Rolling an estimated `67k-145k` asked-agent child row into the parent row's `spent` (per `record-format.md`'s rule that parent `spent` includes children) mixes unverified callee spend billed to another agent with exact `--from` caller spend.
   *Fix:* Specify that the callee child row carries `paid_by` and sets `estimated: true` (and `at_least` for eca CLI usage) on the parent `ask_agent` row.

7. **`agreed.md` §7 & `forks.md` -- Attribution error and dangling reference.**
   *Wrong:* §7 row 1 states `"astra, argon: busy and limit as one"` -- false (`draft-astra` Q7 separated `BUSY` and `LIMIT`; fable and argon merged them into `no_room`). `forks.md` mentions `"a trial of three is written down for alt"` with no explanation or link, and §7 buries the stop rule (`<5 unclear on rung 1`) out of §2/§3.
   *Fix:* Fix §7 row 1 to `"fable, argon: busy and limit as one; astra: no down"`; state the stop rule in §2 under Rung 1; explain or drop the dangling `"trial of three"` sentence in `forks.md`.

Fit to show him: **no** -- fix findings 1, 2, 3, and 5 first (short text edits) so the process text runs without halting at step 4, the numbers match the facts, `429`/`paused`/`S agent ask` refusals are accurate, and he can see what Rung 1 outputs before giving Go-ahead 1.
