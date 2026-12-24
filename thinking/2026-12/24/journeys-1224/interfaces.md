Fable draft of journeys-1224, written before the user's 16:10 rule: interfaces the user designs as the limit on the shape of the mud.

# interfaces: the user's rule that limits the shape (addendum to clay.md)

Every number is an estimate.

## 1. His sentence is the general rule; my "frame" was one case of it

- An interface = anything the code must satisfy **whatever is behind it**. My "frame" was only the interfaces at the outer edge (flags, kept formats, the fence). He adds the inner seams between big modules. That was missing in clay.md, and it matters: with outer interfaces only, a redo is the whole program; with inner seams, one module can be re-poured.
- Interface and check are a pair: the interface is the line, an example is a point on it. An interface with no check is a wish; examples with no interface are scattered points the mud can pass by accident.

## 2. The curve

**Picture A. His minutes against what the mud may still get wrong** (2000-3000 line Go program)
```
 freedom to be wrong
 100% |*
      | *        outer edge: commands, flags, output          (10 min)
  60% |  *       kept data formats                            (10 min)
      |    *     2-3 seams between the big modules            (15-20 min)
  25% |       *  .  .  import direction, error table, 1-2 budgets (5-10 min)
      |             ^ sweet spot: 7-10 statements, 35-45 min
  15% |                  *  .  .  .  *  .  .  flat: each further interface buys little
      |                                      \  HARMFUL: 20+ interfaces = floor by floor
      |                                       \ again, and a wrong cut now frozen
      +-----------------------------------------------------> his minutes
        10      20      40      60      90
```
Caption: the first three groups remove most of the risk; past about 45 minutes he is paying design prices for mud.

- Sweet spot: 1 command surface, 1-2 data formats, 2-3 inner seams (Go interfaces of 2-4 methods, 10-15 methods in all), 1 import rule, 1 fence list, 1-2 budgets.
- Where it turns harmful: a seam is the one thing a redo keeps, so a **wrong seam is worse than none**; every re-pour is forced into the wrong shape. And at 60 minutes he has spent what the floor-by-floor design costs (about 55).
- The mud-specific trick: inner seams are cheaper to choose **after** the first casting. Pour once with outer interfaces only; the AI shows where that mud naturally splits and proposes the seams; he ticks; the second pour respects them.

## 3. What counts as an interface

| kind | example | checked without reading the code by |
|---|---|---|
| Go `interface` types, function signatures | `Store` with `Get`, `Put`, `List` | the compiler; `var _ Store = (*fileStore)(nil)` |
| package boundaries, who may import whom | `render` never imports `tracker` | a 20-line check over `go list` |
| data formats and files | the JSON written to disk | golden files; write-then-read round trip |
| command-line surface | flags, exit codes, what goes to stdout | example transcripts |
| error behaviour | no half-written file after a failure | contract tests that inject failure |
| performance limits | 10k commits in 2 s, under 200 MB | one benchmark with a threshold |
| invented budgets | at most N pointers held, no goroutine outside `fetch`, 3 dependencies, 20 exported names a package | a counter program per budget |

A budget such as a pointer cap is an interface in his sense: it says nothing about how, and limits the shape. Not interfaces: names inside a package, helpers, internal types.

## 4. Who writes, who ticks

- **He writes or dictates:** the command surface, kept data formats, the fence (exec, net, secrets, delete), the budgets. These are his needs and his taste; nobody can guess them.
- **The AI proposes, he ticks:** inner seams, import direction, the error table, performance numbers (measured on the first mud, then offered as a threshold).
- **Contract tests** are written against the interface alone, by a child agent that never saw the implementation; they must pass on a trivial fake too. This also answers "tests written by the same AI".

## 5. Seams make redo cheap; depth

**Picture B. Re-pouring behind a seam**
```
        cmd  (flags, exit codes: his)
       /   |    \
 ====Source==Store==Renderer====   depth 1: seams he ticked; contract tests hang here
   gitlog  | tracker |  render     depth 2: inside a package the AI cuts as it likes,
   [mud]   | [RE-POUR] | [mud]              shown to him only if a package passes 800 lines
 whole redo: 1.5M tokens, 10 min of judging     one package: 300-500k tokens, 3 min
```
Caption: he owns exactly the seams along which he wants to be able to throw a piece away.

## 6. What it does to the ledger

| | before code | judging after | redo unit | later change |
|---|---|---|---|---|
| outer frame only (clay.md E1) | 15 min | 42 min | whole program | 10-25 min |
| with 2-3 inner seams | 40 min | 20 min | one package | 10 min |

Today's total is about the same (57 against 60 minutes). The minutes move from judging afterwards to designing before. Better when he knows the domain, expects several later changes, or parts will be re-poured. Worse when he does not yet know what he wants: interfaces then freeze guesses; use outer only, pour, then cut.

## 7. Decision for him

**How much interface before the first mud?**
- [ ] Outer edge, kept formats and fence only (15 min); after the first mud the AI proposes 2-3 inner seams and I tick (recommended)
- [ ] Everything before any mud: outer and inner seams (40 min)
- [ ] Examples only, no stated interfaces
- [ ] No default; I choose per project
