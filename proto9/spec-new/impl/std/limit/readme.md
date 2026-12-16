This file is cost and limits in the standard implementation: how something that manages a resource judges by cost, the rules our implementation follows, and other ways to do it.

# limit: cost and limits

← [std](../readme.md)

A cost is the difference between two readings. Something that manages a resource (the llm kernel, for example) can judge by it: let a call through, make it wait, or block it.

The standard implementation writes limits as a table. The word is `limit`, the table is `limits.json`, a call blocked by a limit returns exit code 5, and a broken table lets nothing through. A preset of the llm kernel may list several models; the first one no limit blocks is used, and the kernel never picks one on its own.

None of this is required by the specs. Another implementation may have no limits, or do them another way; the branch ways.md describes a few. The llm kernel's part (`llm limit`, its readings, when it judges, a preset with a list of models, a 5 from behind) is in the `impl.md` of aos-spec/llm/kernel.

Read this if you work on the standard implementation, write limits for it, or look for a way to do limits in your own.

## Why

Costs in aos are more than memory and CPU: tokens, calls, space held, and asking a human once are costs too. Each can be a ground for a kernel's decision. The specs leave those decisions to the implementation. This part writes down ours, so limits are written the same way everywhere in it, the outcome can be worked out beforehand, and whoever is blocked can see why.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | Cost is the difference of two readings, three kinds of readings, `limit`, `limits.json`, judging, blocked by a limit, a broken table; details at the end of the file |
| Branch | [ways.md](ways.md) | Ways to do it (advice): a limit table, a hook, a cost interface; using a declared cost; where each cost is measured; limits on running things; rules for judging; stacked levels |

Runnable files: none.
