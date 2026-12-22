fable's round-1 vision for T4 of resource-futures-1222: what the resource framework sees when an agent writes C code, on one module and on the whole codebase.

# T4. Code impact

All figures are made up. proto9 has no C today; the scenes assume it does. C has no modules, so a module here is a folder and its one public header, as the C++ spec already says.

## 1. Scenes

**Before the job, Monday 09:30.** Two jobs of the same size on paper. One adds a field to the record in `mailbox`: 1,900 lines, its header included by 11 modules, 3 of them reaching into its private parts; past changes there dragged along 2.6 other files each. Forecast: 6 files, 240 lines, 35 minutes, 0.3 chance a test elsewhere breaks. The other lands in `fmt`, which nobody includes: 1 file, 10 minutes. The first goes to a strong agent with a reviewer, the second to a cheap one. Where a job lands decides, not its size.

**The diff, 10:20.** The agent delivers; tests show 0 new failures. The reading before and after: 210 lines added; pointer uses with no check in sight 14 to 23; two new includes, one of another module's private header; one function grown from 40 to 96 lines; 2 unused variables; 18 lines copied from a neighbour. Nothing is broken today. The private include and the unused variables are tool-proven, so they go straight back to the worker (3 minutes). The long function is the lead's call: split now for $0.40, or record it as owed.

**What if, Wednesday night.** On the idle local model (T3). `mailbox` has three standing "what if" requirements the lead wrote: a new record field, a second storage backend, mail larger than memory. An agent tries each in a scratch copy and throws the result away. The field: 2 files, 30 lines, 6 minutes, no test broke. The backend: 14 files, 900 lines, gave up at 50 minutes. A month ago the backend took 9 files. Structural strength is not a property of the code; it is the price of named changes, and here it is rising.

**The module's weight, Friday.** `util` is 4% of the lines, included by 31 of 38 modules, and part of 40% of all changes. Each change to its header rebuilds everything and reruns 2,800 tests. Priced with this month's inputs: 5 hours of test time and $22 of agents rereading it. The framework offers a split into three, forecast to pay back after about 15 changes. An offer, not an act.

**Thirty days later.** Of the lines agent A wrote last month, 34% have been rewritten; of B's, 9%. Two bug fixes trace back to A's diffs, both of which passed their tests. Those become `escaped` rows in A's record for C work (T2). The measures are scored too: here, unchecked pointer uses predicted later fixes and function length did not, so length is demoted to information.

## 2. Types

A state reading belongs to a subject at a revision (function, file, module, codebase). A diff's impact is the difference of two readings.

- **`code.size/v1`**: gauges `lines`, `functions`, `longest_fn`, `branches_max`. A tool counts. To tokens and time: what any future reader pays per read.
- **`code.safety/v1`**: gauges `unchecked_ptr`, `ptr_arith`, `casts`, `unbounded_calls` (the `strcpy` family), `unpaired_alloc`, `warnings`; counters from test runs `sanitizer_faults`, `fuzz_crashes`. Compiler, analyzer and sanitizer measure. No hub by itself: it is evidence for a risk, priced only as chance times failure price (T2).
- **`code.tidy/v1`**: gauges `dead_stmts`, `unused_vars`, `unused_fns`, `dup_lines`. Tools measure. To tokens: a dead line is read again by every agent that opens the file.
- **`code.coupling/v1`**: gauges `fan_out` (modules it names), `fan_in` (modules naming it), `reach` (modules a change to its header can touch), `private_uses` (others' private names used), `cycles`, `globals`. Measured from the include and symbol graph. To time through `reach`: tests to rerun, files to reread.
- **`code.change/v1`**: the price of one requirement. `files`, `modules`, `lines`, `agent_sec`, `broke` (tests broken on the way); label `scenario`. Measured when a real or trial change is done, estimated before. To time and tokens, then money.
- **`code.history/v1`**: counters `changes`, `fix_changes`, `dragged_files`, `rewritten_lines`. Measured from version history.

Compare is field by field in every type; better on one field and worse on another is `incomparable`, and so are two different scenarios, or two modules of different kinds (a parser is allowed more branches than a table). Limits are the existing mechanism: today's 900-line rule is already a ceiling on `code.size`.

## 3. Measured and estimated

Measured, and better than anywhere else in the framework: every count is a pure function of a revision and a tool version, so it can be repeated and cached. Also measured: tests before and after, sanitizer faults, history.

Estimated: how many defects a change carries, what the next requirement will cost, whether a split pays back.

Correction: the forecast made before a job is joined to the change that landed. A real requirement is checked against the nearest "what if". A later fix is traced back to the change that introduced the line, a late outcome for that change and its author. Each measure is rated on whether it predicted fixes and change cost in this codebase; those that do not stop gating anything.

## 4. Strains

- **Signed differences.** A diff can lower a gauge. A cost below zero is a benefit, and today's stats have no word for it.
- **Owed, not spent.** The long function costs nobody today; future readers pay. The books hold spend, not debt and its interest. (T1's teaching and T3's keep-alive are the same shape reversed.)
- **Not additive.** `fan_in` and `cycles` are facts about a graph. The codebase's reading is not the merge of its modules'; it is measured at its own boundary, as networks are in T2.
- **Two subjects.** "This module's weight on the codebase" is a relation. An assessment has one subject.
- **Baselines by kind.** "Too many pointers" depends on what the module does. Something must say which modules are comparable.
- **Measures as targets.** An agent told to cut branches will produce meaningless helper functions. Agents optimise what is counted faster than people do. Only change cost and later fixes are hard to fake.
- **Tool versions.** A new analyzer changes every count; that is a new `epoch`, on every module at once.
- **The subject fits, for once.** `{object, op, rev}` is exactly a module at a commit.

## 5. Forks

**F1. Does a worse reading stop a change?**
- Fixed ceilings for every module, as the 900-line rule does now.
- **A ratchet: a change may not leave its module worse than it found it, unless the lead signs a recorded exception; hard stops only for what a tool proves (sanitizer fault, new warning, private include) (my pick).**
- Report only.

**F2. How is structural strength found out?**
- Static counts only: cheap, and easy to game.
- **Standing "what if" requirements for the few modules many others depend on, tried by an agent in a scratch copy at night (my pick).**
- Wait for real requirements and measure those.

**F3. May the system spend on clean-up unasked?**
- Only when he asks.
- **Offer a clean-up when its forecast pays back within the jobs already planned; he or the lead says yes (my pick).**
- A standing share of code spend, taken without asking.
