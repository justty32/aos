A stat holds typed values, and a snapshot places them in a measurement history.

# type: stats and readings

← [type](readme.md)

## Stat

A stat is `{"format": "<name>", "value": {...}}`. `format` names the cost type. `value` is a flat JSON object keyed by field name. Label values are strings or `null`; other declared values are JSON numbers or `null`, not booleans. Operations take stats as operands.

## Snapshot

A snapshot is a stat with three more keys:

- `series`: an opaque string chosen by the producer for what was measured.
- `epoch`: an opaque string chosen by the producer for one unbroken counting history.
- `at`: UTC text in the form `YYYY-MM-DDTHH:MM:SS[.fff]Z`. Compare it as a time, with a missing fraction counting as `.000`.

## Diff and continuity

Diff takes an earlier and a later snapshot. It has no result if `format`, `series`, or `epoch` differ, or if the earlier `at` is later than the later `at`. A counter that went down also breaks the whole pair.

The producer changes `epoch` on every reset and whenever it deletes history already counted. Moving files without losing history keeps the epoch.

For a continuous pair, use the type's `sub` operation on the two stats. A counter absent from both snapshots stays absent. A counter that is `null` on either side or absent on only one side gives `null`, never zero. The result is `{"format": "<name>", "from": "<earlier at>", "to": "<later at>", "value": {...}}`.

A snapshot taken before a run ends does not measure the whole run. The reader calculates its own rates.

## `readings <format>`

A proc may offer `readings <format>`, where `<format>` is one of the live formats listed in its spec. The reply has one snapshot as JSON per line and one line per series.

## Bare readings

Bare `readings` keeps the existing flat reply byte for byte where one exists. If there is no such reply, it exits 2 and names the formats offered.

## Stacked readings

A proc lists the live formats its root answers in `meta.json` under `interfaces`. `X readings kernel.use/v1 [-t <seconds>]` at a kernel gives its own lines (aos-spec/proc/kernel/costs), then unchanged those of each running proc it started that lists the format, asked at once with less time than it has. For such a proc without a whole reply in time it writes one line `below` with `null` numbers, and counts all below it as that proc. A process belongs to the proc its environment names, else to the nearest above it, and is told once. Lines without `sum` may be added; a line with `sum` is a kernel's own total, never added to them. No line holds a pid, an argument, an environment value or message text.

## Merge by labels

Group stats of one type by the caller's list of labels. Drop the other labels before merging each group and return one stat per group, in the order the groups first appear. If a label marked `keep` is not in the list, return `invalid` instead of dropping it.
