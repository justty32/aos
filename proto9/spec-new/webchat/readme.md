This file is the aos webchat interface: a web chat page wrapped as a proc that can be called, to send one message and wait for the page's answer, list and delete conversations, and see the queue and the limit.

# webchat: webchat interface

← [spec-new](../readme.md)

A webchat proc wraps one web chat page: logged in in a browser, the kind a person types into by hand. A caller sends one message with `send` and gets the page's answer on stdout once the page has finished. The message goes to the conversation the caller's name currently uses, to a given one, or to a new one. Sends wait in a queue at the webchat proc. The earlier text of a conversation stays on the page's side. Conversations the webchat proc opens for programs, it deletes itself.

Read this if you build a webchat proc or call one.

## Why

A chat page answers only a few messages at a time, keeps the conversations on its own side, and differs from site to site. This spec gives one way for a caller and a webchat proc to talk: the webchat proc itself converts to whichever site it uses, queues the sends, and tidies up the conversations it opened, so a calling program only says each time whether to keep one.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | Role (what a webchat proc is, W is a proc, where it accepts requests, what stays on the page, who tidies up, log, success and failure) and conversations (ids, `ls`, `rm`, `forget`) |
| Main | [main-send.md](main-send.md) | `send`: the message, which conversation, how a new one is tidied up, `--keep`, `--model` and `--effort`, the answer, `-t`, too long, does not fit; exit codes and cancelling |
| Main | [main-queue.md](main-queue.md) | Taking sends (the queue, `queue`, `--from`, the limit on conversations opened under a name, the limit on sends since W started, stopping) and limit and status (`limit`, the character total, `webchat status`) |
| Main | [main-stage.md](main-stage.md) | Keep-or-delete: the four words, what W deletes itself, who deletes, after W stops and starts again |
| Details | [main-detail.md](main-detail.md) | Edge cases of rules in main: the message on argv, the reasons for each exit code, an stdout example, a stale status file |
| Branch | [optional.md](optional.md) | What every webchat proc has and what is optional; `features`, `models`, `reload-page`, subcommands of your own |
| Branch | [hook.md](hook.md) | Hooks: `before_send`, exit code 5 when blocked, when a hook cannot be called |

Runnable files: none. The implementation is outside this folder: the webchat proc in `proto9/experiments/agent-1207` (`webchat`).
