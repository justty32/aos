This file introduces the standard implementation's choices where the aos specs leave a choice; other implementations need not choose the same.

# std: the standard implementation

← [impl](../readme.md)

A kernel's internal logic is unrestricted. Specs define only shared calls, exit codes, and layout. Decisions about limits, costs, models, and order belong to the implementation.

This folder describes the standard implementation we provide, an application built on the specs. Anyone can build another, make different decisions, and still conform. The specs require nothing here.

A domain's own choices belong in its `impl.md` (see "Implementation files" in aos-spec/spec). This folder groups choices shared by several domains by topic.

## Contents

| Group | Name | What it is |
|---|---|---|
| Subdomain | [limit/](limit/readme.md) | Cost and limits: standard cost decisions, `limit`, `limits.json`, exit code 5 for blocks, broken tables, and alternative approaches. The llm kernel's own limits are in its `impl.md` in aos-spec/llm/kernel |

Runnable files: none.
