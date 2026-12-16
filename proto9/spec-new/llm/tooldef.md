This file covers the branch "tooldef" of the llm interface: how a tool describes itself and is called. Each item in stdin's tools is one tooldef.

# llm: tooldef

← [llm](readme.md)

stdin, tools: see main. exec, "File names and lookup": see main (metatable and exec) in aos-spec/base. Below, X is the object to be used as a tool. The program that checks whether an object is a tool is still in `proto9/iface/other/tooldef`.

## Description

When X is a folder, read `X/tooldef.json`. Use only that name, without lookup per "File names and lookup". X must also have an exec metatable that can be found.

When X is a file, run `X tooldef`; its stdout is the description, and stderr does not count. A file that is not an executable file (see "What an executable file is" in aos-spec/base), for example a plain text file, is not a tool.

## What the description holds

```
{"name": "...", "description": "...", "inputSchema": {JSON Schema}}
```

- name contains 1 to 64 characters, using only English letters, digits, `_`, and `-`; it need not match the folder name.
- description may be an empty string.

## Calling

Run X per exec, passing arguments as JSON on stdin. stdout is the result sent to the model. Exit code 0 means success; non-zero means failure. On failure, still send the result to the model; stdout's content is not otherwise specified.

## Only stdout is the result

Do not send stderr to the model. A tool that wants the model to see an error must print it to stdout. Where stderr goes is not specified here.
