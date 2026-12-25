This file contains the details of the timer spec; each section uses the corresponding rule's heading from main.

# timer: details

← [timer](readme.md)

## timer add

- D: a positive integer number of seconds, optionally with a unit `s`, `m`, `h`, `d` (`90`, `10m`, `1d`); at least 1 second. This is a fixed duration in seconds, not a calendar interval.
- T: `09:00` (the next 09:00), or `2026-12-08T09:00`, `2026-12-08T09:00:00+08:00` (ISO 8601, no spaces). Without a time zone, use local time.
- If a one-time timer's T has already passed, return a non-zero exit code and explain in English on stdout. With `--every`, schedule the next run on the schedule grid.
- A timer's times must be ones that `ls` can print. T, the next run, and now + D must all fall in the years 1 to 9999 (the implementation may leave out a day at each end); otherwise `add` adds nothing and exits 2 (usage error).
- `-t`: a finite number of seconds above 0; anything else (`0`, `nan`, `inf`) is a usage error too, exit 2.
- `<target>` must be an absolute path (recognized per "How absolute paths are recognized" in aos-spec/proc), or a replaced word per "Words with $" in aos-spec/base/req. `add` does not check whether the target exists.
- `add` waits for the end of its stdin, and adds nothing when the caller goes away first (see "The end of the input" in aos-spec/base/req). For no stdin, give an empty one (`< /dev/null`).
- To send a request, use a program that sends it as the target (example in "It cannot wake itself").

## timer is carried on

A kept list that is there but cannot be read (cut short, empty, not JSON, or a timer in it without what `ls` and the clock need) is handled per "Carrying on after a new install" in aos-spec/proc/updatable: the agent does not start, says in one line which file and why, and leaves the file as it was. No file means no timers were kept.

When the list cannot be written (a full disk), the timers go on from memory, and status and the log say so as in "When the instance cannot be saved" in aos-spec/agent. `add` then adds nothing: a non-zero exit code and an English explanation on stdout. `rm` still takes the timer out, but it may be back after a restart if no save works before the agent ends.

## Timers from the source

The file is a JSON object. Each key is a timer's name (the rules of `--name` in `add`); each value is a JSON object:

| Key | Required | What it holds |
|---|---|---|
| `"run"` | Yes | Target and argv, per "Written in a file" in aos-spec/base/req: one line of text as a string, or an array of strings. A relative target counts from `S/agent/timer/` |
| `"every"`, `"after"`, `"at"` | As in `add`: one of them, `"at"` may come with `"every"` | D or T, as for the flags of the same name |
| `"missed"` | No | `once` (the default) or `skip` |
| `"timeout"` | No | Seconds, as `-t` (60 by default); a finite number above 0 |
| `"stdin"` | No | Text given as stdin to each run, as the stdin of `add` (empty by default) |

- Any other key in a timer's object is allowed and ignored. "The same definition" compares only the keys above, with defaults filled in: a change in other keys keeps the timer as it is.
- A one-time timer from the file is removed once called, as usual; the next start adds it again while the file still names it (`"after": "10m"` runs 10 minutes after each start).
- An entry that cannot be added (not an object, no `"run"`, a value `add` would refuse, or text that is not valid Unicode or holds a NUL): skip it, keep the others, and put a one-line warning in status naming the file, the timer, and why. A timer of that name from the file is removed.
- A file that exists but cannot be read as a JSON object: change nothing in the list, and put a one-line warning in status.
- In `ls -j`, a timer from the file has `"source": true`, any other `"source": false`.

Example (the target words with `$` are replaced at each run, per "Words with $" in aos-spec/base/req):

```
{"morning": {"at": "08:00", "every": "1d", "missed": "once", "timeout": 180,
             "run": "$AOS_HOME/bin/aos req $AOS_CHORES_WINDOW agent say good morning",
             "note": "any other key is ignored"}}
```

## timer rm and ls

What the columns of `ls` hold:

- For a timer not yet called, the exit code is `-`.
- For a timer whose last run could not be called, the exit code is `cannot-be-called` (see "Failure" in main).
- Times use local time with the time zone. A next run that cannot be printed (kept in a list from before `add` refused it) is `-`, and `"next": null` in `ls -j`.
- Each line of `ls -j` is valid JSON: a kept `"timeout"` that is not a finite number is null.
- The target column prints the unreplaced form, per "Words with $" in the details of aos-spec/base/req.

## Due

A run belongs to the timer that started it, not to its name. After `rm`, a timer added under the same name is a new one: a call of the removed timer still in progress does not make the new timer skip a run, and its exit code is not shown for the new timer.

## It cannot wake itself

```
P agent timer add --at 09:00 -- $AOS_HOME/bin/aos req P kernel wake 3
```
