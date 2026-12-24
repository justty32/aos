This file covers the "exec --end-behavior" branch of the kernel spec: starting a proc again when it ends by itself, how often, and when the kernel gives up; details are at the end.

# kernel: starting again what ended by itself

← [kernel](readme.md)

`exec`, `start`, `sleep`, `wake`, `kill`, state: see main. `--boot-behavior`: see the branch [exec.md](exec.md); `set`: see [set.md](set.md); the keys of `ls -j`: see [ls.md](ls.md). X is the kernel's endpoint.

## exec --end-behavior

`exec --end-behavior stay|on-failure|always` says what happens when this proc ends by itself:

- `stay`, the default: it stays `stopped`.
- `on-failure`: it is started again unless it ended with exit code 0. A signal the kernel did not send is a failure too.
- `always`: it is started again whatever its exit code, also after its own `ctl stop`.

A proc stopped on purpose is never started again by this: `kill`, `sleep`, `rm`, and the kernel stopping.

The kernel waits a little before each start, longer each time. When it has started the proc `restart_tries` times within `restart_window` seconds and it ends once more, the proc is left `stopped`; `ls` says so, and `start` starts it with all its tries again. `X/kernel/conf.json` may hold:

| Key | Value | Default |
|---|---|---|
| `"restart_tries"` | How many starts within the window; `0`: none | 3 |
| `"restart_window"` | Seconds | 600 |
| `"restart_waits"` | Seconds before the first start, the second, and so on; the last one repeats | `[2, 10, 60]` |

## Details

### exec --end-behavior

- Another value returns exit code 2.
- Until its next start the proc is `sleeping`, with `by` set to `self`, and `ls -j` shows `restarting`. So a kernel that stops, or is cut off, in between wakes it when it starts again (unless `--boot-behavior stay`). `start` and `wake` start it at once; `kill`, or `set` to `stay`, leaves it `stopped`; `sleep` leaves it `sleeping` with no start to come. For these two calls `by` then says `kill` or `sleep`.
- The start is the same as a `wake`: its lists, log, and env as they are then. When the lists of a proc shut in cannot be applied, the kernel tries again as described in "When the kernel stops and starts again" in [main-detail-restart.md](main-detail-restart.md).
- A start that fails or ends at once counts as one of the tries. But when `exec`, `start`, or `wake` asked for the start and it ends at once, the one who asked is told ("target exits right after start") and the kernel does not start it again.
- `start` and `wake` make the count begin again, and so does a kernel that starts again. Starts older than the window do not count.
- For a run taken back after the kernel was cut off, the exit code is unknown: it counts as a failure unless it stopped in order (`clean` in [ls.md](ls.md)). When other processes are still alive on the instance after such a run, it is not started again.
- The setting that holds when the proc ends counts. `set` with this flag alone also works on a running proc (see [set.md](set.md)).
- The keys of `conf.json` are read anew each time. `restart_tries` is a whole number, 0 or more; the seconds are numbers from 0 to 86400, the window above 0. For a value that does not fit, the default is used, and the kernel's log says so.
