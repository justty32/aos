This is astra's round-2 synthesis of T4: assessing what an agent's C change costs its module, the whole project and future maintainers.

# T4. The cost of living with a change

## 1. Response to fable

- **Corrections.** The C++ spec says one *project* per folder, not one C module. The 900-line ceiling applies to files. Gauge differences can already be negative; whether a reduction is beneficial is a separate judgment. A changed analyser needs distinguishable readings, not necessarily a counter reset.
- **Keep:** dispatch by likely impact, revision subjects, kind-specific baselines, non-additive graphs, delayed consequences and the danger of rewarding proxy measures.
- **The diff:** combine safety with ownership and lifetime evidence. An unchecked pointer may have a valid precondition; an apparently unused function may serve another build. A warning proves a diagnostic was emitted.
- **What if:** adopt trial changes for important modules. Giving up at 50 minutes establishes effort spent, not completion cost. Compare equivalent requirements and acceptance conditions.
- **Module weight:** combine with my public-layout alternatives. Compare project work with and without the split, including migration. Frequent co-change alone does not establish what the split saves.
- **Thirty days later:** adopt history and predictive checks. Rewrites include new requirements; line ancestry suggests authorship, not responsibility for a defect.
- **Size and tidiness:** keep separate descriptive readings. Reject automatic token charges per line: future readers may never see the material.
- **Coupling and change:** retain graph relationships behind counts. A project assessment can name the affected module in its scenario; no need to charge both subjects for the same work.

## 2. Merged types

Labels identify scope, module kind, build coverage and measurement convention. Compare matching conditions componentwise; conflicting directions or unlike boundaries are incomparable. Counts describe exposure, not universal merit. Only change effort has a direct hub path.

- `code.size/v1`: source probe gauges lines, functions, longest_fn and max_branch_depth at a revision.
- `code.safety/v1`: analyser and reviewer gauges pointer_decls, escaping_borrows, unresolved_lifetimes, risky_calls, warnings and confirmed_faults. Compare unresolved obligations and faults, not pointer count. Keep run-specific fault evidence separate.
- `code.tidy/v1`: compiler and reviewer gauges unused_vars, dead_stores, unreachable_stmts, unreferenced_functions and dup_lines; label suspected versus confirmed.
- `code.coupling/v1`: graph probe gauges fan_in, fan_out, reach, private_uses, layout_clients and cycle_members. Compare exposure, not usefulness.
- `code.structure/v1`: probe and reviewer gauges mixed_roles, shared_mutators and order_constraints under a named rubric. A shorter function can conceal greater coordination cost.
- `code.history/v1`: revision history counters changes, fix_changes, cochanged_files and rewritten_lines; compare equal observation windows and exposure.
- `code.change/v1`: maintainer or trial assessor's last files, modules, interfaces_changed, work_sec, upper_sec and p_break. Labels name requirement, compatibility promise, maintainer and completion status. Compare like completed outcomes or like forecasts. Selected effort to `cost.time/v1`, then money with an explicit hourly input.

## 3. Evidence and correction

Source counts and visible edges are reproducible under fixed inputs. Run outcomes also depend on workload and environment. Ownership judgments, likely demand and future breakage remain assessments. Compare forecasts with actual effort, scope and later repairs; retain abandoned trials. The design never adopted has no observed maintenance history.

## 4. User forks

1. **What can block acceptance?** Established rules and confirmed safety faults, with other regressions reviewed (my pick); a general no-worsening ratchet with exceptions; or advice only beyond existing rules.
2. **Which future matters?** Named plausible requirements, with bounded trials on influential modules (my pick); today's request only; or standing speculative design and cleanup allowance.
3. **Should later outcomes affect author ratings?** By task class and demonstrated responsibility (my pick); immediate delivery only; or all subsequent maintenance of the changed code.
