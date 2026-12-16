This file is the branch "required and optional" of the webchat interface: what every webchat proc has, what is optional, and `features`, `models`, and subcommands of your own.

# webchat: required and optional

← [webchat](readme.md)

`send` and its flags, send's exit codes, "Cancelling", `ls`, `rm`, `forget`, `queue`, `limit`, `webchat status`, keep-or-delete, "What W deletes itself", `rm-by-hand`: see main. Hooks: see the branch [hook.md](hook.md).

## What every webchat proc has

Every webchat proc has:

- `send`, with `--session`, `--new`, `--throwaway`, `--keep`, `-t`, `-j`, `--from`.
- `ls`, `forget`, `queue`, `limit`, `webchat status`.
- send's exit codes, cancelling, and keep-or-delete.

## Optional items

These are optional and differ by site: `rm`; `send`'s `--model` and `--effort`; `models`; hooks.

- Calling one a webchat proc does not have returns exit code 2, and stdout says in English that this webchat proc does not have it.
- A webchat proc without `rm` cannot delete anything on the page: the conversations "What W deletes itself" would delete become `rm-by-hand` directly.

## features

`features`: lists what this webchat proc does beyond the required, one per line: name TAB one sentence in English. With none, it prints nothing and returns exit code 0.

- The optional items above use the names this spec gives: `rm`, `model`, `effort`, `models`, `hook`.
- For what a webchat proc adds itself (for example file upload, or one of the site's tools), it picks the name and says how to call it in that sentence. Names use only lowercase English letters, digits, and `-`.
- A reader may ignore a name it does not know.

## models

`models`: one per line: name TAB one sentence. These are the models that can be selected on the page now.

## Subcommands and flags of your own

This spec does not cover subcommands and flags a webchat proc adds itself. They must not clash with the names this spec defines.
