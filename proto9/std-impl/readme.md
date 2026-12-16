This folder (std-impl) holds the rules of the standard implementation: the choices our own implementation of aos makes where the specs leave a choice; no other implementation has to make them.

# std-impl

A kernel's internal logic is free; anything goes. The specs (`proto9/spec-new`) say only what every implementation must answer: the calls, the exit codes of those calls, and the layout. How a kernel decides (limits, costs, which model, what order) is the implementation's own business.

This folder describes one implementation: the standard one we provide. It is an application built on the specs. Anyone can build something else, decide differently, and still follow the specs. Nothing here is required by them, and the specs do not mention this folder.

The folder is laid out and written the way aos-spec/spec says, and is organised by topic. It is not installed into `$AOS_HOME/iface` with the specs.

This English version is the master. The Chinese version is `proto9/std-impl-zh` and follows this one.

## Contents

| File | What it is |
|---|---|
| [limit/](limit/readme.md) | Cost and limits: how the standard implementation judges by cost; `limit`, `limits.json`, exit code 5 when blocked, a broken table, the llm kernel's limits and presets with a list of models; ways to do it |
