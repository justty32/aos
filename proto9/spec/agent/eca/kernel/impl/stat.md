This branch defines the standard eca kernel's typed snapshots of scopes and load.

# kernel: typed readings

← [implementation](readme.md)

K is the endpoint of the standard eca kernel. For the offered formats and argument checks, see aos-spec/agent/eca/kernel/costs. For snapshot fields and continuity, see aos-spec/cost/type stat.md.

## Reading live values

`eca-kernel readings <format>` answers while K is stopping, as `eca-kernel queue` does. It takes a fresh reading without changing the slots, judging callers, or writing to the ledger. Each snapshot has `at` in UTC with milliseconds (`YYYY-MM-DDTHH:MM:SS.fffZ`).

These snapshots are not the limit readings in [main.md](main.md). Limit readings count the asker and treat unmeasured slots as zero; typed readings do neither.

## Scope snapshots

For `eca.scope/v1`, print one snapshot per distinct cgroup folder among held and orphan slots, sorted by `series`. Waiting slots and slots without a readable scope give no line. With no scopes to report, print nothing and exit 0. If two slots name the same folder, take `cli`, `how`, and `from` from the slot with the highest number.

`series` is the folder's absolute path. `epoch` is `<boot id>:<folder inode>`. K reads the boot id once at startup. If it cannot read the boot id, a scope request exits 1 with `readings: cannot read the boot id` after K's prefix. The snapshot's `at` is the time of the reading.

K copies the slot paths under its lock and reads the folders outside the lock. It opens each path with `O_DIRECTORY`, reads the inode and link count with `fstat`, and opens the measurement files relative to that folder descriptor. If the folder cannot be opened or its link count is zero, omit the snapshot.

`value.cpu_usec` is `usage_usec` from `cpu.stat`; it is not the rebased cpu from the ledger. `value.mem` is `memory.current` in bytes, and `value.mem_peak` is the raw `memory.peak` in bytes. A file that cannot be read gives `null` for that field. If neither `cpu.stat` nor `memory.current` can be read, omit the snapshot.

## Load snapshot

For `eca.load/v1`, always print one snapshot. `series` is K's root path, and `epoch` is a random token made at K's start. `value.running` counts held and orphan slots, not waiting slots or the asker.

`value.mem` sums `memory.current` over the distinct cgroup folders, each counted once. If any counted slot has no scope or its `memory.current` cannot be read, `mem` is `null`. If no slots are counted, `mem` is zero.
