This file is the main block of the eca-a2a extension: the four parts of being an extension, putting messages into the screen, getting answers, delivery failures, and the switch.

# eca-a2a: main

← [eca-a2a](readme.md)

`ext` and the source folder's meta: see aos-spec/base/ext. "stdout" and "Exit code" of an llm: see aos-spec/llm; `"media"`: see the branch media of aos-spec/llm. A failed llm call, `"round"`, "Where from is recorded", and "Reminder when sent again": see aos-spec/agent. The CLI adapter, "Images to the CLI adapter", "Same conversation", "Blocked while the screen is open", "When the screen is gone", "When eca is stopped", `X eca ext`, the usage record, and the llm time limit: see aos-spec/agent/eca. Below, X is the endpoint of an eca and S is its source.

Inbox: an entry the CLI in the screen opens for other processes to send it messages (for example Claude Code's cross-session messaging: one unix socket per session). The CLI answers a message put there as a message from someone else, without touching any text a person has half typed in the input box.

## As an extension

### Who can add eca-a2a

An eca can carry eca-a2a at the eca level (`X eca ext`); there is no other precondition.

### Adding and removing eca-a2a

- To carry it from the start, list `eca-a2a` in `"ext"` in the source folder's eca-level meta (by default `S/eca/meta.json`).
- While running, `X eca ext add eca-a2a` adds it immediately: put messages into the screen starting with the next model call.
- `X eca ext rm eca-a2a` removes it immediately: stop putting messages into the screen starting with the next model call. While the screen is open, block the call immediately per eca's "Blocked while the screen is open". A call already put in and waiting for its answer continues to wait until answered. Do not close the open screen.

### Where eca-a2a's things are

It accepts no requests. Its things in the instance are under `X/eca/a2a/`; for the event file, see the branch [events.md](events.md).

### eca-a2a when X stops and starts again

There is nothing to carry on. When eca stops, close the screen with it; do not automatically reopen it on restart (see "When eca is stopped" in aos-spec/agent/eca). Once the screen is open again, resume putting messages in first, starting with the next model call.

## Putting into the screen

### Put into the screen first

While the screen is open, calls through the llm start no other CLI. Put the messages this round must answer (`"round"`) into the screen's inbox, one message at a time. Do this before eca's "Blocked while the screen is open"; block per that rule only if they cannot be put in (see "Blocked when it cannot put in").

- Put in nothing else from history: the CLI in the screen is already in the same conversation (see eca's "Same conversation").
- Do not put in system or tools either; keep those from when the screen was opened.
- A message of this round that an earlier try put in already is not put in again; see [interrupt.md](interrupt.md), "Not put in twice".

### Each message names its sender

Each message names its sender: use its from, if present (see "Where from is recorded" in aos-spec/agent); otherwise, use `aos-notify`. The name is visible on the screen.

The name is text supplied by the side putting in the message, not proof of identity. The CLI treats these messages as not typed by the person at the screen. What needs a person's approval, a person types on the screen.

### Delivered

Delivered means the CLI has taken the message into the conversation (for example its hook has seen it). T counts only the time the CLI is idle since the message was put in: if the CLI has been idle for T seconds in all and has not taken it in, delivery has failed. While the CLI is busy (running a turn, or compacting its conversation), T does not count, and the call waits; the llm time limit still ends it (see the branch timeout of aos-spec/agent/eca). T has a default and can be changed; how, and how the adapter sees that the CLI is busy, are up to the implementation.

### Put in even while the CLI answers

Put messages in immediately even while the CLI is answering (a person's question on the screen or the last message put in); do not wait. The CLI reads them when its current tool step finishes and merges them into the turn in progress. If there is no tool to wait for, it answers in a separate turn after the current one.

### The reminder goes in too

When resending a CLI adapter round killed by the time limit (see the branch timeout of aos-spec/agent/eca), if it is put into the open screen, prepend the same reminder line to the messages put in (see "Reminder when sent again" in aos-spec/agent).

## The answer

### Getting the answer

After all messages put in are delivered, use the CLI's final answer for the completed turn as this llm call's reply `{"text"}` (see "stdout" in aos-spec/llm), with exit code 0. If the CLI answers several turns in a row after delivery, join their answers in order until the CLI goes idle, including turns asked by a person on the screen in between.

- A turn that a hook of the CLI makes go on has not ended: see [events.md](events.md).
- If merged into a turn with a person's question on the screen, return that turn's answer, which may also answer the person.
- The reply carries no calls (as in eca's "CLI adapter"); include `"usage"` only if available.

### Screen gone after delivery

If the screen is gone after delivery but before the answer is finished (the CLI ended itself or the terminal was closed), count this as a failed llm call. Return a non-zero exit code (not 3), with one English sentence on stdout explaining this. The agent keeps the messages as for a failed llm call and sends them again in the next round. They are already in the screen's conversation, so the CLI may see them twice.

A round stopped this way counts among the rounds "stopped because they were blocked per 'Blocked while the screen is open'" in eca's "When the screen is gone". The screen is already gone, so rerun it automatically per that rule.

### No usage record for what is put in

A call put into the screen gets no usage from the CLI: record nothing in `X/eca/usage.jsonl` (see the branch ledger of aos-spec/agent/eca).

## Cannot put in

### Blocked when it cannot put in

If messages cannot be put in (this kind of CLI has no inbox, this CLI version does not recognize the format, its settings reject them, it cannot connect, or delivery has failed per "Delivered"), block per eca's "Blocked while the screen is open". Return a non-zero exit code, with one English sentence on stdout explaining that delivery failed and why. Do not fall back to typing into the screen or start another CLI.

### Slash messages are not put in

If any message in this round starts with a slash (for example `/compact`), do not put the messages in. Block per "Blocked when it cannot put in", with stdout asking the person to type it on the screen or close the screen. The round then reruns automatically (see eca's "When the screen is gone") without another call. The CLI does not treat inbox text as commands (for example Claude Code).

- If a message in this round has `"media"`, put it in as usual, with the image lines (see eca's "Images to the CLI adapter") after its text. Put in messages with images but no text too. Only the text determines whether a message starts with a slash.
- If the adapter's check per eca's "Images to the CLI adapter" fails before checking the screen, put nothing in and return exit code 2. This is not "Blocked when it cannot put in", and the round does not automatically rerun when the screen is gone.

## The switch

### The eca-a2a switch

An eca carrying eca-a2a has it on by default: while the screen is open, first try to put messages in for every call per "Put into the screen first". If the CLI in the screen does not support this (no inbox), it is effectively off: delivery fails, so block per "Blocked when it cannot put in".

It can be turned off; how is up to the implementation. When off, block calls immediately while the screen is open per eca's "Blocked while the screen is open", without putting anything in.
