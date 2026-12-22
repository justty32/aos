Investigation for rf-plan-1222: each rf-talk-1222 ruling mapped to what proto9 has today (fits, conflicts, missing), with file:line; for the designers, in English.

# Facts: rf-talk rulings vs proto9 today

Paths under `proto9/`. "None found" = grep found nothing. Sources: opus read cost/, base/, spec/, limit; a sonnet sweep did the rest. Rulings: `rf-talk-1222/README.md` "他定的", plus variable.md, reference.md.

## R: concepts vs types ("type is the manifestation of a concept"; both done with spec + decl)

- Fits: "X fits Y" already exists at three levels. A stat fits a type (only in lib: `lib/base/aos_stat.py:152-163` `check`); a type folder fits the cost-type concept (`spec/cost/type/decl/check-type`); any spec folder fits `spec/spec/decl.json`. An interface is a spec folder, named by its address (`spec/base/main.md:34-36`). Fit is checked only on request, by the one who relies on it (`base/main.md:36`). Nobody writes "X/.decl" about itself (`base/decl.md:13`) = Go-interface style, no self-declaration.
- Conflict: `cost/type` is one big concept with six optional ops (`cost/type/main.md:15-22`). No small concepts (comparable, addable, reaches-money) exist as separate spec folders.
- Missing: a decl that checks "this value fits this type" (only lib). A way for a concept spec to require another concept (decl sub-check `$AOS_DECL_CHECKER ... --spec` exists: `base/decl.md:126`, cycles guarded `:140-145`, so mechanism is there).
- Versioning clash to note: base says a versioned address is `<name>-x.y.z` on the folder (`base/main.md:36`); cost types use names `llm.tokens/v1` with no registry (`cost/readme.md:13`; `aos_stat.py:140,507` takes a type_dir from the caller).
- Precedent: C++20 concepts, Go interfaces, STL.

## R: formal concepts (carry extra keys, expand/collapse) go in base; semantic ones per domain

- Fits, extra keys kept/ignored: decl `_note` (`base/decl.md:72`), inst (`base/decl-detail.md:65`), `.aosm` (`base/main-detail.md:59`), ext meta kept on write (`base/ext/main-detail.md:64`), letters (`agent/mail/main/detail.md:11`), llm stdin (`llm/main.md:72`), llm kernel passes extra keys (`llm/kernel/main.md:93`), tokens (`agent/tokens.md:14`), timers (`agent/timer/main-detail.md:27`), webchat (`webchat/main.md:73`, `optional.md:30`).
- Strict (reject unknown keys): `limits.json` (`impl/std/limit/main.md:80`, `lib/base/aos_limit.py:6,40`), ns table (`proc/ns/main.md:137`), cost `type.json` (`cost/type/main.md:15`, `aos_stat.py:61,84`). A stat value with undeclared keys passes `check`, but kind rules drop them (`cost/type/main.md:49`).
- Missing: no base rule stating the general convention; no owner-prefix rule for key names (nearest: domain state under its own name, `proc/main.md:72-80`). No rule for unknown keys in `cost.json` (`aos_stat_claim.py:7` assumes valid).
- Expand/collapse fits: `.aosm` `"meta": "m.json"` == `{".": "m.json"}` (`base/main.md:65`); decl entry string/array/object (`base/decl.md:39-43`); string-or-array-of-strings (`decl.md:48,80`); spec page grows into a folder with readme as entry (`spec/structure.md:48-67`).
- Conflict: a stat `value` is flat; non-label fields are numbers or null (`cost/type/stat.md:128`; `aos_stat.py:159-163` rejects an object where a number is declared). Design said so (`resource-framework-1222/design.md:72`).
- Precedent: email `X-`, Cargo short/long deps, compose short/long, JSON Schema `additionalProperties` (open by default), protobuf unknown fields.

## R: "changeable" = shape/keys change and values change over time

- Fits: values over time = snapshots with `series`, `epoch`, `at` (`cost/type/stat.md:130-146`). Shape change = new format version (`/v2`) or new interface address (`base/main.md:36`).
- Missing: how an old reader treats a grown value, beyond "ignore unknown keys".

## R: quantity is one kind of final concept; composites are not one number; time and money are the bottom

