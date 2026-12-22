Argon review of cost-step3-1222 design.md: nine gaps and fixes.

1. D1 (compare breaks live diffs): sub/diff drops peak (main.md), so comparing live eca.scope/v1 diffs always returns
   missing on mem_peak (hurts Step 5). Fix: compare cpu_usec only, add .compare allowing both-absent mem_peak, or
   state live diffs are uncomparable.
2. D2/D3 (duplicate scope paths): set_scope allows two slots on one cgroup. D2 omits which gives cli/how/from; D3's
   per-slot sum double-counts mem. Fix: pick newest n in D2; sum memory.current once per distinct scope in D3 (null
   if any counted slot lacks a read).
3. D2 (vanished-after-open; boot_id): Unlinking a scope after open(O_DIRECTORY) leaves st_nlink==0 and ENOENT on all
   files, emitting an all-null ghost line. Fix: omit on st_nlink==0 or ENOENT on both cpu.stat and memory.current.
   Cache boot_id at startup; exit 1 (fail_text) if unreadable.
4. D1/D4 (ops strip extra keys): aos_stat drops undeclared keys (main.md), so diff/add/merge strip cli/how/from and
   add mixes CLIs. Fix: state in costs/scope/readme.md that ops drop them (from is "-" if omitted), callers group
   before add, and project drops t/wait/sec/rc/measured.
5. D4 (project validation): Checking only sec is not None lets bad rows (non-dict, bool/neg/NaN, float mem_peak,
   non-string extras) crash or fail check; >6-decimal cpu_sec truncates under int(). Fix: validate like
   llmkstat.project (None on bad rows); round Decimal(cpu_sec)*1e6 half-to-even.
6. D3 (eca.load/v1 at/stopping): Specify at (UTC ms, as D2) and that readings answers while self.stopping (as
   queue/status) in readings.md.
7. D5 (missing wiring): eca/kernel/readme.md:25 says "Runnable files: none." (fails speccheck); ecakhelp.py needs
   readings in USAGE; lib/agent/eca/kernel/README.md must list ecakstat.py (end-check); decl.json skips readings.
   Fix: update those files and add read-only readings checks to decl.json (or decl/readings.json).
8. D6 (cost/time): Listing "a cpu" conflicts with D1 refusing eca.scope/v1->cost.time/v1 and mixes rate domains;
   D6's edit list omits the from..to note. Fix: define sec as active work seconds (drop "a cpu") and put the
   from..to wall-clock rule in cost/time/readme.md.
9. D7 (tests): Kill+restart K in test 4 while the scope lives (scope epoch survives and diffs; eca.load/v1 epoch
   changes, diff is None); add an orphan-slot test for both formats.
