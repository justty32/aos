Build sheet for cost-step3-1222: the exact files, names and interfaces each writer follows, so six sols can write in parallel.

# Build sheet

← [design](design.md) (read it first: D1–D8 are the rules; this sheet only fixes names)

All paths under `~/repo/aos/proto9/`. English. New files: first line one sentence saying what the file is (after a shebang for scripts). Spec pages ≤ 8 KB, readme ≤ 4 KB; code ≤ 900 lines / 24 KB, lines ≤ 200 chars (`spec/impl/`). Copy the shape of step 2's files: `spec/llm/costs/` (readme, `tokens/readme.md`, `type.json`, `samples.json`, `decl/check-tokens`), `lib/llm/kernel/llmkstat.py`, `test/llm/stat.sh`. Change only the files of your task; no unrequested edits elsewhere, no rewording of lines you do not need to touch.

## Names fixed

- Formats: `eca.scope/v1`, `eca.load/v1`. Offered order everywhere: `eca.load/v1 eca.scope/v1`.
- `eca.scope/v1` type.json: fields `cpu_usec` `{"kind":"counter","unit":"usec"}`, `mem` `{"kind":"gauge","unit":"byte"}`, `mem_peak` `{"kind":"peak","unit":"byte"}`; `"compare":{"fields":["cpu_usec"]}`; no scalar, inputs, to.
- `eca.load/v1` type.json: `running` `{"kind":"gauge","unit":"slot"}`, `mem` `{"kind":"gauge","unit":"byte"}`; `"compare":{"fields":["running","mem"]}`; nothing else.
- Snapshot line: `{"format","series","epoch","at","value"}`, one JSON object per line, `json.dumps(obj, ensure_ascii=False)`. `at` = `datetime.fromtimestamp(t, timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')`.
- Scope value: `{"cpu_usec": int|null, "mem": int|null, "mem_peak": int|null, "cli": str, "how": str, "from": str}`. Load value: `{"running": int, "mem": int|null}`.
- Usage error text (exit 2, through K's prefix): `readings: give one format; offered: eca.load/v1 eca.scope/v1`. Boot id error (exit 1): `readings: cannot read the boot id`.
- Interface list: `[{"format":"eca.load/v1","via":"readings"},{"format":"eca.scope/v1","via":"readings"}]`.

## `lib/agent/eca/kernel/ecakstat.py` (T4)

```python
FORMATS = ('eca.load/v1', 'eca.scope/v1')
BOOT_ID          # /proc/sys/kernel/random/boot_id stripped, read at import; None if unreadable
LOAD_EPOCH       # secrets.token_hex(8) at import (K's start)
def project(row) -> dict | None              # D4
def read_scope(path) -> (str epoch, dict value) | None   # D2 fresh read; value has cpu_usec, mem, mem_peak only
def snapshots(part, fmt, now) -> list[dict]  # the lines, sorted by series (scope) or one (load)
def readings(part, argv, out) -> int         # checks argv first (raise aos_args.UsageError -> dom says 2); writes lines; 0
```
- Copy under `part.cv`: `[(x['n'], x['scope'], x['cli'], x['how'], x['frm']) for x in part.held()]` (held() includes orphans). Read outside the lock.
- `read_scope`: `fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)`; `st = os.fstat(fd)`; `st.st_nlink == 0` → None; read `cpu.stat` (`usage_usec`), `memory.current`, `memory.peak` with `os.open(name, os.O_RDONLY, dir_fd=fd)`; a file that fails → that field None; both `cpu.stat` and `memory.current` failing → None; always close fd. Epoch `f'{BOOT_ID}:{st.st_ino}'`. Any OSError opening the folder → None.
- Scope: group by path; keys from the highest `n`; `scope` None → skipped; `BOOT_ID` None → `readings` returns `say(out, 1, part.fail_text('readings: cannot read the boot id'))`.
- Load: `running = len(held)`; `mem` None if any held has scope None or its folder read gives None or `mem` None; else sum over distinct paths. series `part.root`, epoch `LOAD_EPOCH`.
- `project`: D4 exactly; `Decimal(repr(x))` for floats, `Decimal(x)` for ints; `quantize(Decimal(1), ROUND_HALF_EVEN)`; reject bool, negative, NaN/inf.
- `ecakdom.py`: `if sub == 'readings': return ecakstat.readings(self, rest, out)` before the BUTTONS line; header comment lists readings. `ecakhelp.py`: a row `('readings <format>', 'typed snapshots (aos-spec/cost/type stat.md): eca.load/v1, one line for this eca kernel; eca.scope/v1, one line for each cgroup of a slot held', [('<format>', 'eca.load/v1 or eca.scope/v1')])` after `status`; `| readings <format>` in `USAGE` before `| help`.

## Tasks

- **T1 (sol)**: `spec/agent/eca/kernel/costs/readme.md` (D5 first bullet, Contents table), `costs/scope/{readme.md,type.json,samples.json}`, `costs/load/{readme.md,type.json,samples.json}`. Scope readme has the projection rule (D4) and the extra keys (D1). Samples: add, sub, merge, compare (bigger, and a diff without `mem_peak` still comparable), extra keys dropped by sub; load: sub, merge, compare. Expected replies must follow the kind rules of `spec/cost/type/main.md` exactly.
- **T2 (sol2)**: `costs/scope/decl/check-scope`, `costs/load/decl/check-load`, executable Python, copies of `spec/llm/costs/tokens/decl/check-tokens` with the format changed (read it fully first).
- **T3 (sol3)**: new `spec/agent/eca/kernel/impl/stat.md` (D2, D3 for the standard K, plus "not the limit readings"); `spec/agent/eca/kernel/readme.md` Contents rows for `costs/` and `impl/stat.md` and the "Runnable files" line (D5); `impl/readme.md` a row; `decl.json` one more require at the end + `_note` sentence: `aos req "$AOS_OBJ" eca-kernel readings` exits 2 with stdout naming both formats; `readings eca.load/v1` prints exactly one line, JSON, format `eca.load/v1`, series = `$AOS_OBJ`, `value.running` an integer ≥ 0 (guard with the probe as the others do).
- **T4 (sol4)**: `ecakstat.py`, `ecakdom.py`, `ecakhelp.py` as above; `lib/agent/eca/kernel/README.md` (entry line: words list gets `readings`) and `docs/01-modules.md` (one line for ecakstat).
- **T5 (sol5)**: `test/eca/stat.sh` (harness `eca-stat`, shape of `test/eca/kernel-line.sh`: own root, `kernel exec --name eca-kernel`) with a Python driver `test/eca/stat.py` beside it; register in `test/run` (after `eca-kernel-line`), `test/README.md`, `test/eca/README.md`. Driver holds slots with `ecakconn.Conn` from `$AOS_HOME/lib/agent/eca/kernel` (`ask(['take', cli, '--from', 't'])`, then `send('scope <path>\n')`, keep it open); makes scopes with `systemd-run --user --scope --quiet --collect --unit=aos-ecastat-<pid>-<k> -- sh -c '<loop>'` and finds the folder in `/proc/<child pid>/cgroup` (`0::` line, under `/sys/fs/cgroup`). Validates lines with `aos_stat` (`ops(<type dir>)`, `diff`) from `$AOS_HOME/lib/base` and the type folders under `$AOS_HOME/spec/agent/eca/kernel/costs/`. Cases: design D7 1–8. Every scope and process it starts is stopped in a trap/finally. Skip (print `SKIP` and count 0) the cgroup cases when `systemd-run --user` fails.
- **T6 (sol7)**: time fix D6: `spec/cost/time/readme.md`, `spec/cost/time/.convert` comment line 2 only, `spec/cost/readme.md` Contents line for time, `spec/cost/time/samples.json` one merge sample (two `{"sec":10}` → `{"sec":20}`; check the merge request shape used in `spec/cost/money/samples.json` or `spec/cost/type/main.md` samples section).
