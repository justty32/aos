Argon's answer to the blueprint-gaps-1221 plan review, part (B) proposals (part (A) is 05-argon.md); the adoption table is 04-adoption.md.

### (B) Proposals (no new user-visible names)

1. **Extend `aos(home, words, stdin='')`** in `aos_blueprint_run.py` to always pass `input=stdin` (never inherit terminal stdin):
   - Send `goal` via stdin (`aos req <x> agent goal set`, `stdin=p.goal`), solving `-`-prefixed goals and multiline goals cleanly (`show` can still print a concise line like `aos req <x> agent goal set` or `-- <one-line>`).
   - Send `mail` with `--topic=<T>` (when set) and `-- <title>` on argv, body on stdin (`stdin=letter.get('text', '')`), and mirror `send.md:20,29` validation (no TAB/control chars, `len(topic) <= 80`, non-empty `topic` if present) at call time.
2. **Keep a lightweight readiness poll after `kernel exec`** (only before sending `ext`/`goal`/`mail` to a newly exec'd proc, polling `agent status` or `state` up to ~5–10 s at 0.1 s): zero cost when already ready, eliminates the >0.8 s WSL/load race permanently.
3. **Relax the `goal` `ext_add` requirement**: instead of requiring `ext_add={'agent': ['goal']}` on `proc()`, validate in `check()` that `'goal'` is carried by the proc's effective agent ext list (`base/agent/meta.json` + `src.ext_add` − `src.ext_rm` + `proc.ext_add` − `proc.ext_rm`). Keep `goal` rejected at call time if `proc.ext_rm` explicitly removes `'goal'`.
4. **Tighten `destroy` matching**: add `bool(entry.get('log'))` and `bool(entry.get('ns'))` to the `destroy` mismatch checks (kept as `differs`), use recursive post-order traversal with `realpath`-based `AOS_PROC_SELF` self-or-descendant protection, and split `check_destroy()` from `check()` so missing `env`/`cwd`/`from` never block cleanup.
5. **In `team.py` (`03-plan #5`), use `from=ref('main')`** instead of adding a second `--var from=...`: `main` is already started before `chore`/`notes`, so `team.py` needs only `--var work=<dir>` and demonstrates `ref()` inside `mail`.
6. **In `02-design §7` open points (to confirm with the user)**: keeping `var()` + `not there` as planned is clean; if he wants zero new words at all, `globals` injection works for `--var` and `missing` / omitting the line avoids `not there` (though `not there` is much clearer on a wrong root).
