This file is the "required and optional" branch of the webchat interface: required and optional features, feature and model lists, reloading, and custom subcommands.

# webchat: required and optional

← [webchat](readme.md)

`send` and its flags, send's exit codes, "Cancelling", `ls`, `rm`, `forget`, `queue`, `limit`, `webchat status`, keep-or-delete, "What W deletes itself", `rm-by-hand`, "Queue", "Limit on sends since W started": see main. Hooks: see the branch [hook.md](hook.md).

## What every webchat proc has

Every webchat proc has:

- `send`, with `--session`, `--new`, `--throwaway`, `--keep`, `-t`, `-j`, `--from`.
- `ls`, `forget`, `queue`, `limit`, `webchat status`.
- send's exit codes, cancelling, and keep-or-delete.

## Optional items

These vary by site and are optional: `rm`; `send`'s `--model` and `--effort`; `models`; hooks; `reload-page`.

- Calling an unsupported item returns 2, with stdout explaining in English that this webchat proc lacks it.
- Without `rm`, W cannot delete page conversations. Those covered by "What W deletes itself" immediately become `rm-by-hand`.

## features

`features`: list features beyond the required set, one per line: name TAB one English sentence. If none exist, print nothing and return 0.

- Use these names for the optional items above: `rm`, `model`, `effort`, `models`, `hook`, `reload-page`.
- For custom features (for example file upload or a site tool), choose a name and explain how to call it in the sentence. Names contain only lowercase English letters, digits, and `-`.
- Readers may ignore unknown names.

## models

`models`: list models currently selectable on the page, one per line: name TAB one sentence.

## reload-page

`reload-page [-t <seconds>]`: reload the page and wait for W to reconnect. Use it after changing the program W runs in the page or when the page is stuck.

- Wait behind earlier sends, but send no message. Do not count this toward sends since startup or call a hook.
- 0: reloaded and reconnected. Print one stdout line identifying what W now connects through, for example its version.
- 1: W is disconnected or stopping. 2: the program W runs in the page cannot reload it. 5: the page reloaded, but W did not reconnect within `-t`; a person must check.
- `-t` limits the wait for reconnection. The implementation sets its default.

## Subcommands and flags of your own

This spec does not cover custom subcommands and flags. They must not clash with names defined here.
