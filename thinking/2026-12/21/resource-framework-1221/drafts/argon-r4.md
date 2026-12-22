Argon's Round 4 check of design.md: six errors blocking sign-off.

1. **§6 Measurer (103) breaks `base/call.md:16-17,26,34`.** `aos exec M <subject>` omits `measure` while
   `aos req M measure <subject>` adds it and drops `<domain>`. `call.md:26` requires both forms to use
   the same words, `call.md:16,34` puts `<domain>` before `<action>`, and `exec M help` clashes with
   `call.md:96`. Align the words, or put `exec`-only measurers under `call.md:86` (no-word programs).
2. **§3 (43) & §5 (94) contradict §2 (35-39), §9 (141), and Fork B.** "A value is one number per field"
   (§5) and flat-object-only `value` (§3) forbid `label` strings (§2), non-numeric objects like Trust's
   union evidence (§2, §9), and value-object refs under Fork B option 2 (§2 line 39 also hardcodes
   option 1's two-operand stdin shape).
3. **§2/§8 `sub` vs §4/§8 `diff` invert operand order (28, 61, 127-128).** `aosstat.py` puts
   `sub(fmt, later, earlier)` above `diff(fmt, earlier, later)`. Adjacent subtraction helpers should
   not swap positional arguments.
4. **§8 (124) contradicts §8 (129).** Line 124 claims "no file I/O", but `ops(resource, timeout=)` reads
   a folder and runs `.add`/`.sub`. Qualify line 124 ("except `ops`").
5. **§3 (43) & §9 (138) contradict `spec/llm/kernel/tokens.md`.** Real LLM ledger rows (`t`,`from`,
   `preset`,`model`,`in`,`out`,`sec`,`rc`) lack `calls`/`running` and have extra keys; folding raw rows
   for `calls` needs an adapter, and §2-§3 never state if extra keys are ignored or rejected.
6. **§8 (132) & §9 (143) vs §2 (28-37) and `impl/std/limit/main.md:18-24`.** §2 gives no `kind` ->
   `limits.json` `per` mapping, and no kind splits `held` (`running`) from `per call` (`stdin`,`chars`).
   State what `limit_reading(fmt, ...)` checks against `fmt` (and that validators keep `per` rules),
   or drop `fmt` from `limit_reading`.
