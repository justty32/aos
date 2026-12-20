This file is the aos webchat interface: wrap a web chat page as a proc to send messages, receive answers, manage conversations, and inspect the queue and limit.

# webchat: webchat interface

← [spec](../readme.md)

A webchat proc wraps one web chat page, logged into a browser and normally used by a person. A caller sends a message with `send` and receives the completed answer on stdout. It selects the caller name's current conversation, a given conversation, or a new one. Sends wait in the proc's queue. Earlier text stays on the page, and the proc cleans up conversations it opens for programs.

Read this to build or call a webchat proc.

## Why

Chat pages handle few messages at once, store conversations themselves, and differ by site. This spec provides one interface while the webchat proc handles each site's format, queues sends, and cleans up conversations. A calling program only states whether to keep a conversation on each call.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | Role, requests, page-side storage, cleanup, log, success and failure; conversations, ids, `ls`, `rm`, `forget` |
| Main | [main-send.md](main-send.md) | Messages, conversation selection and cleanup, `--keep`, `--model`, `--effort`, answers, timeouts, size limits, exit codes, cancellation |
| Main | [main-queue.md](main-queue.md) | Queue, `--from`, conversation and send limits, stopping, character totals, status |
| Main | [main-stage.md](main-stage.md) | Keep-or-delete values, automatic deletion, cleanup responsibility, restarting |
| Details | [main-detail.md](main-detail.md) | Message argv, exit-code reasons, stdout example, stale status |
| Branch | [optional.md](optional.md) | Required and optional features, `features`, `models`, `reload-page`, custom subcommands |
| Branch | [hook.md](hook.md) | `before_send`, blocking with exit code 5, unavailable hooks |
| Declaration | [decl.json](decl.json) | Read-only requires of a webchat proc with no page: `webchat status`/`state`, `limit`, `queue`, `ls`, `features`, `help`, `forget`, the optional words, `hook`; `send` is prose only; `_note` names the heading of each |

Runnable files: none. The implementation is outside this folder: the webchat proc in `proto9/lib/webchat` (`webchat`).
