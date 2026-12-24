Thinker B of resource-plan-1224: one Go project walked through three ways with a ledger, every number an estimate.

# golang: one Go project walked through with a ledger

Every number is an estimate. Tokens = all tokens processed, cache reads included. Money assumes 5 USD per million tokens
(an assumption to rescale); on a subscription read it as "share of the week".

## 1. Conclusion

1. Four things flow (user minutes, tokens, money or quota, wall-clock) and two things are stored: the quality of the code and the understanding in his head. A stage spends flows to fill the stores; a poor store charges interest on every later change.
2. Same project, three ways: "he designs, AI types" costs the least money (15 USD) and leaves him understanding the most; "AI does all, he reviews at the end" costs the fewest minutes today (60) but he cannot change it alone next week; alternating rounds cost the most attention and wall-clock and give the safest design.
3. Understanding is cheap before code (a tick on one picture, 2 min) and dear after (reading code, 300 lines an hour). So the default: decisions first, on a picture; then a long unattended build; then review by picture, note and quiz, not by reading 2000 lines.
4. Each of the five quality resources has a proxy a Go tool computes in seconds, and none of them measures his head. Only the quiz and how much he rewrites afterwards do.
5. Collect first: a ledger row per stage; rewrite rate and change width from git; a five-question quiz with seconds-to-locate.

## 2. Pictures

**P1. Flows and stores**
```
 user minutes --+                    +--> code quality: structure, coupling, readable,
 tokens --------+--> [ one stage ] --+     his habits, security
 money/quota ---+                    +--> his understanding (fades in weeks)
 wall-clock ----+                              |
       ^------- every later change pays interest
```
Caption: quality and understanding are what the four costs buy, and they set next week's price.

**P2. The project as one picture, shown before any code**
```
 relnote v1.2.0..v1.3.0 > NOTES.md        about 2000 lines with tests
   cmd/relnote   flags, wiring                 250
     |         |           |                        arrows only point down;
     v         v           v                        the three never import each other
   gitlog    tracker     render
   [exec]    [net]       [file]
   450       600         400      [secret: TOKEN from env, never logged]
```
Caption: one picture holds the decisions (packages, direction, who touches exec, network, disk, secrets); a tick on it costs 2 min, finding the same in code costs 12.

