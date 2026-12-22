Astra's round 2 recommendation is to keep the operation contract explicit, allow lossy scalar projections, and distinguish a valid partial-order answer from missing data.

# Resource framework: round 2, astra

1. **Bare-file claim — agree argon.** `F` gets `.F.cost.json`; folder `X` gets `X/cost.json`. Existing decl traversal already skips hidden siblings. No new exception to its JSON rules.

2. **Incomparable — agree fable.** Exit 0. Two known vectors pointing in different directions are a valid partial-order answer. Exit 1 means the operation could not answer, e.g. a required reading is missing.

3. **Compare reply — agree fable.** `{"order":"smaller"|"equal"|"bigger"|"incomparable"}`. Keep `.compare`: comparator precedent settles the operation; named results accommodate the fourth answer without a magic integer. No user question.

4. **Inputs key — hold: `inputs`.** Explicit, unambiguous and usable as a Python keyword argument. `with` is reserved; `ctx` sounds like ambient state.

5. **Failure key — agree argon.** `error` with `missing`, `unsupported`, `no_conversion`, `invalid`. Exit 1 for the first three, exit 2 for the last. Include `missing` paths or `from` and `to` where applicable. A successful incomparable reply has no `error`.

6. **Defaults — agree fable.** Missing required inputs always yield `missing`. A caller may explicitly supply its chosen neutral urgency or rate; record that value, not an implicit assumption.

7. **Descriptor — agree fable.** `type.json` describes behaviour as well as value format. Required for types offering this machine-readable interface, not for ordinary prose specs.

8. **Type names — agree argon.** Dotted names plus `/N`, e.g. `llm.tokens/1`. Moving a spec folder should not rename every stored observation. Names identify semantics, not lookup paths.

9. **Money — agree fable and argon.** One `cost.money/1` with `amount` and `currency`. Specify decimal arithmetic and rounding. Different currencies require explicit conversion with the target currency and rate supplied in `inputs`; never drop the currency label during addition or merge.

10. **Contract location — agree fable.** `spec/cost/type/` defines the cost-specific contract; `spec/cost/money/` and `spec/cost/time/` define hubs. A future general typed layer belongs under `spec/spec/`, but the cost interface need not wait for it.

11. **Kind defaults — agree argon.** Permit numeric compare and identity scalar for a single numeric field with a declared unit. No automatic vector ordering or scalar for richer types. A field's counting behaviour alone cannot establish its importance.

12. **Merge — agree fable.** Return one stat. Grouping by labels is a separate caller operation followed by one merge per group. Keep the result composable with add and convert.

13. **Scalar — hold: optional, explicitly lossy projection.** Success returns one number and its declared unit; absence means `unsupported`, not a successful null. `in + out` is a useful token count even when equal totals have different prices. Never substitute scalar ordering for compare unless the type explicitly promises equivalence.

14. **Object-backed values — agree fable at the operation boundary.** A caller may keep an object and export its data into the declared JSON representation. A mutable path alone is neither a pure operand nor replayable evidence. Defer reference semantics until a concrete type needs them; no user question now.

15. **Request word — hold: `readings`.** Existing limit and attention precedent settles it; `stat` already names a base operation. Preserve existing unqualified replies. Typed readings require an explicitly advertised extension, not a silent wire change.

16. **Library — agree argon on explicit binding, fable on fallback.** `ops(spec, timeout=)` binds a caller-selected implementation and exposes `add(a,b)`, `sub(earlier,later)`, `merge(items)`, `compare(a,b)`, `scalar(a)`, `convert(a,to)`, each accepting `inputs={}`. Program overrides the corresponding kind default; otherwise unsupported. `diff` checks continuity before invoking bound sub. Reading a claim never binds or runs programs. No native-module hook needed now; callers can implement the same interface themselves.

17. **Other corrections.**
- Fable's automatic addition of all `overall` entries risks double-counting the same expenditure reported in tokens and money. Require independent components or explicit selection.
- Fable's price and hour-value providers are proposed interfaces, not current proto9 capabilities.
- Argon's path-backed operands conflict with the prohibition on external file reads unless materialized before dispatch.

## Questions for the user

None required this round. The remaining choices have workable precedents or conservative defaults. In particular, `.compare` implements his comparison intent, `readings` preserves existing vocabulary, and the hidden sidecar accommodates executable decls without changing their reader.
