Fable draft of journeys-1224, written before the user's 16:10 rule: small resources invented for one Go program, their caps and shares.

# budgets: resources invented on the spot (journeys-1224, second idea)

Every number here is an estimate, for magnitude only; nothing was run.

## 1. Conclusion (five lines)

1. An invented resource is four things: a counter, a cap for the whole program, shares handed down to modules, and what happens at the cap. One line declares it. It is his taste turned into a number an agent cannot argue with.
2. Two families. **Static** counters are read from the source in seconds and are exact (pointer sites, fields per struct). **Dynamic** ones are measured while running (stack, allocations, time) and mean something only per named test scenario with a fixed input.
3. Three kinds, and the kind decides the rest: **fence** (no price, never traded: `unsafe` = 0), **priced** (a chain leads to his minutes and bug risk, as a range), **taste** (converts only into "fits his habits").
4. Shares: a floor per module, the rest by importance (his tick, three levels), a reserve he holds. Each resource says its direction: a **power** (important modules get more) or a **shortcut** (they get less). At the cap the agent gets the same ordinary refusal as a refused model call: a reason and the open doors.
5. Every counter moves the problem next door and every budget costs his attention: pair each with a neighbour, show the counter diff beside the code diff, at most five blocking budgets, each with a review date. No kernel work: a file beside the code, small scripts, one statement line.

## 2. Pictures

**P1. The layers**
```
 BASIC FOUR     his minutes | agent work | money, quota | time
                    ^ ranges, lossy           ^ direct: ms, bytes
 MIDDLE STOCKS  understandable | coupling | safety | habit fit
                    ^ "stands for"            |        # # fence:
 INVENTED       static: ptr sites, fields, | dynamic: stack, # a wall,
 COUNTERS       deps, globals, any         | allocs, ms      # no arrow
```
Caption: static counters reach the basic four only through a middle stock; dynamic ones convert directly (time, memory, machine money).

**P2. Static catalogue for Go** (kind F/P/T; dir: + important modules get more, - less, = whole program)

| counter | counted by | stands for | kind | dir |
|---|---|---|---|---|
| stored pointers (`*T` fields, package vars) | go/ast StarExpr | long-lived aliasing | P | + |
| pointer use sites (`&x`, `*p`, `== nil`) | go/ast, go/types | nil and "who else holds it" | P | + |
| pointers in exported signatures | go/ast | aliasing across a module wall | P | - |
| fields per struct (nested ones flattened) | go/ast StructType | what he holds in his head per thing; copy size | T | + |
| goroutine starts (`go` statements) | go/ast GoStmt | concurrency to reason about | P | + |
| exported names | go/ast IsExported | surface to remember, promises | P | + |
| direct dependencies | `go list -m` | update minutes, supply chain | P, new = one tick | = |
| import edges between own packages | `go list -json` | coupling | P | - |
| package-level variables | go/ast | hidden coupling | P | - |
| ignored errors; `panic` calls | errcheck; grep | unhandled and crash paths | P | - |
| values that escape to the heap | `go build -gcflags=-m` | allocations to come (bridge to P3) | P | + |
| `any`, `interface{}` | go/ast | holes in type checking | T | - |
| functions over 60 lines | go/ast | his reading chunk | T | - |
| `unsafe`, cgo, `reflect` | grep imports | memory safety, unreadable flow | F = 0 | - |

Caption: each is a script of 10-40 lines printing `module count`; all together under ten seconds. A pool (100 sites) has shares; a per-item limit (12 fields a struct) has exceptions instead.

**P3. Dynamic catalogue: measured per scenario**