**P3. Where his attention goes** (# = 10 user minutes, rounded; . = the machine works alone)
```
                 before code   build       review    | today  each later change
 (1) he designs  #######       .#.         ###       |  110        10
 (2) AI does all ##            ........    ####      |   60        25
 (3) alternate   ########      .#.#.       ####      |  136        15
```
Caption: (2) saves 50 minutes today and loses 15 on every later change: behind from the fourth change on.

**P4. The five quality resources, measurable in Go**

| Resource | Cheap proxy (tool) | What the proxy misses | Becomes later |
|---|---|---|---|
| Structure | package count; arrows against a declared layer order (`go list -json`); count of exported names; `go vet` + staticcheck findings | one giant package scores perfectly; a clean graph around the wrong idea. Go refuses import cycles, so count layer violations instead | +3 user min per exported name he must know |
| Coupling | fan-in and fan-out per package; packages touched per commit (git); share of cross-package parameters that are interfaces (`go/types`) | coupling through files, env vars, JSON shapes, globals | +4 user min and +150k tokens per extra package a change touches |
| Understandable | lines on the call path from `main` to where X is decided; function length and nesting (gocyclo, gocognit); one concept one name; **quiz**; **time to first correct edit** | text proxies measure the code, not his head; the quiz costs 3 min and a builder sets itself easy questions | locate in 1 min or in 12; decides whether he can edit alone (0 tokens) |
| His habits | profile from his own Go: error style (`%w` or sentinel), layout (`cmd/`, `internal/`, flat), naming, tests (table-driven, stdlib or testify); distance = mismatches / checks; **rewrite rate** = AI lines he changed within 7 days | copies his bad habits too; little past Go means no profile; habits move | a mismatch is a re-read; 30% rewritten = 30% of the money wasted plus his typing |
| Security | gosec, govulncheck; count of sites: `os/exec`, `net/http`, file writes and removes, secrets reaching a log; `go.mod` dependencies, direct and indirect | logic flaws; a count says where to look, not if it is safe | 2 user min per site that cannot be delegated; one miss has no ceiling (the 137 USD day) |

Caption: a proxy is a cheap alarm; the last column is its exchange rate, a guess until logged.

**P5. The attention gauge**
```
 decisions this hour [####..] 4 of 6       minutes this hour [########..] 16 of 20
 lights: ( ) answers in under 10 s on a 300-line diff   ( ) 10 approvals in a row, always the recommended box
         ( ) rewrote over 30% of last week's AI lines   ( ) quiz under 3 of 5   ( ) answers later each day
 over the limit -> the asker hears "not now": takes its recommended option if undoable, parks the item if not
```
Caption: the limits are defaults he can move; the lights show he has stopped reading.

**P6. An unattended run paced by quota**
```
 quota 100% |\__  pace = (left - reserve) / hours left
            |   \____   over pace: local free model or sleep
        30% |--------\______...... reserve kept for Monday; hard stop in dollars
            +----------------------------> 60 h     he returns to one page
```
Caption: with nobody watching, quota per hour is the scarce thing; a question is parked, never waited on.

## 3. Examples

**E1. Stage ledger, alternating way (3)**

| Stage | User min / decisions | Tokens / rounds | Money | Wall | Bought |
|---|---|---|---|---|---|
| his idea | 10 / 1 | 0 | 0 | 10 min | one paragraph: what and for whom |
| his plan | 20 / 4 | 0 | 0 | 20 | scope and three non-goals |
| his sketch | 25 / 5 | 0 | 0 | 25 | P2 drawn by hand |
| AI opinions on it | 8 / 3 | 60k / 2 | 0.3 | 5 | three risks named before code |
| AI's own plan | 6 / 2 | 120k / 3 | 0.6 | 6 | a second design to compare |
| negotiation | 12 / 4 | 150k / 4 | 0.75 | 15 | one agreed picture, interfaces frozen |
| implementation | 20 / 6 | 4.0M / 120 | 20 | 70 | 2000 lines, tests green |
| review | 35 / 5 | 300k / 6 | 1.5 | 40 | two fixes, he trusts it |
| change a week later | 15 / 2 | 500k / 15 | 2.5 | 20 | new flag, two packages touched |

Today: 136 min, 30 decisions, 4.6M tokens, 23 USD, 3 h 10. Over half his minutes go before code; nearly all the money goes after.

**E2. Three ways side by side**

| | (1) he designs, AI types | (2) AI does all, review at end | (3) alternate |
|---|---|---|---|
| user min / decisions today | 110 / 20 | 60 / 5 (honest full read: 400) | 136 / 30 |
| tokens / money today | 3.0M / 15 | 6.5M / 33 (explores, reworks) | 4.6M / 23 |
| wall-clock; he is free for | 2 h 40; 45 min | 2 h 35; 90 min | 3 h 10; 50 min |
| quiz; minutes to find a behaviour | 5 of 5; 1 | 2 of 5; 12 | 4 of 5; 3 |
| change it himself next week | yes, 10 min, 0 USD | no: 25 min + 4.5 USD | small ones: 15 min + 2.5 USD |

Who wins: least money (1). Least attention today (2), over a month (1). Most understanding: (1) for "where", (3) for "why"; (3) also when the domain is new to him, since two independent designs catch what one misses. Done before he leaves: (2), or the hybrid: six tick-box decisions on the AI's picture (15 min), unattended build, review by picture + note + quiz (25 min) = 40 min, 5M tokens, 25 USD, quiz 4 of 5.

**E3. Holiday run, 60 hours, fixed quota**

| Stage | User | Agent | Money / quota | Wall | Bought |
|---|---|---|---|---|---|
| before leaving | 15 min / 6 ticks ("tests fail twice: park", "new dependency: park") | 50k | 0.25 | 15 min | the run cannot block on him |
| the run | 0 / 0 | 40M / 900 rounds | 70% of the week, or a 40 USD hard stop | 60 h | 8 tasks done, 3 parked |
| return | 30 min / 5 | 200k | 1 | 30 min | one page: done, parked, spent, unread |

**E4. Review of 3000 changed lines made while he was away**

| Way | User | Agent | Money | Bought |
|---|---|---|---|---|
| read it all | 600 min | 0 | 0 | does not happen; he approves unread |
| layered: why-note and picture diff (10), the risky fifth: exported API, new exec/net/file sites, weakened tests, new deps (25), quiz (5); a second agent reads the rest | 40 min / 4 | 600k | 3 | trust in the risky 600 lines; 2400 booked as "unread by owner", a visible debt |

**What an agent does to spend less of him:** ask early, in one batch, tick boxes with one recommended; one picture before code; steps of at most 200 changed lines, each with a ten-line "what changed and why"; only a decision that cannot be undone may interrupt; one line of explanation before a concept new to him.

## 4. Analogies

- A loan: poor quality is the principal, each change pays interest.
- `make -j` against one reviewer: builds run in parallel, the user is a one-head disk; batch requests like an I/O scheduler.
- ENOMEM, EAGAIN: a question over budget is refused like too large an allocation; the caller copes (default or park).
- `gofmt` ended style fights by making habit a tool; a style profile is `gofmt` for one person.
- Prepaid against metered: subscription tokens cost nothing until the cap and vanish at reset; API dollars have no ceiling.

## 5. Uncertain, needs an experiment

- Every rate here (300 lines an hour, +4 min per package, quiz score against ability to edit) is a guess; three to five logged tasks replace them.
- The hybrid is untested; it may hide design mistakes the alternating way catches.
- Does the quiz save more attention than it costs, and who writes it? A fixed five ("where is X decided", "what if the token is missing", "which package for a new format", "what is written to disk", "what does it call outside") avoids easy ones.
- User minutes from shown/answered timestamps overcount when he walks away: needs an idle cut-off.
- A style profile needs enough of his own Go (5000 lines?); before that, a tick-box list.
- Where I differ from the 12-22 study: one meeting point (money or time) fits tokens, not stores. Understanding and quality need "how many later changes" as an input, and they fade; his attention has a daily ceiling and no market price. Keep four columns: when one ledger is no worse in every column, no conversion is needed; a goal picks a column only when they cross.

## 6. Decisions only he can make

**D1. Default way for a new Go project**
- [ ] hybrid: ticks on the AI's picture, unattended build, review by picture + note + quiz (recommended)
- [ ] he designs, AI types
- [ ] AI does all, review at the end
- [ ] alternate in short rounds

**D2. When the decisions-per-hour budget is spent, a new question from an agent**
- [ ] takes its recommended option if undoable and lists it in the note; otherwise parks (recommended)
- [ ] always waits in the queue
- [ ] stops that piece of work

**D3. The quiz after a review**
- [ ] try it on three tasks: five fixed questions, 3 minutes (recommended)
- [ ] only for changes above a size he sets
- [ ] no quiz; use rewrite rate alone

## 7. The three measurements to collect first

1. **One ledger row per stage**: user minutes and decisions (shown and answered timestamps), tokens, money or quota, wall-clock. Already in transcripts and queues.
2. **Rewrite rate and change width**, from git alone: share of AI lines he changed within 7 days; packages touched per change. Covers habit fit and coupling.
3. **The quiz with seconds-to-locate**, after each review: the only direct reading of his understanding.

Lint counts are cheap too, but settle at zero and say nothing.
