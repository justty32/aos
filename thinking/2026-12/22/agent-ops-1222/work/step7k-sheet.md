Task sheet for step 7a, kernel part, of line agent-ops-1222 (`kernel exec --stopped --like ID --staging`: register a stopped copy of a proc's exec setup without running it): spec, code and test, one sol each.

# Step 7a (kernel): a stopped, unpublished instance for a fork

Read first: `thinking/2026-12/22/agent-ops-1222/design-fork.md` items 2 and 4, `plan-fork.md` step 7a first bullet. Code: `proto9/lib/proc/kernel/kernexec.py` (`parse`, `pick_id`, `c_exec`), `kerncalls.py` (`c_start`, `c_wake`), `kernrename.py` (`rename`), `kernreg.py` (`KEPT`, `stamp`). Rules: `proto9/spec/impl/`. **Change no line you do not need** (no comment or message rewording). Do not touch `~/aos/run`. You run no tests.

## What it means (all parts follow this exactly)

- `kernel exec --stopped [--like <id>] [--staging] [--cwd D] [--name N] [--env …] [--log …] [--ns …] [<target>]`.
- `--stopped`: make the instance folder and register the entry as `stopped` (with `since` stamped, no `exit`/`ran`/`by`), save the registry, print the id, exit 0. Nothing is run. Without `--stopped`, exec is as today and `--like`/`--staging` are refused (exit 2, usage).
- `--like <id>`: take `target`, `cwd`, `env`, `nsopt` and `log` from that proc's entry (it must exist and be `kind` `exec`, else exit 1 and nothing changes). `<target>` must then not be given (exit 2). Flags given on this call override the copied value of the same key (`--cwd`, `--log`, `--env` replaces the whole env, `--ns` replaces nsopt). A `cwd` copied or given that lies inside `<id>`'s instance folder (`<K>/kernel/procs/<id>` or below) is refused (exit 1): the new proc must not work in the old one's root. A null cwd stays null.
- `--staging`: only with `--stopped`; the entry gets `"staging": true` (kept in the registry: add `staging` to `KEPT`). `start` and `wake` refuse a staging entry (exit 1, `"<id> is being written (staging): kernel rename publishes it"`); `kernel rename` clears `staging` on success. `ls -j` shows `"staging": true` for it.
- `--like` does not need `--staging` and `--staging` does not need `--like`.

## sol A: spec (`proto9/spec/proc/kernel/`)

`exec.md`: the three flags with the rules above (one `###` each, the file's style). `rename.md`: rename clears `staging`. `main-restart.md` "start": refuses a staging entry; same for wake. `ls.md`: the `staging` key. Answer: files and sections.

## sol B: code (`proto9/lib/proc/kernel/`)

`kernexec.py`: `parse` adds `--stopped` (store_true), `--like`, `--staging` (store_true), makes `target` optional (`nargs='?'`) and checks the combinations; `c_exec` resolves `--like` under `k.lock` (copy the keys, apply overrides, refuse a cwd inside the like-proc's root using `os.path.realpath` on both), and for `--stopped` registers the entry (`kernreg.stamp`, `staging` if asked), saves, releases, prints the id without calling `launch`. `kerncalls.py` `c_start`, `c_wake`: refuse `e.get('staging')`. `kernrename.py`: `e.pop('staging', None)` before `k.save()` on the success path. `kernreg.py`: `'staging'` in `KEPT`; `ls_json` in `kerncalls.py` adds `staging` when true. Keep every file under the limits. Answer: files, sizes, what you could not do.

## sol C: test `proto9/spec/proc/kernel/test/stopped.sh` + `stopped.json`

Frame and registration exactly like `endfacts.sh`/`endfacts.json` (and add `stopped` to the test list in `proto9/spec/proc/kernel/readme.md`, the "Declaration" row, next to `endfacts`). Cases:
1. `exec --stopped --name s1 <child>` → exit 0, prints `s1`, `ls -j` row `status` `stopped`, has `since`, no `pid`/`exit`; no process started (the child would write `$T/env-s1`: it must not exist after 1 s).
2. `exec --stopped --like s1 --name s2` (no target) → row has the same `target`, `cwd`, `log`, `env` names as s1.
3. `--like` with a target → exit 2; `--like nope` → exit 1; `--staging` without `--stopped` → exit 2; `--like s1 --cwd <s1's instance folder>` → exit 1.
4. `exec --stopped --like s1 --staging --name s3.forking` → row has `"staging": true`; `start s3.forking` → exit 1, reason names staging; `rename s3.forking s3` → exit 0; `ls -j` row `s3` has no `staging`; `start s3` → exit 0, running.
Answer: files written.
