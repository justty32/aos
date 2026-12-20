This file continues item 3 of alt-audit-1220 (03-test-gaps.md): remaining test cases for base and proc, ranked per domain; setup names are in 03-test-gaps.md.

# Test gaps — base and proc

Each case has a name, a priority (1 is highest), the spec rule as `file:line`, its steps, the expected result and what model it needs. Unless noted, the model is none.

## base (~590 rules; ~75 tested, ~60 of them the decl checker)

Cases are ordered by value.

**Probe proc.** It is used by base cases 3–7 below:
- It is tree-core's bare proclib proc, with DOMAIN `probe`.
- Its `dom` words:
  - `argv` prints `json.dumps(argv[1:])`;
  - `stdin` prints the byte count of its stdin;
  - `big N` writes N bytes;
  - `err` writes `to-err` to stderr and `to-out` to stdout, and returns 5;
  - `sleep S`.
- It writes its pid to `$W/probe.pid`.
- `PR=$R/kernel/procs/probe`.

1. **req-stale-sock-no-fallback** | 1 | `base/cmd/req.md:36,41,53`, `call-detail.md:9`
   - Setup: `$W/st/.exec` touches `$W/ran`; `$W/st/.sock` is a bound but unlistened socket.
   - Steps: `aos req $W/st x`; `aos call $W/st x`.
   - Expected:
     - req: rc 126 `… is not running (cannot connect …)`;
     - call: rc 2 `answers both ways … aos call does not choose`;
     - `$W/ran` is absent.
2. **req-kill9-cleanup-restart** | 1 | `base/req/main-detail.md:66` "cleaned up by the kernel that manages it"
   - Steps: `kill -9 $(cat $W/probe.pid)`; then `kernel start probe`.
   - Expected:
     - within 5 s, `$PR/.sock` and `$PR/probe/.sock` are gone;
     - `aos req $PR state` gives rc 127 `takes no requests now`;
     - after `kernel start probe`, `state` gives 0.
3. **req-concurrent** | 1 | `base/req/main.md:11` (one request, one reply)
   - Steps: `aos req $PR probe sleep 3 &`; `aos req $PR probe argv x`.
   - Expected: the second gives `["x"]` in ≤1 s; the first gives rc 0 `woke`.
4. **req-sizes** | 1 | `base/req/main-detail-frame.md:12-16`
   - Steps: `aos req $PR probe big 5000000 | wc -c`; `head -c 3000000 /dev/zero | aos req $PR probe stdin`.
   - Expected: `5000000` and `3000000`, both rc 0.
5. **req-stdin-unread-no-hang** | 1 | `base/cmd/req.md:71` "stdin not yet sent is dropped silently"
   - Steps: `timeout 10 sh -c 'yes | aos req "$1" probe argv a' x $PR`.
   - Expected: rc 0 (not 124), `["a"]`, empty stderr.
6. **req-argv-roundtrip** | 1 | `base/req/main-detail.md:34-45` (first-line quoting)
   - Steps: `aos req $PR probe argv 'a b' '' '"q' $'t\tb' 'x　y' '$HOME' "'s'"`.
   - Expected: the same argv back, byte for byte.
7. **req-e-frames-separate** | 2 | `base/cmd/req.md:27`
   - Steps: `aos req $PR probe err`.
   - Expected: rc 5, stdout `to-out`, stderr `to-err`.
8. **mt-recursion-guard** | 1 | `base/main-metatable.md:49`
   - Setup: `$W/mt/.remove` runs `exec aos rm "$AOS_OBJ/$1"` and logs each call.
   - Steps: `timeout 10 aos rm $W/mt/a`.
   - Expected: rc 0, `a` gone, the log has 1 line. No boot.
9. **mt-multipath-refuse** | 1 | `base/cmd/main.md:95`, `main-detail.md:50`
   - Steps: `aos rm $W/mt/b $W/plain/c`.
   - Expected: rc 2 `rm got more than one path and … has a remove metatable … nothing done`; both files stay.
10. **mv-across-refuse** | 2 | `base/cmd/main.md:102`
    - Steps: `aos mv $W/mt/b $W/plain/`.
    - Expected: rc 2 `mv across folders and … has a remove metatable: not done`; b stays.
11. **later-timeout-kills-group** | 1 | `base/req/later.md:81` "R kills the whole group"
    - Steps: `q timer add -t 1 --after 1 -- /bin/sh -c "sleep 60 & echo \$! >$W/g.pid; sleep 60"`; sleep 4.
    - Expected: `kill -0 $(cat g.pid)` fails; timer ls field 5 is `124`.
    - Model: fake-llm, never called.
12. **later-dollar-refused / later-cannot-be-called** | 2 | `base/req/later.md:44,70`
    - Steps: `timer add --after 60 -- '$HOME/x'`; then `timer add --name nc --after 1 -- '$AOS_NOPE/x'`.
    - Expected:
      - the `$HOME` add gives rc 2 `$HOME is not replaced`, and nothing is added;
      - the `$AOS_NOPE` add gives 0; after it fires, `ls` field 5 is `cannot-be-called`.
