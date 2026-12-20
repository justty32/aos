Second reproduction batch of alt-audit-1220, part 3: the proc, quality and llm findings, new misbehaviour seen while running, and the cleanup (setup and verdict table in 08-repro.md).

# 08 — reproductions, part 3

Same env and conventions as 08-repro.md.

## 21. 01-proc M2 — stop during wake_all

`K2` = `kernel exec --name K2 --log log.txt $E/t/K2src` (`.exec → lib/proc/kernel/kernel`); under it `s1`…`s30` = `t/slow.sh` (never opens `.sock`, so each wake waits 0.8 s). `kernel kill K2` puts all to sleep.

With 10 procs: `kernel start K2` (rc 0 at 0.07 s), at 1.5 s `aos req $K2 ctl stop` → rc 0. Each second after: `K2/state` = `running` and `aos req $K2 kernel ls` rc 0 until 7.8 s, while the number of `sleep 300` grew 2,4,5,…,10; K2 stopped at ~8.9 s ("stopped (10 put to sleep)").

With 30 procs: `kernel start K2`, at 1 s `aos req $R kernel kill K2` → rc 0 after 21.1 s (KERNEL_WAIT, then SIGKILL). Then: top says `K2 stopped`; 27 `sleep 300` alive (cwd under K2's procs); K2's registry: 27 `running`, 3 `sleeping`; K2/log.txt ends with "s27 started". REPRODUCED as the finding describes. All 27 killed by pid.

## 22. 01-proc M4 — ns without `ps`

List `t/nsfs.json` = `{"fs":{}}`.
```
t/nsfork.sh: trap '' TERM; sleep 301 &; loop
kernel exec --name nf --ns t/nsfs.json --log log.txt t/nsfork.sh ; kernel kill nf → rc 0 after 5.04 s; ls: nf stopped
  sleep 301 alive: ppid 1-level (778), pgid = bwrap's, other mount ns than mine
t/nssetsid.sh: setsid sleep 302 &; sleep 1; exit 0
kernel exec --name ns2 … → ends by itself; ls: ns2 stopped; sleep 302 alive (own session, sandbox mount ns)
```
REPRODUCED (both). Killed by pid (`kill -9` for the one ignoring TERM).

## 23–26. 01-proc L1, L2, L3, L4, L6

L1: nested kernel K3; first `exec --ns t/nsnet.json` 0.87 s, second 0.85 s; first `--ns t/nsmem.json` 0.89 s with a concurrent `kernel ls` answered in 0.035 s. NOT REPRODUCED here: the probes are fast on this machine (the finding's 10 s probe wait is a worst case).

L2: nf stopped, `nf/ns/list.json` = `{"fs": {"rest": "hidden"}}`, `nf/ns/tmp/marker` made; list file changed to `{"fs":{},"net":"off"}`; `nf/log.txt` replaced by a symlink.
```
kernel start nf → "cannot start …: …/nf/log.txt is a symbolic link … Nothing was written. …" rc=1
nf/ns/list.json → {"fs": {"rest": "hidden"}, "net": "off"}      nf/ns/tmp → empty (marker gone)
```
REPRODUCED ("Nothing was written" is untrue for `ns/`).

L3/L4: `t/guard.sh` prints `reason-on-stdout`, `noise-on-stderr` (stderr), exit 1.
```
L llm hook before_call add -b $E/t/guard.sh → bad hook name "guard.sh" (give --name) rc=2
… add -b --name guard …; llm call --model fake → "blocked by before_call hook guard: reason-on-stdout\nnoise-on-stderr" rc=5
```
REPRODUCED.

L6 (last step, it stops the root): `l6.py` sends `ctl stop` to `$R` then at once `kernel exec --name late slow.sh` → stop (0,'') at 3.3 ms, `R/state` read right after: `running`; exec at 6.8 ms → "late not started: this kernel is stopping" rc=1. PARTLY: the state lag is there; the start was refused (one try only).

## 27–28. 05-quality

webchat: `t/wcsrc/webchat/conf.json` = `{"port":0}`, `.exec → lib/webchat/webchat`; `kernel exec --name W --log log.txt t/wcsrc` (it listened on a random 127.0.0.1 port; no browser).
```
W/webchat/sessions.json = {"next":3,"sessions":{"s1":{…"stage":"kept","used":120},"s2":{…"stage":"current","used":40}}}
kernel kill W; kernel start W → W webchat ls: s1 kept 120 / s2 current 40   (good file read)
same file with one trailing comma (json.load: "Illegal trailing comma"); restart →
  sessions.json = {"next": 1, "sessions": {}}; webchat ls empty rc=0; log: "… 0 sessions known", no warning
```
REPRODUCED.

userstate (`home/lib/llm/userstate.py <root> afk|back <note>` on root u):
```
2 writers × 150 at once (us2.sh) → writer afk failed 1/150, writer back failed 5/150:
  FileNotFoundError: …/u/agent/.user-state.json.tmp -> …/u/user-state.json (traceback, exit 1)
u/user-state.json made a folder → IsADirectoryError traceback; u/agent/.user-state.json.tmp left with the new state
```
REPRODUCED (both). Interleaved bytes in one file were not seen.

## 29–36. 01-llm MED-3..6, 01-llm-2 LOW-1..4

`stub.py` (127.0.0.1, port 33717, logs each POST): `/ok` normal, `/img` content "x" + `images:[image_url]`, `/list` content as a list of parts, `/m404` 404 `{"error":{"message":"The model vendor-secret-2025 does not exist"}}`, `/drip` headers then 1 byte / 3 s. L's conf got models `drawer` (`/ok`, `media:["image"]`, `media_out:["image"]`, upstream model vendor-secret-2025), `imgout` (`/img`), `smart-good` (`/m404`, vendor-secret-2025), `drip` (`/drip`, `"timeout": 5`).
```
MED-3 openai-image --url …/ok … < [user draw, assistant here + media png, user again]
      → "…message 2: an assistant message carries images (only a user message can) …" rc=2; stub got nothing
      L llm call --model drawer < same → same text with the L prefix, rc=2
MED-4 L llm models → "drawer  image  -  …";  models -j → "media_out": []
MED-6 openai-text / openai-image --url …/img → {"text": "x", …} rc=0 (images gone); L --model imgout → same
      openai-text --url …/list → {"text": [{"type": "text", "text": "hi"}], …} rc=0
LOW-2 L llm call --model smart-good → 'model "smart-good" failed: HTTP 404 from its upstream: {… "The model vendor-secret-2025 does not exist"}' rc=1
LOW-3 L llm call --model fake --from $'a\tb c' → rc 0; llm tokens: "fake TAB a TAB b c TAB 1 TAB 8 TAB 2" (6 columns)
LOW-4 timeout 20 openai-text --url …/drip --timeout 5 → still waiting at 20 s (killed, 124); L --model drip ("timeout": 5) → same
```
LOW-1: `slowaccept.py`: listen(0) on 127.0.0.1:41163 with the accept queue filled, accepts nothing until a file `go` appears, then logs what each connection sends. Model `slowc` → that URL.
```
L llm call --model slowc &  ; queue: "1 running … slowc"; at 1.55 s the client is killed (hang-up)
2 s later: L llm status → idle, queue empty
touch go → slowaccept log: "got 203 bytes: b'POST /v1/chat/completions HTTP/1.1 …'"
```
REPRODUCED: the cut call is still POSTed once the upstream lets it in. MED-5 = item 10 (same code).

## New observations

- N1 (MED, agent/proc): after `kernel kill` of an agent whose blocking `before_llm` hook was running (item 20), the hook process (pid 707308, own session, reparented to 778) kept running and ended by itself 20 s later. The kill's SIGTERM/SIGKILL go to the agent's process group only. Same family as 07 N4 (fake-llm child outliving a kill -9).
- N2 (LOW, kernel): a `kernel start` that races `kernel kill` or `rm --kill` answers "r1 ended at once (signal SIGTERM); it keeps no log …; to see why, start it again with --log … It is kept, stopped". The proc was ended by the other call; after `rm --kill` it is not kept at all. Seen 3 times.
- N3 (LOW, agent): `hook … add -t nan` is saved as `"timeout": NaN` in `save.json`, which is not JSON for strict readers.
- N4 (LOW, blueprint): build compares `dest` with the new copy through the same folder link, so after writing outside `--src` it reports `there` (nothing needed); the change is invisible in its output.
- N5 (LOW, agent): a tool whose `.exec` exists but whose `#!` interpreter does not is reported as "…/.exec: No such file or directory".

## Cleanup

Orphans from items 6, 21, 22 killed by pid after checking ppid/cwd; dead FUSE mount removed with `fusermount3 -u -z`; stubs stopped by pid. `scratch down $E --rm` → rc 1: "live process gone: 583923 … aos req /home/lorkhan/aos/run/kernel/procs/llm-proxy llm call …", a live-tree client call already listed before I started, which ended on its own. No process had argv or cwd under `$E`, nothing mounted there, `scratch status`: `alive: [] of 1 recorded`; then `rm -rf ~/aos/scratch/alt-audit-1220/repro2` (only that folder). `pgrep -u $USER -af $HOME/aos/run | wc -l`: 25 before, 24 after (the missing one is 583923).
