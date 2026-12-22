This folder defines cost types and stats.

# cost: types and stats

← [spec](../readme.md)

Two questions can be answered independently:

- What can you do with a measurement? A cost type defines its units and operations.
- What is measured about a proc? A stat gives the measured values in a named format.

This spec defines no policy, discovery, enforcement, or registry.

## Why

Costs have different units, and comparing them can require a rate. Declared conversions let callers supply that rate without losing the raw readings.

## Contents

| File | What it is |
|---|---|
| [type/](type/readme.md) | Defines cost types and their operations, and gives the formats for stats and snapshots. |
| [concept/](concept/readme.md) | Defines the promises that cost types can fit. |
| [money/](money/readme.md) | Defines money amounts and currency exchange. |
| [hourly.md](hourly.md) | Defines the money-per-hour input format. |
| [time/](time/readme.md) | Defines seconds of work and conversion to money with an hourly rate. |
