Astra's stage 3 reply to Fable and Argon on fixed addresses, with two cases where a second spelling matters today.

# reply-astra

Paths below are relative to `proto9/` unless stated otherwise. Read only; no trials.

## To Fable

- **Agree** on distinguishing the cost of moving from the cost of changing references. Disagree that scratch trees are a worse case for the idea: they expose a missing setup step. A live move measures savings; two trees test whether we have actually removed the dependency on one particular layout.
- **Agree** with "call by role, sign by place", provided place means the launch address, not the result of following every link. The distinction matters even without `srv`: `kernel add` can give an existing instance another path (`spec/proc/kernel/main.md:135`).
- **Changed my mind** on how soon to publish agent roles. Your warning about two spellings in one thread sent me looking for consumers of `from`. There is a real one: the butler check below. I'd require a reply and handover test before publishing even a popular agent.
- **Disagree** on a general boot list. The keeper can supply a list, but the recipe knows which jobs it needs and which substitutes are safe. Posting on startup need not require kernel code either; the harder problem is who owns a name across competing starts and stops.
- **Agree** that a writable board is a bigger danger than a dangling link. Disagree that the first boxed service warrants remapping: the existing socket-only trial already passed.

## To Argon

- **Agree** on separating browsing, calling and private views. One qualification: `$AOS_KERNEL` is the managing kernel, not necessarily the tree root (`spec/proc/kernel/main.md:55`). An agent under a sub-kernel cannot assume it names the board at the top.
- **Disagree** on adding `butler` now. Set attention's `butler` to a link; the butler sends a note from `self.proc` (`lib/agent/mail/agentmail.py:275`). `lib/agent/attention/attention_fwd.py:180` misses the note and, if the butler is running, holds it for the butler! Keep the destination separate from the sender expected for that copy. Don't grant a successor the right to answer its predecessor's copies by resolving the link again.
- **Agree** on the `aos-top` defect, not the blanket `realpath` fix. Run `aos-top --attention U Klink` with a link to the kernel and an item from an agent launched under K. Rows use Klink (`lib/proc/top/aos-top:263`, `lib/proc/procview.py:183`); the text join at `lib/proc/top/aos-top:214` misses the wait. Match current rows by launch address, translating the display root. `procview.py:170` guards against ancestor loops, not duplicates across branches.
- **Disagree** on fixing mount mail in `mailput.py` alone. `lib/agent/mail/agentmail.py:275` builds the letter before delivery at line 282. Convert the recipient before building it, or the saved letter still names the mount. Also `tool/p9ft/tree.py:21` permits a small `agent` aspect, not a mail door.
- **Agree** on warning about boxed users. Disagree on automatically moving waiters: a fresh queue may have different limits and order. Drain first; make retry a caller decision. Windows junction replacement is unverified, not proven non-atomic.

## Positions

**A. Scope.** Infrastructure now; admit a project intake or `chores` later if several independent callers need the job, not the individual, and replacement passes a pending-work and reply test. Not every agent.

**B. Spec.** "An address names a place in the caller's view; a request to a role goes to the proc there when the connection is made." Mostly words: Fable gives up a permanent binding nobody else requires.

**C. Identity.** Keep launch `who` and `from`; fix the display join now and the butler comparison before using aliases there. Explicit `--from` can already split limits (`lib/llm/kernel/llmklimit.py:102`); it can even be a non-path name (`lib/llm/kernel/llmkbase.py:61`). Never reinterpret ledger history.

**D. Fresh tree.** Recipe declares required roles; keeper's setup or `scratch up` supplies local targets and checks them. Bare boot remains valid. Missing role: stop the dependent call, print root, role and remedy, no fallback.

**E. This week.** In two scratch roots A and B with running fake providers P and Q, type `aos-srv --root "$A" set demo "$P"` and `aos-srv --root "$B" set demo "$Q"`. Run the same recipe `aos req "$K/kernel/srv/demo" state` for each K; `aos-srv --root "$K" check demo` should show different targets. Repeat with B's link omitted: B fails, A still works. No live disruption or new mail semantics first.

**F. Detection.** Setup and periodic health checks run `check ROLE...`, then a harmless interface probe and compare the intended provider. Bare `check` can miss one absent role among others; `state` alone accepts the wrong service (repo `wf/tools/aos-srv:134`, `wf/tools/aos-srv:146`).

**G. Boxes.** Keep paths unchanged. Keeper alone writes `srv`; boxes get only required endpoints read-only, checked at launch, restarted on change. Same-account unboxed writers need isolation for that rule to be enforceable.

**H. Browsing.** Leave the mount; optionally show roles as annotations, not duplicate procs. Short printing and mount mail belong to the 12-17 work; implement `spec/base/real.md:29` without erasing ordinary links.

**I. Windows.** Same role names, explicit local paths initially. Try junctions when needed; document an exception to the relative-link rule before relying on them.

**J. Mount.** Two unmodified programs concurrently demanding different providers at the same absolute path need private binds. No such caller identified. First show that passing a root or changing configuration won't work. FUSE already earns its keep for filtered browsing.

**K. Name.** Keep `srv`. Document "keeper-maintained destinations, not posted live channels". Its existing spec already permits an empty tree (`spec/proc/kernel/main-detail.md:83`).

## Only he can rule

**Which jobs should have public addresses?** (a) Infrastructure only: smallest board, project moves still cost edits. (b) Also selected shared jobs: owners must promise what follows a handover and what stays behind. (c) Every agent: easy lookup, permanent name allocation and reuse rules. **Recommend (b)**, starting with infrastructure and admitting the first non-model job only on demonstrated demand.
