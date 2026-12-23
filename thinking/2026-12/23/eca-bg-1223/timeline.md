Timeline evidence of line eca-bg-1223: what each file says about ops's two stuck rounds on 2026-12-23.

# eca-bg-1223: timeline evidence

← [findings.md](findings.md). Times are Taipei (UTC+8). X = the root of ops.

Sources: X's `agent/save.json`, `agent/status`, `eca/a2a/events.jsonl`; the eca-kernel's log and ledger; the Claude Code transcripts of ops, smr and comp-wsl.

- 08:46:25 ledger: ops's screen slot ends (version swap). 08:46:29: new prompt, entrypoint `sdk-cli`.
- 08:47:41 background Bash `by3jajpbx`. 08:49:07: #207 joined the running turn, so interject was open then. 08:49:35 `end_turn` and stop hook summary.
- 09:53:23 (smr's `ps`): the CLI 398123 alive, its child shell 399050 running `watch_held.sh`.
- 09:56:47 status: `round: m101,m102 ... deadline 2026-12-23T03:46:28Z`.
- 09:57:50 a new round m103..m116. `save.json` answers: m101 and m102 are `[1, "cancelled"]`. The CLI's notice for the job says "didn't finish before the previous session ended". So a cancel ended round 1. The first pkill is at 09:58:58 in smr's transcript and hits the second watcher.
- 09:58:24, 09:59:03: watcher started again, each with a 2 h timeout. 09:58:59, 10:02:12: exit 144 notices (the two pkills), each starting a new CLI turn in the same call. smr's `ls` at 10:03:54 shows `closed` dated 09:58, with m115 and m116 taken before it.
- 10:04:45 m103..m116 cancelled; the screen opens (slot 17).

Interject was therefore not closed for the whole round: it was open until the first `end_turn` of each call.

The user's words: there was no ops screen from 08:46 to 10:04, so nothing was typed on one. The message 「嘿」 came through the agent and is the last part of the prompt of 09:57:53. It had waited in the inbox behind `closed`.

Queued behind `closed` in round 1: 12 messages (letters #211..#221 and 「嘿」). m115 (#223) and m116 (#224) joined round 2 live, 09:58:28 to 09:58:41.

Without the cancel, round 1 would have lasted to the job's limit (10:47, plus one more turn) or aos's deadline (11:46). The watcher could not succeed anyway: `| db </dev/null` threw its query away, so it printed `held=none`; ops fixed that at 10:02:31.

Cost of the cancels: the CLI's answers of 08:49:35, 09:58:59 and 10:00:48 were never returned as aos answers. History goes from m100 to m117.
