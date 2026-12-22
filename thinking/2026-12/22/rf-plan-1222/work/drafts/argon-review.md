Argon review of rf-plan-1222 plan.md: seven gaps and two proposals.

## (A) Gaps and errors

1. S1 (base/form.md): "{'.': V, ...}" is ambiguous if V is an object and allows nested "{'.': {'.': ...}}". Fix:
   restrict expansion to non-object values (like .aosm "meta"); mark nested objects invalid.
2. S2 & S10 (ref.md, aos_walk.py): Conflicts with tool/lib/aos_tool/refpath.py:3-6 (11-13 ruling): `#` splits
   file/JSON, `#/` is whole doc (not RFC 6901's empty key), `#./`/`#../` are relative pointers, and walking objects
   as folders was discarded. Fix: align ref.md with refpath.py, add ref.md to base/index.md, base S10 on `#`.
3. S3 (cost/concept/, value/): Nesting value/ inside existing type folders forces readme.md Contents edits
   (speccheck), contradicting "(new files only)". Omits AOS_OBJ's shape for value/ and be_time's rule (only
   cost.time/v1 exists pre-RF4). Fix: define both; run test/fit with negative fixtures in p-concept.sh (2 s).
4. S4 (cost/expanded/): Line 38 ("validate '.' with field's kind") conflicts with line 39 ("object as a label
   invalid"). Expanded claim cost.json breaks flat aos_stat_claim.part + aos_stat.check callers (aos_stat.py:162)
   with no claim/readme.md opt-in (S1). Fix: settle labels, add opt-in, test {".": null}, nested {".": {".": 1}},
   diff, merge_by.
5. S5 (claim/{function,relation,risk}.md): touches overlaps traits.effects (claim/readme.md:65); takes/returns
   "fits" allows unmapped type names (cost/readme.md:13); risk.md mixes claim risks with S9 policy without saying
   how user approval passes "never" (AGENTS.md rule 2); line 46 adds a code test under "(doc only)" without naming
   its harness and must replace claim/readme.md:75 ("No separate files.").
6. S6 (cost/judgment/): Hashing only question + operands omits audience, seen, and judge rev, overwriting prior
   judgments (claim/readme.md:11); compare(a,b) has two operands, not one subject rev. Escalating only incomparable
   + exit 3 fails ruling 10 (non-numeric types return unsupported/missing) and claim/readme.md:49 (forwarding exit 3
   double-asks while layer 1 works). Decl's store env var needs approval (line 73) and test/fit wiring;
   p-judgment.sh needs chain, expiry, negative-fit, and 2 s decl tests.
7. S7 (limit/main.md:63): Allowing "recorded judgments" while barring them from waiving limits or replacing
   measured usage leaves nothing in limit/main.md:65-68 they can affect. Banning waiting during judging narrows
   ruling 17 (ask_agent allowed if caller bears wait/cost/risk). Fix: state what judgments decide; make no-wait an
   impl rule.

## (B) Proposals

1. Replace per-type value/ folders in S3 with one parameterized check (cost/type/value/ taking type_dir) so S3
   stays "new files only" without duplicating decl scripts.
2. Order S4 with/after S5 so claim/readme.md opts into expanded values first, and add an expand-aware helper in
   aos_stat_claim so flat readers do not break on expanded claims.