13. **ext-add-rm-persist** | 1 | `base/ext/main.md:32,40`, `main-detail.md:13-24,72`
    - Steps: `q ext add image` twice; `q ext rm compact` twice; `rs`; `q ext ls`.
    - Expected:
      - `carries image now` / `already`, and `took off compact` / `does not carry`, all rc 0;
      - meta.json has `ext-added` `["image"]`, `ext-deleted` `["compact"]`, and `ext-original` unchanged;
      - after restart, image is there and compact is not.
14. **ext-broken-meta-kept** | 2 | `base/ext/main-detail.md:17,64-68`
    - Steps: write `{bad` into the stopped agent's `agent/meta.json`; start; `ext add image`; restart.
    - Expected: it starts; the file still holds exactly `{bad`.
15. **req-pointer-file** | 2 | `base/req/main-detail.md:16-25,70-74`
    - Setup: a TCP stub on 127.0.0.1:0 writes `$W/pt/.sock` = `tcp 127.0.0.1:PORT tok`.
    - Expected: the right token gives rc 7 `hi`; a wrong answer to the token gives rc 125; a dead stub gives rc 126 within 2 s.
16. **help-timeout-kills** | 2 | `base/cmd/help.md:68`
    - Setup: `$W/hang/.exec` sleeps 30.
    - Steps: `aos help $W/hang`.
    - Expected: it returns within 4 s with `no answer to help within 2 s`, and the hang pid is gone. The exit code is not fixed by the spec: rc 1 today, `aoshelpobj.py:107`.
17. **write-refusals** | 2 | `base/cmd/main-detail.md:37-43`
    - Steps: `aos write` to `$R/.sock`, to a folder, and to a new name under a create metatable.
    - Expected: rc 2 each with the exact line; the kernel still answers. The folder case is in the in-flight cmd decl; the other two are not.
18. **home-untouched** | 2 | `base/home/main.md:66`
    - Steps: `touch $W/stamp` before boot; at the end of any harness, `find "$H" -newer $W/stamp`.
    - Expected: empty output. This catches `__pycache__` or state written into the home.
19. **iface-symlink** | 3 | `base/home/main-detail.md:23,25`
    - Steps: python `aosiface.need('z',{'AOS_IFACE_DEFS':'$W/if2'},print)` with `if2/z` a link to `real/z`; a name found in two folders must raise ValueError naming both.
    - Expected: today the link case fails (finding 3).

## proc (~545 rules incl. limit; ~14 tested)

`st` = the stub `echo "$TOK $PWD" >>$AOS_PROC_SELF/seen; exec sleep 300`.

1. **kernel-kill-cleanup** | 1 | `proc/kernel/main.md:70`, `main-restart.md:81-85`, `main-detail-restart.md:36-47`
   - Setup: a python stub that ignores SIGTERM. It binds `P/.sock` and `P/d/.sock`; writes `P/state`, a regular `P/x.sock`, `P/keep.in` and `P/data`; and starts a child.
   - Steps: `kernel kill k`.
   - Expected:
     - rc 0 in 5–8 s;
     - `.sock`, `state`, `x.sock` and `d/.sock` are gone; `keep.in`, `data` and `d/` stay;
     - the child is dead; ls shows `stopped`.
2. **kernel-nested-kill-start** | 1 | `proc/kernel/main-restart.md:103-104`
   - Steps: an inner kernel `k`, with `c` under it; `kernel kill k`.
   - Expected:
     - c is dead and k's `registry.json` has c `sleeping`;
     - `kernel start k` brings c back `running`.
3. **ns-kernel-path-refused** | 1 | `proc/ns/kernel.md:35` "If ro or rw lists X … do not start"
   - Steps: lists `{"fs":{"ro":["$R"]}}`, `{"fs":{"rw":["$R/kernel"]}}` and `{"fs":{"ro":["$R/kernel/registry.json"]}}`; also `--cwd $R/kernel`.
   - Expected: each gives rc≠0 `in the endpoint of the kernel`, and `kernel ls` is unchanged.
4. **ns-fs-rules** | 1 | `proc/ns/main.md:58-73`
   - Setup: list `ro:[$W/ro]`, `rw:[$W/ro/out]`, `hide:[$W/ro/out/sec]`.
   - Steps: the stub tries, in order:
     1. read `ro/a`
     2. write `ro/b`
     3. write `ro/out/c`
     4. read `out/sec/s`
     5. read `$W/other/x`
     6. the private `/tmp`
     7. write `P/ns/list.json`
   - Expected: `1 0 1 0 0 tmp0 1 rec0` on the first start and after kill/start.
5. **ns-net-off** | 1 | `proc/ns/main-detail.md:61` "ports opened by others on this machine are also unreachable"
   - Setup: the harness listens on 127.0.0.1:0.
   - Expected: `{"net":"off"}` gives `refused`; the control `{}` gives `reached`.
