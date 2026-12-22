This is Astra's round-two review of Fable's cost-step3-1222 draft.

- **(a) Keep: no labels.** `cli` and `how` are useful grouping metadata, not distinctions in the resource being measured. Labels make cross-CLI comparisons incomparable and unlabelled claims missing. Keep the metadata in the ledger.
- **(b) Keep: path only.** The counter belongs to the cgroup, not its caller. LLM needs the caller to distinguish separate accumulated counters; here the path already distinguishes them.
- **(c) Keep: `mem` null.** A partial sum with a `measured` gauge still compares as a complete sum under the declared `compare`. Missing memory must prevent that comparison. No extra gauge needed.
- **(d) Keep: raw `memory.peak`.** K's cached maximum belongs to a slot, not necessarily the current cgroup incarnation. A recreated path could inherit its predecessor's peak. An unavailable peak is null, not a sampled lower bound.
- **(e) Middle way.** Put the public word, formats, replies and errors in `kernel/readings.md`; put Linux identity and measurement details in `impl/stat.md`. The implementation pages explicitly bind no other kernel.
- **(f) Concede.** Add the `10 + 10 = 20` merge sample and fix the Contents wording in `cost/readme.md`. The sample documents the distinction without changing existing operations.

**Other corrections**
- Test 7's `projected cpu_usec <= last live reading` is not guaranteed: CPU can advance before K's final measurement, and three-decimal rounding can round upward. Test projection against the recorded decimal instead.
- Test 3 should bracket each snapshot with external counter reads and compare the diff against the resulting delta bounds, not absolute counter values.
- Test 5 demonstrates recreation in that case; it cannot prove inode non-reuse throughout a boot. Avoid claiming that proof.
