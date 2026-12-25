This file covers the branch "tooldef" of the llm interface: how a tool describes itself and is called. Each item in stdin's tools is one tooldef.

# llm: tooldef

← [llm](../readme.md)

stdin, tools: see [main](../main.md). exec, "File names and lookup": see main (metatable and exec) in aos-spec/base. Below, X is the object to be used as a tool.

## Description

- A file X: run `X tooldef`; its stdout is the description, and stderr does not count. A non-zero exit or empty stdout means no description.
- A folder X: read `X/tooldef.json` (use only that name, without lookup per "File names and lookup"); it is the description. The folder is not run for it, since a tool ignores argv (see "help" in aos-spec/base). A folder without `tooldef.json` is not a tool.

A folder X must have an exec metatable that can be found. A file that is not an executable file (see "What an executable file is" in aos-spec/base), for example a plain text file, is not a tool.

## What the description holds

```
{"name": "...", "description": "...", "inputSchema": {JSON Schema}}
```

- name contains 1 to 64 characters, using only English letters, digits, `_`, and `-`; it need not match the folder name.
- description may be an empty string.
- The whole description is nested at most 100 deep; a deeper one is no description.

## Calling

Run X per exec, passing arguments as JSON on stdin. stdout is the result sent to the model. Exit code 0 means success; non-zero means failure. On failure, still send the result to the model; stdout's content is not otherwise specified.

## Only stdout is the result

Do not send stderr to the model. A tool that wants the model to see an error must print it to stdout. Where stderr goes is not specified here.
