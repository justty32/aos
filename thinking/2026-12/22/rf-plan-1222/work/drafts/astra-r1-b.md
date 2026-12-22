Astra's round-one plan for rf-plan-1222, second half (sections 6-8 and order); first half in astra-r1.md.

## 6. Recorded judgments — behaviour

After 2, 4–5. Add `spec/cost/judgment/`, `lib/base/aos_judgment.py`, `test/misc/p-judgment.sh`. Use a measurer-style assessment, stored by its maker: question, ordered subjects and revisions, intended audience, exact inputs seen, judge identity and revision, method, time, answer and expiry. Reuse only matching, trusted, unexpired evidence. Decl checks a supplied local record and expected subject/context within 2 s; never asks or waits. A valid negative judgment is not a positive fit.

Keep pure ops and their exits unchanged. A separate decision algorithm signals `escalate` when unable to decide, formula then agent then user. `incomparable` remains a valid partial-order answer; a caller needing a choice may ask a separate preference question. Do not disguise invalid input or a broken program as escalation. Exit 3 means accepted, pending; do not resubmit.

Test fake records: changed inputs, audience, model, expiry, negative answer, incomparable, pending. No live calls. Actual asynchronous completion waits for error and flow rulings.

## 7. Limit judging — doc only

After 5–6. Replace the opening of Judging in `spec/impl/std/limit/main.md` along these lines:

> Judge calls one at a time in arrival order. The formula uses only limits, readings, call words and time; identical inputs give identical results. A calling algorithm may ask an agent. It must record the question, evidence, answer and consequences, and bears the cost and risk. An answer cannot waive a limit or substitute an estimate for measured usage.

Never wait while holding a resource the judge requires; forbid a judge dependent on the blocked kernel unless an independent route exists. Check existing limit tests and a dependency-cycle example. No kernel starts asking agents here.

## 8. Variables and references — behaviour, later

After 1 and a concrete consumer. Add `spec/base/path/`, `lib/base/aos_walk.py` and `test/misc/p-walk.sh` together, not a speculative runtime now. One read-only walker follows folder components then JSON keys or array indices (JSON Pointer escaping). Keep existing `FILE#/POINTER` tools compatible. A local belongs to an invocation, not the function definition.

Place follows current contents; copy fixes contents; name needs a caller-supplied mapping, not a registry. Resolve relative paths from the containing document like decl `$ref` and C quoted includes. Test equivalent packed/expanded objects, moved copies, dangling paths, cycles and root escapes. No writes or frame allocation.

## Order and stops

RF3 owns work seconds and eca readings; no change requested. RF4 owns attention readings, not human judging. Neither blocks 1–7; use their fixtures once available. RF5 remains optional; its measurer can exercise 4 and 6 without introducing policy.

Wait for `next.md` before shared writes or concurrent frame rules (concurrency), retained references or reclamation (cleanup), partial effects and pending recovery (errors), or executing relation graphs and composing calls (flow). Leave new definitions, scheduling and real judge integration for separate decisions.
