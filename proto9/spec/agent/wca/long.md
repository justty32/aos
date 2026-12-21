This file is the "too long" branch of the wca spec: if content exceeds the limit or the conversation is full, wca compacts and reruns automatically. If it still does not fit, cut from the oldest end.

# wca: too long

← [wca](readme.md)

A failed llm call, "No automatic retry", "ask on a failed llm call", `ctl retry`, `listen`, `-k`, and "agent status": see aos-spec/agent. stderr going into `X/log`: see "Where the content comes from" in the log of aos-spec/proc. `X agent compact` and "Replacing with the summary": see aos-spec/agent/compact. W's limit and send's exit code 6: see aos-spec/webchat. Pasting everything, switching, "Model calls that are not a round", and "Without AOS_AGENT_SELF": see main. Below, X is the endpoint of a wca and W is the endpoint of the webchat proc it uses.

## Forced compacting

Force compacting if the content to send exceeds the limit or no longer fits in the conversation (the conversation's total character count plus this content exceeds W's limit, webchat's exit code 6).

- The limit is W's limit (webchat's limit) when sending only new messages or using a throwaway send. When pasting everything after a switch, it is half of W's limit, leaving at least half for the conversation to follow.
- The adapter does not send (or W does not accept) the content: return exit code 6 and stop the round as a failed llm call.
- wca then acts automatically. With the compact extension, first run `X agent compact -k 0` with an English instruction requesting a full summary (keep facts, the exact words of short answers, and the last few messages; wording is up to the implementation). Keep only unanswered messages: pasting everything after a switch has only half the limit, so keeping less helps it fit. After compacting, whether it succeeds or not, use `ctl retry` on that round, unless the agent is stopping (then do nothing more, and leave no warning). Without compact, use `ctl retry` directly.
- This is an exception to "No automatic retry" in aos-spec/agent, only for exit code 6. Other exit codes follow "No automatic retry".
- An ask caller therefore first gets exit code 3 (see "ask on a failed llm call" in aos-spec/agent: accepted; do not resend), then gets the answer later with `listen`. With `-k`, it continues waiting until answered.
- Compact only once per round. If a rerun of the same round (including messages merged in later) still exceeds the limit, cut per "Forced cutting from the front"; do not return 6 again.
- A rerun caused by content not fitting always switches conversations. After compacting, history has changed and would not match anyway. If compacting failed or there was nothing to compact, switch too: a full conversation is itself a reason to switch. If pasting everything still exceeds half the limit, cut to half per "Forced cutting from the front".

## Forced cutting from the front

If the content to send exceeds the limit and cannot be compacted again, cut whole messages one by one from the oldest end. Keep the newest, cutting until the content fits.

- If history's first message is the compact extension's summary (starting with its fixed English line; see "Replacing with the summary" in aos-spec/agent/compact), do not count the summary as the oldest message; start cutting with the next message.
- If only the newest message remains and still does not fit, keep its beginning and end and cut the middle (half beginning, half end) until it fits.
- While keeping the summary, remove it in full only if not even one character of the newest message fits; then cut as in the preceding rule.
- Do not cut system or the tool description. If these two alone exceed the limit, send nothing and return exit code 5.
- Insert one English line at each cut so the page knows content was removed there.

Use this in three cases:

- Content for "Model calls that are not a round" in main (compact writing a summary) exceeds the limit. Cut content is absent from the summary and therefore also from history after compacting.
- A rerun after "Forced compacting" still exceeds the limit (including reruns without compacting because the compact extension is absent). Cut only the copy sent; leave history unchanged. Cut pasting everything to half of W's limit.
- "Without AOS_AGENT_SELF" in main (no wca to compact for it): cut directly; do not return 6.

### Tell people about compacting and cutting

Report both forced compacting and cutting: each prints one English line to the agent's stderr (into `X/log`; character and message counts only, no content) and leaves a one-line warning after status's second line (see "agent status" in aos-spec/agent).

The warning for forced compacting says which of the three happened: it was compacted, forced compacting failed (with the reason compact gave, on one line), or there was nothing to compact. A compact refused because one was already running, or one that timed out, is a failure. Nothing to compact includes a fresh conversation, a CLI with no conversation yet, and fewer than 2 entries to replace. The texts are in the implementation file ("Forced compacting"). When the agent is stopping, leave no warning.
