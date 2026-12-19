This note follows one model request through the three layers and proposes a first compiler and debugger experiment.

# Three layers, one question: why is my work waiting?

Yes, the split works. Layer 1 lets me name the operation and choose what I see. Layer 2 lets me ask who is holding it and why. Layer 3 lets me find the decision in my source that put it there, change that decision and compile again. **The missing link is from a decision in the source to a decision at runtime.**

## 1. What can I unfold?

Suppose the user sees `review report`. The author sees two agents; the person paying sees a single model allowance. All three can agree on what counts as a finished review without agreeing that it takes two agents. Tomorrow a tool could do half the work. The agreement survives if the replacement still meets it.

Give the first toolchain three distinct answers to "open this up":

- **Contract:** Which parts can I use? Select an interface at a path and word prefix. Show its effective declaration, including local overrides, and the spec for what the program promises. This is the shared view. Another team can adopt it without adopting the first team's entire vocabulary.
- **Plan:** What could this operation do? Show the composition the compiler chose, including alternatives. A hand-written program need not disclose anything below its public interface.
- **Run:** What did this occurrence do? Show the decisions actually observed, including a refusal before any model ran. A missing observation means unknown, not that a step never happened.

Fold back to the same operation and result, keeping the run's identity. Hiding a shared service must not turn one expenditure into two. Keep plans and observations outside `.decl`; this can be a tool's view, not a new base operation.

Today `--claims` and flattened declarations in the repo address the first question only. `p9ft --view` filters a tree, even lifting children past omitted parents. Neither gives the other two answers. The brief reports the installed reader predates v1. An object can expose both exec and req; calling the source side starts work, calling the proc side reaches existing work. Don't infer one from the other.

## 2. Who may let this request through?

Draw two pictures of the same objects:

```text
lifetime: root starts project and quota Q; project starts agent A and priority P
service:  A -> P -> Q -> provider       another project -> its own P -> the same Q
```

Stopping one project must not stop the other project's quota service. Conversely, putting Q under root does not make root see any calls to Q.

`proc/kernel` already manages nested lifetimes. `kernel procs` is a downward relay to a named child, not an interception point. `AOS_KERNEL` names the immediate manager. Leave both alone. An llm kernel is a proc with a different job; it need not implement process management. An agent can carry more than one role.

**Stack at the service interface.** Give A the path of P in `AOS_LLM_KERNEL`. P offers the `llm call` contract A needs; its program selects the next waiting task and sends a fresh req to a configured Q. Q owns endpoint access and makes the final quota decision. Keep model options, input, usage and the original `--from` attribution intact; the latter is a label, not authority. For a first trial set urgency at P by queue number; two jobs from A can have different urgency. Never infer priority from the proc tree.

A scheduling trap: if P immediately forwards ten slow jobs into Q's FIFO, P can no longer promote an urgent eleventh. Give P one outstanding dispatch and keep the reorderable backlog at P. Choose highest priority, earliest deadline, then arrival. A sent job is not preempted. This guarantees **local** order only. Global priority across projects requires Q to choose among their pending offers. A direct path to Q also bypasses P; configured routing alone is not enforcement.

**Reply once, charge once.** Each req hop owns its final frame. Pass a lower block (5) back unchanged as the shipped llm kernel does. On full disconnect remove waiting work or disconnect downstream; do not replay an uncertain send. Closing stdin alone is not cancellation.

- Give a task one ID and each dispatch an attempt ID. Record the correspondence at the forwarding boundary, outside model input. Queue numbers restart, so scope them by endpoint and start. Today no common ID joins the ledgers; don't guess from times.
- P records waiting and its decision; Q records admission and provider usage. If both report 800 tokens for that attempt, the provider total is 800. Attribute a share to the project, don't append a second debit. If P also calls a model to judge importance, that is another attempt. Count human interruptions separately.
- Current token limits count completed ledger entries. For a hard cap, Q must reserve a defensible input bound plus bounded output before dispatch, atomically across projects. With 100 left, two requests bounded at 70 cannot both go. Settle against actual usage; missing usage after dispatch stays unresolved, not free. Without a bound offer a soft limit only. This is a policy for Q, not a change to every proc.

## 3. Compile a choice and find it again

Start with Python. `proto9/blueprints/example/llm-kernel.py` already connects two agents to one service with `ref`. `show` can preview the tree, but `read` cannot recover that reference from the running tree. **Two arrangements with identical proc trees can behave differently.** This gives a compiler test before building a scheduler.

- **Language:** one Python rule, "these workers share one queue." Its chosen contracts are proc management and model calls with queue control. The four v1 headers do not yet cover all of these; use the current written specs for the missing ones. This is one toolchain's selection, not a universal language.
- **Compiler:** emit a blueprint and a small source map. For each binding keep the rule's file and line, logical worker, service, and generated setting. Do not save env values or transcripts. The builder resolves paths; the compiler retains why. For a contrast keep two fake services in both plans. Bind A and B to the first; recompile with B on the second. Only B's binding should change.
- **Debugger:** start with a reverse lookup from a planned binding to its rule. Then, on a disposable tree, hold the first fake kernel, submit two labelled calls, inspect `llm queue`, move the second ahead, and resume with `go`. Set concurrency to one. The useful display is `worker B -> shared queue -> held -> rule at file:line`. Record the reorder as a runtime intervention, not a source rule. In the second plan the hold must no longer delay B. Use fresh trees: blueprint build does not rewire existing workers.

The smallest first step is the offline binding map and reverse lookup for the existing example. The queue experiment checks the explanation against a run. No real model or new kernel needed.

Natural language can propose the same Python rule. History can propose a **change** to one: repeated manual promotions of review jobs suggest a review lane. Keep the supporting episodes and a counterexample with the proposed change. Compare deadline misses, tokens and human interventions on later work. The manual path from repeated scratch setup to `wf/tools/scratch` is already an example. Neither repetition nor lower token use alone says the new arrangement is better.

## 4. One direction question, later

When history and a written preference disagree, **what should recompilation preserve?** Keep the written rule until the user accepts a change, or let repeated choices create a reversible, project-local exception that the debugger can explain. The difference is whether a habit can become policy without another conversation. The first experiment needs no decision on this yet.
