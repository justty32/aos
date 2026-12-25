This file is the entry of the llm kernel spec's implementation file: the standard llm kernel's own choices, which the spec does not require.

# kernel: implementation

← [kernel](../readme.md)

Nothing in this folder is required by the spec. Another llm kernel may choose differently, have no limits, or tell no one (see aos-spec/impl/std). Below, L is the standard llm kernel.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | The list file and its keys, the three agreed model names, standard limits and `limit set`, readings, checks, model-list presets, forwarding 5, the hold file, how who is shown; details at the end |
| Branch | [call.md](call.md) | What an `llm call` may bring: size and time of stdin, image checks, the total over all calls, and what these do not stop |
| Branch | [reload.md](reload.md) | `llm reload`: the model list read again while L runs; details at the end |
| Branch | [notify.md](notify.md) | Notices: who is told, the conditions and their thresholds, the notification, `llm quiet`, letters to the window, `notify.json`, `window.json`; details at the end |

Runnable files: none. The implementation is in `proto9/lib/llm/kernel`.