| measured | how in Go | noise | cap means |
|---|---|---|---|
| stack bytes of a call | frame size per function from the compiler listing (exact, static) x depth reached; `debug.SetMaxStack` in the test makes a hard cap | stack grows in doublings from 2 KB: coarse | deepest call in scenario S stays under 64 KB |
| heap allocations and bytes per call | `go test -bench -benchmem`; `testing.AllocsPerRun` in a test | near zero | allocs per call in S at most N |
| goroutines alive at the end | `runtime.NumGoroutine`, pprof goroutine profile | zero | none left over (a fence) |
| time per request | benchmark ns per op, compared with a baseline | 5-20% | no worse than baseline + 20% |

Caption: a cap on a measured thing is a line "scenario, input, limit"; without the scenario it says nothing.

**P4. Conversion chains (honest ranges)**
```
 ptr use site --> "nil? shared?" 5-30 s each on first review
              --> 1 bug per 50-300 sites, 20-120 min each    [weak]
 goroutine start --> 10-60 min of reasoning; a race: 1-8 h   [medium]
 dependency   --> 5-30 min a year + a tail risk with no price
 struct of 25 fields --> he rereads it at every use          [taste]
 allocs, ms, stack --> machine time and memory directly;
                       a stack overflow on hostile input = a crash [fence]
```
Caption: 100 pointer sites = about 10-50 of his minutes plus 0.3-2 bugs: enough to rank, not to sum.

**P5. Shares: static by who owns the lines, dynamic by who is on the path**
```
 STATIC ptr-sites cap 100               DYNAMIC scenario "parse 10k lines" 30 ms
 module imp | by size | floor 8 + imp   path     imp | share (own time, pprof)
 core    3  |   30    |  20             parse     3  | 14 ms
 store   3  |   20    |  20             store     3  |  8 ms
 cli     2  |   17    |  16             report    1  |  3 ms
 report  1  |   23    |  12             GC, runtime  |  2 ms (nobody's)
 util    1  |   10    |  12             reserve      |  3 ms
            he holds 20
```
Caption: by size pays for bloat; floor + importance + reserve is the default. A dynamic budget is split like a game's frame time, and shared costs get their own line.

**P6. Ledger and refusal**
```
 ptr-sites cap 100 used 71 reserve 20  review 01-07
  store 21/20  +1 from report (12-24, "tx handle")   util 14/12 OVER
  neighbours: interface values +9 this week (!)
 $ budget check        (agent runs it before handing in)
 REFUSED ptr-sites store 21/20 kind=priced, nothing was changed
  doors: 1 redesign (value receiver, return a copy)
         2 borrow: report uses 5 of 12; up to 3 automatic, logged
         3 reserve: one tick from him, one line of reason
         4 trade: +2 sites for 1 test on the nil path (a rate he wrote)
         5 hand in; the overdraw shows red on the statement
```
Caption: the same shape as a refused model call; a fence shows only door 1 and "ask him".

**P7. Birth and death**
```
 born:  one line {name, count or scenario, cap, kind, dir, split, reserve, at_cap, why, review}
        by him, or proposed by an agent in a hand-in (one tick)
 lives: one statement line:  ptr-sites 71/100 (store +1 lent, util over 2)
 dies:  at the review date if it never passed 80% or refused nothing
 limit: at most 5 blocking, 10 shown; a new one replaces an old one
```
Caption: a budget of budgets; each live one costs him about 1-3 minutes a week.

## 3. Worked examples

**E1. His numbers, checked.** Ten pointer variables, a hundred use sites. Idiomatic Go uses pointer receivers and `*T` parameters freely: a 3,000-line program has an estimated 60-200 pointer-typed declarations and 300-800 uses if everything counts. His caps work with a narrow rule: "pointer variable" = a **stored** pointer (struct field or package variable), "use" = an explicit `&`, `*` or nil comparison; receivers apart. Then 10 and 100 are tight but reachable. The counting rule is the real design. For an existing program: run the counter, cap at today's count, then lower it.

**E2. Fields per struct.** Limit 12 per struct, `core` may hold two exceptions, the others none. `Config` reaches 19. Doors: split it into three, or spend an exception. Gaming: nested structs (count flattened) or a `map[string]any` (the `any` counter is the neighbour).

