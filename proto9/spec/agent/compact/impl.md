This file is the implementation file of the compact extension: the two compacting hooks the standard implementation ships, where they are, and how their thresholds are set.

# compact: implementation

← [compact](readme.md)

Nothing in this file is required by the spec: another implementation may ship other hooks, choose other numbers, or ship none.

## No automatic compacting

Two notify hooks ship in `$AOS_HOME/lib/agent/compact/`. Neither is registered by default. Register one with its absolute path or a replaced word (see "Words with $" in aos-spec/base/req), for example `X agent hook llm add $AOS_HOME/lib/agent/compact/compact_auto`.

### compact_auto

- Event: `llm`. When the call's usage `ctx` (`in` when there is no `ctx`) is over the line, it calls `X agent compact`.
- The line is the number in `X/agent/compact_at` (one line); 100000 when there is none.
- It leaves alone the summary's own call, a call with no usage, an agent on an llm run with `--fresh` (`eca-llm`, and the three direct programs in the implementation file of aos-spec/llm), and an eca whose CLI compacts by itself: one carrying claude, with the compact item, which it carries by default (see "Automatic compacting is the CLI's" and "compact is on by default" in aos-spec/agent/eca/claude). It asks the agent which case it is (`X agent compact --who`, not in its help).
- Right after a compact it waits until 12 entries follow the summary, unless the usage is over 1.5 times the line.

### compact_idle

- Event: `done`. Each `done` sets one timer on X, named `compact-idle`, that calls `X agent compact` after a time. A new round before then moves the timer.
- The time is in `X/agent/compact_idle` (one line, a timer duration such as `3600` or `1h`); 1 hour when there is none.
