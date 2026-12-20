This file covers the "Hooking up ext" branch of the agent spec: ext for sibling domains at level X and extensions at the agent level.

# agent: hooking up ext

← [agent](readme.md)

`ext`, `ls`, `add`, `rm`, the list in the instance: see aos-spec/base/ext. "Objects have domains": see aos-spec/base. Adding kernel: see as-kernel in aos-spec/proc/kernel. llm: see main. Below, X is an agent's endpoint.

## Two levels of ext

The agent uses `ext` per aos-spec/base/ext at two levels:

- `X ext ls`, `X ext add <name>`, `X ext rm <name>`: sibling domains carried by X, such as agent itself, domains supplied by its behavior, and kernel if carried.
- `X agent ext ls`, `X agent ext add <name>`, `X agent ext rm <name>`: the agent's own extensions.

## What X's level can add and remove

While running, the agent may add or remove domains of its choice, for example kernel (see as-kernel in aos-spec/proc/kernel), llm (see as-llm in aos-spec/llm/kernel), eca, or wca. Only agent itself cannot be removed: return a non-zero exit code. agent is this instance.

When a domain carried at X's level has a folder of the same name, `X/<name>`, that folder is X's <name> aspect folder (see "What an aspect folder is" in aos-spec/base/ext).

Adding and removing are declarations. The declaration decides whether that domain's words (for example `X eca …`) are accepted; whether X really has the domain still follows its actual behavior. Nobody verifies that they match actual capabilities. Readers decide whether to trust them; the agent bears the risk of missing capabilities (see "Objects have domains" in aos-spec/base).

## Extensions at the agent level

Adding or removing an extension takes effect at the next call. A call in progress finishes as usual (for example compacting, an outside tool call, or an llm call).

Each extension's spec defines other effects of removal.