6. **ns-ps-own** | 1 | `proc/ns/main.md:89`
   - Setup: an outside `sleep 300`, pid SP.
   - Steps: the stub with `{"ps":"own"}` checks `/proc/SP` and `kill(SP,0)`.
   - Expected: not visible, and the kill is denied.
7. **ns-shared-list** | 1 | `proc/ns/kernel.md:22-26`
   - Steps: write `$R/kernel/ns.json` `{"fs":{},"net":"off"}`, then exec:
     1. with no `--ns`;
     2. with `rest open`;
     3. with ns.json set to `{bad`;
     4. with ns.json removed.
   - Expected:
     - (1): the record lists ns.json;
     - (2): the result is narrowed to hidden + net off;
     - (3): refused;
     - (4): no record.
8. **ns-proc-root-escape** | 2 | `proc/ns/kernel.md:32` "cannot see its managing kernel"
   - Steps: the stub connects to `/proc/$KPID/root$R/kernel/.sock` under `rest ro`, under `{"net":"off"}` and under `{"fs":{}}`.
   - Expected: refused in all three. My bwrap approximation already refused this (EACCES); keep it as a regression case.
9. **log-trim-on-start** | 2 | `proc/log.md:49` "exceeds 1 MiB, keep the last 64 KiB, starting at a whole line"
   - Steps: fill `P/l.txt` with 1.3 MiB of lines; `kernel start`.
   - Expected: ≤65536 B plus the separator, the first line whole, and a `kernel: starting` line at the end.
10. **kernel-rename-busy-and-moves** | 2 | `proc/kernel/rename.md:35,38`
    - Steps:
      1. `rename p q` during a slow kill;
      2. `rename p q` after the kill;
      3. `rename q q`, `q -x`, and `q <running id>`.
    - Expected:
      - (1): rc≠0 `has not answered yet`;
      - (2): rc 0, and `procs/q` holds its log;
      - (3): each refused, nothing changed.
11. **kernel-rename-journal-recover** | 2 | `proc/kernel/rename.md:46` "never both names, never neither"
    - Steps: with the kernel shut down, write `rename.json` `{"from":"a","to":"b"}`, with and without a matching `mv`; boot.
    - Expected: one name (`b` with the mv, `a` without), and the journal is gone.
12. **kernel-registry-unreadable** | 2 | `proc/kernel/impl.md:34`
    - Steps: write `{bad` into `registry.json`; `aos-boot`.
    - Expected: rc 1 `not JSON`; the file is byte-identical and no kernel holds the lock.
13. **kernel-one-per-root** | 2 | `proc/kernel/impl.md:28-29`
    - Steps: `aos-kernel $R` while a kernel is up.
    - Expected: rc 3 `served by another kernel already`; the pid file and `ls` are unchanged.
14. **kernel-registry-off** | 2 | `proc/kernel/registry.md:13`
    - Steps: write `conf.json` `{"registry":"off"}`; exec a; reboot.
    - Expected: `ls` is empty, there is no `registry.json`, and `procs/a` is kept; a new `--name a` is refused `is there already`.
15. **hook-block-order-timeout-missing** | 2 | `proc/hook/main.md` "Several blocking hooks", "A hook cannot be called"
    - Setup: on an llm kernel, two `-b` hooks `h1` (`exit 1`) and `h2` (touches a file); then a `-b -t 1` hook that sleeps 30; then a non-executable hook.
    - Expected:
      - h1/h2: rc 5 with h1's text, and h2 never ran;
      - the sleeping hook: rc 5 in <3 s;
      - the non-executable hook: the call passes, with a log line `could not be started`.
16. **limit-refuse-and-broken** | 2 | `impl/std/limit/main.md:66,72,80-84`
    - Steps: `limits.json` `[{"cost":"calls","who":"all","per":"run","max":1,"then":"refuse"}]`; 3 calls; then `[{"cost":"nope"}]`.
    - Expected:
      - the 3 calls give rc 0, 0, 5 (`over limit 1 … used 2, max 1`);
      - the broken file makes calls rc 1 and `limit ls` rc 0;
      - `limit set 1 x` gives 2 and `set 9 1` gives 1; the file is unchanged.
17. **ns-start-rereads-lists** | 2 | `proc/ns/kernel.md:49-52`
    - Steps: kill; break the list; `start`.
    - Expected: rc≠0 and `stopped`. Through a reboot, the others still wake while this one stays `sleeping`.
18. **ns-bad-lists** | 3 | `proc/ns/main.md:134-140`
    - Steps: try lists with an unknown key, `net on`, a missing path, a relative path, `env` `1A`, `mem` `2X`, and `/proc`.
    - Expected: each refused, naming the list or the key; nothing started.
19. **exec-refusals** | 3 | `proc/kernel/exec.md:53-71`
    - Steps: a `--name` in use; `--env AOS_KERNEL=x`; `--log ../x`; `--cwd rel`; a stub `echo boom; exit 3`.
    - Expected: each refused with nothing started; the stub gives `ended at once (exit 3)` with `boom`.
