This file contains the details of the timer spec; each section uses the corresponding rule's heading from main.

# timer: details

← [timer](readme.md)

## timer add

- D: a positive integer number of seconds, optionally with a unit `s`, `m`, `h`, `d` (`90`, `10m`, `1d`); at least 1 second. This is a fixed duration in seconds, not a calendar interval.
- T: `09:00` (the next 09:00), or `2026-12-08T09:00`, `2026-12-08T09:00:00+08:00` (ISO 8601, no spaces). Without a time zone, use local time.
- If a one-time timer's T has already passed, return a non-zero exit code and explain in English on stdout. With `--every`, schedule the next run on the schedule grid.
- `--` is always required, even without argv. Everything after `--` is the target; timer does not parse it.
- `<target>` must be an absolute path (recognized per "How absolute paths are recognized" in aos-spec/proc), or a replaced word per "Words with $" in aos-spec/base/req. `add` does not check whether the target exists.
- To send a request, use a program that sends it as the target (example in "It cannot wake itself").

## timer rm and ls

The columns of `ls`: name TAB next TAB schedule TAB missed TAB last exit code TAB target.

- The missed column is `once` or `skip`.
- For a timer not yet called, the exit code is `-`.
- For a timer whose last run could not be called, the exit code is `cannot-be-called` (see "Failure" in main).
- Times use local time with the time zone.
- The target column prints the unreplaced form, per "Words with $" in the details of aos-spec/base/req.

## It cannot wake itself

```
P agent timer add --at 09:00 -- $AOS_HOME/bin/aos req P kernel wake 3
```
