Three-way reading of lua-base-1224: where fable, astra and argon agree and differ on a Lua or Python base for aos, the final conclusion, and the decisions for the user.

# lua-base-1224: three-way reading (fable, astra, argon)

**Process.** Fable (three drafts), astra (a GPT-family model) and argon (a Google model). The outside parties got one text with background
and question and answered without seeing any draft (62 s, 67 s). Then each answered the others' conclusions point by point (19 s, 31 s), and
a fable reader did the same with both outside drafts. All answered. Limits: the outside parties saw fable's merged conclusions, not its drafts; both are agents that work on aos,
so they are independent of these drafts but not of the project; the fable reply was written before the outside replies of round 2 were read.
Nothing was run or measured: every speed figure is an estimate.

## 1. What all three agree on

- Do not replace the path tree as the base. Keep the names; let a live object stand behind a name where that helps.
- What the two worlds share is small: list, read, write a whole value, and one request (argv and stdin bytes in, output and exit code out).
- JSON Schema describes the shape of values and arguments (and gives help and tool definitions). It is not the object model: it says nothing
  about streams, lifetime, permission or running.
- The counterpart of an executable folder is a module you can load; the same folder can offer both ways in (`.exec` beside the module).
- Files on disk are what a restart starts from; no saved heap is ever needed to bring an agent back.
- Python first, Lua only later on a shown need. No port of the 300 existing modules.
- One shared process means one shared crash and no `bwrap` wall inside it. Untrusted agent code keeps its own process.
- FUSE is for looking. (Argon first wanted it as the bridge and changed its mind: a server on a `.sock` file already does that.)

## 2. Real disagreements

**A. What comes first: a faster client, or a subsystem moved into objects?**
- Argon: fix client start-up first (about 40-80 ms per request, estimated, nearly all Python start); moving parts first treats the wrong
  bottleneck and costs isolation.
- Astra: benchmark the fast client first, yes, but estimates cannot show it captures most of the gain; repeated internal calls may need objects.
- Favoured: measure, then the fast client. Both accept that order; how much is left for objects is open until measured.

**B. How much may be generated from one description file?**
- Fable's drafts: help, LLM tools, argv form, file view and both backings come out of one description; "the real gain, do it first".
- Astra and argon: help and argument checks yes; storage behaviour and working backends no, and it risks a rigid interface language.
- Favoured: the outside parties. Fable gave way: the file is optional, sits beside the node, is tested against the real words, and is never
  the wire or the master.

**C. What does the module export?**
- Argon: fixed functions `call`, `schema`, `children`.
- Astra: a constructor that is given its root and its permissions and returns the running object; otherwise several instances need an unwritten rule.
- Favoured: astra's (fable adopted it). Argon's caveat holds: `.exec` must stay beside it, or the OS and `bwrap` cannot start it.

**D. Is everything on disk the truth?**
- Fable, argon: yes, the heap is only a cache.
- Astra: lasting state yes; short-lived objects need no disk counterpart.
- Favoured: astra's wording is the more exact one and does not weaken the rule for state that must survive.

## 3. What the outside parties saw that the fable drafts missed

- Astra: a plain `grep` over a view could set off costly or destructive getters. Reading must never have an effect.
- Astra: two writers. If a live object caches a file and a person edits that file, the object can silently write over the edit. Either each
  value has one writer, or replacing checks the version. "Two interchangeable backends are fiction" until they behave the same under
  concurrent edits, failures and restart. **No party has answered this; it must be settled before any subsystem moves.**
- Argon: every generated tool costs prompt space on every turn, not only building time.
- Argon: how does path isolation hold when several nodes share one process? Only the rule "untrusted code never goes in" answers it today.

## 4. The fable party's final conclusion

1. The path tree stays the base. A node is backed by a folder or a live object; the truth is on disk, and a reboot rebuilds objects from
   constructors plus saved state.
2. Common interface: list, read, replace, request (argv and stdin bytes in, frames and exit code out). `help` is mandatory.
3. JSON Schema sits in an optional description file beside a node, generates help and tool definitions, and is tested against the real words.
4. FUSE is a read-only view without side effects; actions go through the socket; untrusted agent code keeps its own process and `bwrap`.
5. Order: measure, fast client, describe one domain, move one busy bookkeeping subsystem into Python objects. Lua later, only as a small
   fenced policy language, on measured need. (Dropped from the drafts: named JSON as the real call form, writing through FUSE, "1000x".)

## 5. Decisions for the user

1. What is the first step?
   - [ ] Measure where a request spends its time, then a fast client (recommended)
   - [ ] Describe one domain (words, arguments, results) in a file, and generate its help and tools
   - [ ] Move one busy subsystem into Python objects at once
   - [ ] Nothing now; keep this as a direction
2. Where is the truth?
   - [ ] Files on disk for everything that must survive a restart (recommended)
   - [ ] Each object declares it in its folder
   - [ ] The live heap; files are only a drawn view
3. Where may Lua come in?
   - [ ] Nowhere yet; Python first (recommended)
   - [ ] As a small fenced language for hooks and rules
   - [ ] As the new base, rewrite accepted
4. What may the mount do?
   - [ ] Show only, as now (recommended)
   - [ ] Also accept commands written into a `ctl` file
   - [ ] Be a full read-write file system
5. When a person and a live object change the same value?
   - [ ] One writer per value: people ask the object (astra's proposal; the others did not answer it)
   - [ ] Both may write; a stale write is refused (also astra's)
   - [ ] The last writer wins
