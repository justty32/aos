Fixes to design.md that opus adopted from the round-4 checks (astra-r4, argon-r4) and the review (review-sol7), handed to fable to apply.

# Round 4 fixes for design.md

Sources: [astra-r4](drafts/astra-r4.md), [argon-r4](drafts/argon-r4.md), [review-sol7](drafts/review-sol7.md). Each line says what to change; no new design beyond it.

## §2–§4 stat, resource, diff

1. **Counter went down** (astra): settled point 2 refuses the whole pair. A counter lower inside one epoch means the epoch was broken: `diff` gives no result (incomparable), not a per-field `null`.
2. **Retention vs rotation** (astra, sol7): deleting records that were already counted breaks continuity. A producer that prunes counted history must change `epoch` (or give a plain stat, not a snapshot). Moving files without losing counted history keeps it. Say so; the decrease check alone cannot catch "lost 20, gained 30".
3. **Value types** (argon 2): `value` fields follow their kind: numbers for counter/gauge/peak/last/floor, strings for `label`, `null` = not measured. Drop "one number per field" as a global rule in §5; say a claim value follows its format. Object-backed values: see new fork D.
4. **Operand order** (argon 3): one order everywhere: `sub(fmt, earlier, later)` and `diff(fmt, earlier, later)`; the table header too.
5. **What `add` adds** (sol7): `add` combines diffs (amounts over consecutive spans). Adding two snapshots of a gauge is not elapsed use. One line.
6. **Extra and missing keys** (argon 5, sol7): fields not in the format are ignored by the lib, not rejected. Today's rows need a small projection before generic arithmetic: llm rows have `t`, `preset`, `rc`, no `calls` (the projection counts one per row; unknown tokens stay `null`, not 0 as `llmkused` sums today); eca rows record `cpu_sec`, not `cpu_usec`. Fix the field names in §9 to match the real rows or say "after projection".
7. **eca `--again`** (sol7): the booking epoch and the scope lifetime differ; `--again` rebases booked CPU, while the cgroup counter may go on. A final reading taken before the run ends is not a whole-run measurement. One or two lines.

## §5–§7 assessment, measurer, match

8. **Attention `check`** (sol7): it is precedent for a dry-run word, not the same shape: today it returns the real call's code and first line, not an assessment. Reword.
9. **Measurer words** (argon 1): follow base `call.md`: same words for `exec` and `req`, `<domain>` before `<action>` (`aos req M <domain> measure`, `aos exec M <domain> measure`), or say an exec-only measurer is a no-word program per `call.md`. Check `proto9/spec/base/call.md` yourself.
10. **Measurer gaps** (sol7): the subject is given as the assessment's `subject` JSON (on stdin); where a 3 delivers later is the measurer's own way (e.g. attention's item id and `listen`), not a new mechanism. Separate the scorer (`source.by` = the person) from the program that relays the score. One or two lines each; no new protocol.
11. **Which live formats a proc offers** (sol7): answering `readings` must say what it offers: e.g. each snapshot line carries its `format`, and `readings` with no args or `help` lists the formats. Minimal; no discovery.

## §8–§9 lib and users

12. **No file I/O** (argon 4): "except `ops`, which runs a resource object's programs".
13. **`limit_reading`** (argon 6, sol7): say exactly what it does: pick the number a `limits.json` row is judged on from a reading. The kinds do not map to `per`; validators keep their own `per` rules (`held`, `per call`, `stdin` bytes, eca `cpu` cores). Migration step 2 takes field names from formats only where they exist; it must not change behaviour. If `fmt` is not needed, drop it.
14. **eca start memory** (sol7): using a claim's `start` memory for admission is an optional eca policy, not migration; say "could".

## §11 forks

15. **A**: add that a bare executable file (allowed by `aos exec`) has no folder; whichever name, it covers folder objects only.
16. **B**: state it fairly: option 2 needs the value to be an object receiver; the other operand may stay JSON. Trade-off: one shared copy of ops vs behaviour owned by each value. §2 must not presume option 1's stdin shape; say it is option 1's.
17. **C**: `readings` has precedent for the word, not for the wire shape.
18. **New fork D** (sol7, argon 2): may a claim (and a stat) carry object-backed resource values, or only plain JSON fields? Recommended first: allow both; a reader that does not run ops treats an object value as opaque. Other: plain JSON only; custom resources limited to stats or evidence outside claims. Consequences in plain words.
