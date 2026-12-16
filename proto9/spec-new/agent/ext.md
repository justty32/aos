This file covers the branch "Hooking up ext" of the agent spec: two levels of `ext` under the common extension spec, for sibling domains at level X and extensions at the agent level.

# agent: hooking up ext

← [agent](readme.md)

`ext`, `ls`, `add`, `rm`, the list in the instance: see aos-spec/base/ext. "Objects have domains": see aos-spec/base. Adding kernel: see askernel in aos-spec/proc/kernel. llm: see main. Below, X is an agent's endpoint.

## Two levels of ext

The agent hooks up `ext` per aos-spec/base/ext at two levels:

- `X ext ls`, `X ext add <name>`, `X ext rm <name>`: the sibling domains endpoint X carries, for example agent itself, domains it has through its actual behavior, and kernel when it carries the kernel domain.
- `X agent ext ls`, `X agent ext add <name>`, `X agent ext rm <name>`: the agent's own extensions.

## What X's level can add and remove

kernel can be added and removed while running; see askernel in aos-spec/proc/kernel.

Neither agent itself nor a domain it has through its actual behavior can be removed; return a non-zero exit code. agent is this instance. Whether it has such a domain depends on its actual behavior (see "Objects have domains" in aos-spec/base); to make it no longer have that domain, change the llm.

## Extensions at the agent level

An added extension takes effect from the next call. A removed extension no longer applies from the next call; a call in progress finishes as usual (for example compacting a summary, running an outside tool call, or calling an llm).

Each extension's spec defines any other effects of removal.