**E3. Stack, a run-time budget.** "Scenario: parse the 10,000-line fixture; no goroutine stack over 64 KB." The recursive parser has a 240-byte frame; at depth 40 that is under 10 KB: passes. A hostile input nested 100,000 deep would need 24 MB. The scenario is a sample, not a proof, so the worst case needs a static fence beside it: "no recursion over input-sized data". Two inputs (n and 10n) give a slope ("at most 2 allocations per line") and catch quadratic growth.

**E4. Power or shortcut; importance twice.** Goroutine starts: cap 6, all to `core` and `store` (a power, gathered where he reads closely). Package variables: `core` 0, `cli` 5 (a shortcut: the centre is cleanest). Pointers are both: inside a module +, in exported signatures -. For dynamic budgets importance appears twice: the important **scenario** (the hot path) gets the tighter cap, and inside it the module doing the real work gets the larger share.

**E5. Gaming in one diff.** `ptr-sites -12`; beside it interface values +9 and a 2 MB struct now copied by value. The aliasing moved, and a copy was added. Guards: a neighbour counter, a dynamic budget (it catches the copy), the counter diff printed above the code diff.

**E6. The journeys.** When he types himself a budget only warns. In journey 4 the mud round is counted but uncapped; each sculpting round caps at the current count minus 20%.

## 4. Analogies (steal; where it went wrong)

- **ulimit, quota**: soft limit warns, hard refuses, a child only tightens. Wrong: nobody says who owns the limit.
- **Linter thresholds**: ready counters. Wrong: one threshold for all code, `nolint` the only door.
- **SRE error budgets**: a budget is to be spent; at the cap the policy changes. Wrong: the target gets renegotiated.
- **Game budgets**: polygons by importance on screen (hero 50,000, crowd 2,000), frame time per subsystem, the lead holds a reserve: his idea exactly. Wrong: set once, soon stale.
- **MISRA**: fences (no dynamic allocation, no recursion), deviations written down. Wrong: 150 rules, paperwork.
- **Rust `unsafe` counts**: gather the danger in one audited module. Wrong: it moves into dependencies.
- **gofmt**: taste a tool can settle needs no budget.

## 5. What this asks of aos; what not to build

- Smallest mechanism, all in the project's tools: one declaration file beside `go.mod` (budget lines, scenario lines, importance ticks); counter scripts printing `module count`; a `budget` command that runs them (static on every hand-in, dynamic with the tests), prints the ledger and exits with the refusal of P6; one statement line per budget; agents run it before handing in and attach the counter diff.
- Not to build: a resource type in the kernel, an algebra of kinds, conversion into dollars or minutes, an auction between agents, checks while he types, a budget without a review date.

## 6. Uncertain, needs an experiment

- Does a pointer count predict his review minutes? Ten diffs: counter change against minutes. Expect weak for use sites, better for stored pointers.
- Does a capped agent write better code or displaced code? One task with and without; he picks blind.
- Time on a shared machine may be too noisy to block on.
- The exact reading of frame sizes and stack figures should be checked against the Go version in use.

## 7. Decisions for the user

**D1. Who says a module is important?**
- [ ] I tick three levels; the tool suggests from fan-in (recommended)
- [ ] Derived only (fan-in, how often it changes)
- [ ] No importance: a floor each, the rest on request

**D2. At the cap, what may an agent do without asking?**
- [ ] Redesign, or borrow up to 3 from a sibling, logged (recommended)
- [ ] Redesign only; anything else asks me
- [ ] Overdraw and mark it red

**D3. How do invented resources start?**
- [ ] Counters on a program I already have, show only; caps after I see the numbers (recommended)
- [ ] Three caps at once: stored pointers, fields per struct, allocations in one scenario
- [ ] Agents propose, I tick; at most five blocking
