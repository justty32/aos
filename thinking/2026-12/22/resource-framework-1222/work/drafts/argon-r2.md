Argon's Round 2 answers on the 17 open points of resource-framework-1222 and three forks for the user.

# Resource Framework 1222 (Argon, R2)

## Open points

1. **Bare-file claim** -- agree `astra`+`argon` (hidden `.F.cost.json`). `spec/base/decl.md` already
   skips dot names (`facts-spec.md:8`), so `decl` needs no cost-specific rule.
2. **"Incomparable"** -- agree `fable`+`astra`: valid partial-order answer on `.compare` (exit `0`);
   exit `1` stays for missing inputs, unsupported ops, or non-compare incompatibilities.
3. **Compare reply & name** -- agree `fable`+`astra` (`{"order":"smaller"|"equal"|"bigger"|"incomparable"}`),
   clearer for AI and fits exit-0 `incomparable`. `.compare` is settled by C/sort-comparator precedent
   (para 755 gave `.bigger` as an example), so not a user fork.
4. **Inputs key** -- agree `astra` (`inputs`). Matches para 757 ("input") and avoids Python keyword `with`.
5. **Failure key & values** -- agree `astra` (`reason`: `missing`, `unsupported`, `no_conversion`,
   `incomparable`, `invalid`). Plain English across exits 1-2; snake_case matches aos JSON (`cpu_sec`).
6. **Input defaults** -- agree `fable`+`astra`: no hidden defaults; pass every input explicitly for replay.
7. **Descriptor filename** -- agree `fable`+`astra` (`type.json`), matching "cost type".
8. **Type names** -- agree `astra`+`argon` (dotted, e.g. `llm.tokens/1`, `cost.money/1`, `eca.scope/1` as
   yesterday). Path names invite searching and break when specs move or come from external libs.
9. **Money hub** -- agree `fable`+`argon` (one `cost.money/1` with `amount` + `currency` label to avoid
   one spec per currency), adopting `astra`'s exact decimal arithmetic and pre-rounding compare rule.
10. **Shared contract & hub home** -- `user` for top-level cost folder (recommend `spec/cost/{type,money,time}/`,
    plus general typed-spec layer in `spec/spec/` per para 756).
11. **Kind-table defaults for compare/scalar** -- agree `astra`: kinds give `add`/`sub`/`merge` only, never
    an implicit ordering or scalar (kind lacks polarity: higher `understandable`/`trust` is not higher cost).
12. **`.merge` output** -- agree `fable`+`astra`: one stat for a compatible group; label-grouping (`by=`)
    stays a thin helper in `aosstat.py`.
13. **Scalar meaning** -- agree `astra`: optional; when provided, returns one number in a declared unit
    that explicitly loses information and is not equivalent to `compare` (only monotone where both exist).
14. **Fork D (object-backed values)** -- agree `fable`+`astra`: materialized JSON on the op wire so purity
    and replay hold without an immutable-object protocol; drop Fork D for now.
15. **Fork C (`readings` vs `stat`)** -- `user`: `attention` already ships flat-JSON `readings`
    (`facts-proto9.md:10`), so typed snapshots face a wire clash; ask him `readings` vs `stat`.
16. **The lib's `ops()`** -- hold: keep pure `add`/`sub`/`diff`/`merge` on a `type.json` dict (never
    executes), plus explicit `ops(spec_dir, *, timeout=..., impl=None)` returning the 6 methods (runs
    `spec_dir/.<op>` or caller-passed fast Python/C++ `impl`, falls back to kind defaults for
    `add`/`sub`/`merge`, never loads code from claims).
17. **Other catches**:
- `fable-r1.md:29-30,:40`: requires `scalar` to agree with `compare`, yet `tokens` `scalar=in+out` vs componentwise `compare` makes `{100,50}`/`{50,100}` `incomparable` yet equal (`150`).
- `fable-r1.md:22-27`: wraps `.add`/`.sub`/`.merge` replies in extra `{"stat":...}` and omits `with` on stdin, breaking a uniform 6-op contract.
- `fable-r1.md:42`: `llm/costs/tokens/1` converting to `cost/time/1` via `sec` silently drops all token spend (`astra-r1.md:33` rightly omits time conversion).
- `fable-r1.md:73` vs `facts-spec.md:8`: `F.cost.json` in `decl/` fails conformance as a bad JSON decl unless `spec/base/decl.md` is changed.
- `astra-r1.md:31,55`: splits `incomparable` across exits 0 and 1, and labels a price table lacking the operand's model `incomparable` instead of `missing`.

## Questions for the user

1. **Self-claim file & bare-file sidecar**: **A (rec)** `X/cost.json` + `.F.cost.json` (dot-prefix already
   skipped by `decl/`); **B** `X/exec.json` + `.F.exec.json` (fits `needs`/`traits`, sounds like launch
   config); **C** `X/cost.json` + visible `F.cost.json` (requires changing `decl.md` to skip `*.cost.json`).
2. **Home for cost-type contract and hubs**: **A (rec)** `spec/cost/{type,money,time}/` (plus general
   typed-spec layer in `spec/spec/` per para 756; adds one top-level `spec/` folder, clear for non-kernel
   readers); **B** under `spec/kernel/` or `spec/proc/` (no new top-level folder, hides non-kernel types).
3. **Request word for typed snapshots**: **A (rec)** `readings` (matches `limit/ways.md` and
   `attention/main.md`, distinct from base `stat`; keep `attention`'s existing flat `readings` unchanged
   unless a format arg/flag asks for typed snapshots); **B** `stat` (his word, no clash with `attention
   readings`, reads close to base `aos stat X`).
