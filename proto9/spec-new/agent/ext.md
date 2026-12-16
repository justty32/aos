This file covers the branch "Hooking up ext" of the agent spec: two levels of `ext` under the common extension spec, for sibling domains at level X and extensions at the agent level.

# agent: hooking up ext

← [agent](readme.md)

`ext`, `ls`, `add`, `rm`, the list in the instance: see aos-spec/base/ext. "Objects have domains": see aos-spec/base. Adding kernel: see as-kernel in aos-spec/proc/kernel. llm: see main. Below, X is an agent's endpoint.

## Two levels of ext

The agent hooks up `ext` per aos-spec/base/ext at two levels:

- `X ext ls`, `X ext add <name>`, `X ext rm <name>`: the sibling domains endpoint X carries, for example agent itself, domains it has through its actual behavior, and kernel when it carries the kernel domain.
- `X agent ext ls`, `X agent ext add <name>`, `X agent ext rm <name>`: the agent's own extensions.

## What X's level can add and remove

While running, it may add or remove whatever it chooses, for example kernel (see as-kernel in aos-spec/proc/kernel), eca, or wca. Only agent itself cannot be removed; return a non-zero exit code. agent is this instance.

Adding and removing are its own declaration. Nobody checks whether that matches what it can actually do; whether to trust it is up to whoever reads it, and it bears the risk of what it cannot do (see "Objects have domains" in aos-spec/base).

## Extensions at the agent level

An added extension takes effect from the next call. A removed extension no longer applies from the next call; a call in progress finishes as usual (for example compacting a summary, running an outside tool call, or calling an llm).

Each extension's spec defines any other effects of removal.