- Fits: money and time are hubs (`cost/money/`, `cost/time/`); conversion is one declared hop (`cost/type/main.md:119`); scalar is optional and lossy, compare is per field and can answer `incomparable` (`:76-86`); a type may have no scalar (plan step 4 attention).
- Conflict (hole, known): `cost.time/v1` `sec` is a counter (`cost/time/readme.md:88`, `type.json`), and counter merge = sum (`cost/type/main.md:53`): two parallel 10 s runs merge to 20 s. That is total work, not wall time. Step 3 is fixing this now (not ours).
- Missing: non-numeric final concepts ("readable", a description text) have no type form; a per-domain composite (understanding by domain) has only the label-row pattern (one row per label, like tokens per model).

## R: compare escalation formula -> agent -> user; ask_agent() allowed, caller bears risk

- Conflict 1: limit judging forbids it: "Ask no model and use no randomness" (`impl/std/limit/main.md:63`). User ruled to relax ("detail"); not changed yet.
- Conflict 2: cost-type ops are pure, no clock/network/changing file, 5 s timeout (`cost/type/main.md:92,115`). Decl requires 2000 ms and exit code only (`base/decl.md:131-137`). An agent judge needs tens of seconds, a human hours.
- Fits: `incomparable` is already an answer, not a failure (`cost/type/main.md:105`); exit 3 "accepted, not finished" is in base (`base/call.md:79,83`) and measurers may use it (`cost/claim/readme.md:49`); `source.method` already allows `human` and `run` (`claim/readme.md:15`); "never book a prediction as a measurement" (`:43`).
- Missing: a judgment record (who, when, which version, inputs) and expiry; an "escalate" signal apart from `incomparable`; a rule for the self-deadlock (llm kernel asks an agent that needs that llm kernel).

## R: claimed vs measured relations, recorded separately

- Fits: assessments by source, kept separately, never overwritten (`claim/readme.md:11-15,41-43`); kernel may use a measured one (`:53`).
- Missing: any field for relations (waits for, shared cache, delegation). Queue order only (`eca/kernel/main.md:90`).

## R: risk; acceptable risk may be set by bearer, algorithm, or kernel

- Fits: base already says each side bears its own risk and "a later spec will cover this" (`base/main.md:30,36`). Example trait `idempotent:false`, `effects:["network"]` (`claim/readme.md:65`). Butler never authorizes (`agent/attention/butler.md:53`); approval-needed steps off screen are denied (`agent/eca/claude/hook.md:28`).
- Missing: any risk field, irreversibility gate, or rule for combining several risk settings.

## R: functions on the C model; optional takes/returns in the claim file

- Fits: one call = side + object + words + stdin -> stdout, stderr, exit code (`base/call-abi.md:13`; `base/call.md:16-23`); args follow argparse (`call-abi.md:41`); tools take JSON stdin (`call.md:92-94`); tooldef `inputSchema` is JSON Schema (`llm/tooldef/readme.md:19`) = the only declared input shape. Claim has `needs`, `traits` (`claim/readme.md:17-19`). Proc root as stack frame: `kernel/procs/<id>` is the runtime instance (`proc/kernel/main.md:119`), `AOS_PROC_SELF` (`:42`), nested procs (`as-kernel.md:19`); stopped folders are kept until `rm --kill` (`main-restart.md:13-15`).
- Missing: `takes`/`returns` keys in `cost.json` (no output schema anywhere); composition rules for a parent's traits.

## R-var: variable = object; address arithmetic becomes path walking pos/N/M

- Fits: `refpath.py` walks `file#/ptr` with `#./`, `#../` (`tool/lib/aos_tool/refpath.py:1-8,34`); `json_get FILE#/POINTER` (`tool/base/json_get/tooldef.json:9`, `jsondoc.py:92`). Per-run root is per invocation (`kernel/procs/<id>`), not per function.
- Missing: one walker that goes through folders and then into JSON keys with one path syntax (today the `#` splits file from pointer).

## R-ref: reference = stored path; when walked; points to place, copy, or name

- Fits: decl `$ref` resolved before run, relative to the decl file, self-cycles bad (`base/decl.md:73`, `decl-detail.md:48-51`); stand-in folders + "store real paths only" (`base/real.md:29-34`); symlinks as pointers (`proc/kernel/main.md:125`, `base/home/main.md:17,45`).
- Missing: name -> folder map for type names; any rule for dangling references beyond real.md:27.
