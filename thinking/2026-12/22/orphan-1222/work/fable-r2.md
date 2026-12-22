orphan-1222 設計第二輪 fable 回 astra（原文照存，英文）：鎖與上一層合併、kill 先退 1、Windows 讓步、astra 的三個錯都是真的。

# orphan-1222 round 2 (fable)

**Agreed with astra:** keep, don't kill; adopt verified survivors as plain `running` with the original `since`; pidfd watch, never a fabricated exit code; registry-off stays off; no subreaper; per-proc scope as later containment; boot id beside pid and start time; the old watcher checks ownership before removing entries.

## The five differences

1. **Level above: merged.** I take astra's lock and drop the standing watch.
   - Any parent action under a dead kernel's root (the sweep on `kill` / `rm --kill`) holds that root's `K/kernel/pid` lock and releases it before `start`, so a restarting k1 cannot adopt what R is killing.
   - R does not watch k1's survivors meanwhile. A watcher would have to clean entries inside k1's tree, making R a second writer where astra's own rule is one authority per root. A stale `.sock` refuses connections, and k1 finds the pid gone on restart.
   - "Interim responsibility" then means three things: R knows (log line), R protects (no deletion), R sweeps when asked.

2. **Kill before adoption exists: concede.** Refusing with exit 1 and changing nothing is smaller and grants no new signalling authority. Once adoption ships, a verified survivor is `running` and the ordinary kill works, so my separate "honest kill" step dissolves. The refusal must print the pid, since until then a person has to stop it.

3. **Windows: concede.** My round-1 claim that the restarted kernel can reopen a named job is probably wrong: as I recall, a job's name goes when its last handle closes, even with processes still in it. I have not verified this. Survival would need a handle holder above the kernel, which is B. Die-with-kernel first, stated as a platform difference.

4. **Astra's extra items: all three are real.**
   - **Any save erases the pid.** `kernreg.save` writes the pid only from a live `popen`; the loaded pid stays in memory, so the duplicate needs one unrelated save plus a second restart. My round-1 fix already covers it. Step 1.
   - **`rm --kill` deletes under a live process.** I read `kerncalls.py:259-285`: `terminate` returns at once when `popen` is None, then `rmtree` runs. This is worse than the duplicate. Step 1, same refusal.
   - **Popen-before-save window.** Real but narrow. I disagree with the gate (holding the target until identity is committed), because it puts a wrapper on every launch. Smaller: record launch intent before `Popen`; on restart, resolve intent-without-pid by an env scan for exactly this root, and treat a hit as occupied and uncertain. Step 4.

5. **Held or left: wording only.** We say the same thing: the orphan is a live holder whose owner died. Its holdings stay (rule 1 has not fired for it), its owner is replaced (rule 3), and when it ends rule 1 covers its entries and rule 2 its folder. The one sentence to fix in the spec: rule 1 releases what the dead kernel held, and the procs it started are not among those.

## Final steps

1. **Fix the three bugs.** Keep pid, start time and boot id across saves until confirmed gone. `kill` and `rm --kill` refuse with exit 1 when the old process is alive or uncertain. Test: the facts.md replay, an unrelated save, two restarts, no socket.
2. **Adopt at kernel start.** Rewrite `main-detail-restart.md` "When the kernel stops and starts again". Test pid reuse, natural exit and `--if-since`.
3. **Level above.** Log line at a kernel-proc's unclean end; `kill` / `rm --kill` on a down kernel-proc sweeps under its root, holding that root's lock.
4. **Launch intent** before `Popen`, no gate.
5. **Smaller gaps.** Registry-off log line; `stop_kill` at the SIGKILL stage for grandchildren in their own session.
6. **Containment.** Opt-in per-proc scope on Linux; a Windows page stating die-with-kernel.

## For the user

1. **Does live work survive its kernel's death and get adopted as `running`?** Recommend yes.
2. **When the parent is told to `kill` or `rm --kill` a dead kernel-proc, does it sweep what lives under it?** Recommend yes, and never unasked.
3. **Registry off:** recommend leave them, name them in the log, and refuse to delete occupied roots.
4. **Windows:** recommend die-with-kernel at first, said plainly.
5. **Cleanup while the top kernel is absent:** recommend no separate supervisor now.
6. **Show leftovers under a stopped kernel in the parent's `ls -j`?** Recommend later; it needs a key name from the user.
