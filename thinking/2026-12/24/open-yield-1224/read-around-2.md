The second half of the reading around the screen: what askers and the watchdog see, boot, and what a screen-only round would lose.

← [read-around](read-around.md)

## 6. What askers and watch see
- cancel: askers `cancelled` (exit 1), `cancelled` event, no status line, watch ok.
- blocked/failed: `waiting:` line, `ask` without -k ends with 3 + reason (agentround.py:268-272), watch `stalled`.
- watch also: `parked`, `overdue`, `background` (not idle, >300 s; aos-watch:105-115). Letters only.

## 7. Boot and held state
- At start: unread letters re-announced in new_mail (agent.py:114-119), mail_gate says `[mail] …` when the agent is free = idle and no screen turn (mailgatetell.py:111-145; mailgatefree.py:163-165). An idle OPEN screen counts as free, so these go into it via a2a.
- Timers start at boot (agent.py:123-124). Kernel wakes what was sleeping.
- Kept in save.json: history, hooks, stopped/parked rounds, inbox (agentsave.py:44,73-79); not paused. No "hold at boot" flag found.

## 8. Every off-screen round inside tmux: what the adapter would lose or replace
- Result events: text, is_error, errors (ecallmclaude.py:50-99), exit code (:79); screen gives only Stop's last_assistant_message (eca-a2a-hook:126), no exit status.
- usage, num_turns, permission_denials into X/eca/usage.jsonl and the reply (ecallmclaude.py:75-103; ecallmusage.py:54,65): none from a screen. Cost/ledger/token counts would go (cost: user to decide). Transcript jsonl holds usage (mailgatefree context reads it); enough for the ledger: not verified.
- Image refusal check (ecamedia.py:137-141).
- Joining, taken-in/answered marks: command_lifecycle, user_message_uuids (ecallmkeep.py:130-178); a2a receipts could replace.
- background_tasks_changed: stay/status/own turns (ecallmkeep.py:169): no screen equivalent seen.
- `--resume` failure "No conversation found" in output (ecaclaudellm.py:24; ecallmclaude.py:37), recap rerun.
- Off-screen only: CLAUDE_CODE_DISABLE_CRON=1, --allow-account-switch, --system-prompt-snapshot (ecaclaudellm.py:61-83); --fresh; compact's `--output-format json` + PostCompact; slash prompts.
- Permissions: off screen an approval is denied (S/claude/hook.md:28); in a screen it would sit waiting (template llm has --dangerously-skip-permissions, src/eca-claude/agent/llm:1); trust-folder question blocks.
- codex: --json thread.started and -o file (ecallmturn.py:130-146); pi: stdout+exit (:112-115); neither has inbox or our hooks, so a screen-only round would need typed keys and new turn-end detection. agy has no screen.
- My judgement (not measured): large; reply, usage, failure and background paths all need replacing.
