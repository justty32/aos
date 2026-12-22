Adoption of argon's review (work/review-argon.md) for line cost-step1-1222: each finding taken or not, and who fixes it.

# Adoption of argon's review

| # | Finding | Taken | Fix (who) |
|---|---|---|---|
| 1, 11 | diff makes `null` for a counter absent on both snapshots; stat.md and main.md disagree | yes | absent on both stays absent, `null` only when one side has it or it is `null` (sol3); stat.md says so (sol) |
| 2 | diff returns no result on a malformed or foreign-format operand before checking it | yes | check `earlier` against the type first; only then a different `later` format is no result (sol3) |
| 3 | `at` regex accepts impossible dates | no | `at` is the producer's text; the lib checks its shape, not the calendar |
| 4 | huge exponents in money/time `.convert` crash or hang | yes | a number whose adjusted exponent is beyond ±30 is `invalid` (sol4) |
| 5 | non-string `to` gives `no_conversion` | yes | `invalid` (sol3) |
| 6 | `"inputs": null` taken as `{}` | no | `None` means no inputs in the lib API |
| 7 | cross-type convert reply not checked | yes | the value must be a flat object of strings, numbers or `null` (sol3) |
| 8 | float reading loses digits past ~15 significant | partly | no code change; type/main.md "Decimal" says values are read through a double, about 15 significant digits (sol) |
| 9 | `merge([])` checks inputs before refusing | yes | empty list `invalid` first (sol3) |
| 10 | `.sub` gets full snapshots | yes | pass `{format, value}` only (sol3) |
| 12 | timeout kills only the child; a grandchild holding the pipe blocks | yes | own session, kill the process group on timeout (sol3) |
| 13 | decl sub-check: process group, empty `AOS_DECL_CHECKER`, 2000 ms | partly | empty counts as unset (sol4); the runner already runs a check in its own process group and kills it at the limit |
| 14 | samples.json allows `1e400` | no | samples are written by spec authors |
| B1 | reuse compare order in scalar_law | no | not needed at today's sample counts |
| B2 | fit discovers executable-only decl | no | outside step 1; noted for later |
| B3 | tests for the fixes | yes | (sol6) |

Size: the lib was 62 bytes under 24 KB, so `part`, `match`, `limit_reading`, `claim_path` move to `proto9/lib/base/aos_stat_claim.py` (assessments and claims, a separate job) (sol3); the harness imports it (sol6); lib README row (sol2).
