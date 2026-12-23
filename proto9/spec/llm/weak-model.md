This file is the implementation file of the llm the standard implementation ships for a model too weak to run an agent by itself: what code decides, what the model fills in, and what it never does to a file.

# llm: the one for a weak model

← [llm](readme.md)

`openai-step` (no other page of the spec uses the name) is a plain-text llm for a model too weak to run an agent by itself (measured with one of 1.5B parameters). It calls a chat completions endpoint like `openai-text`, but leads the model through a round in small steps: code decides what may come next, does what needs no model, and lets the model fill in one JSON object held to a schema. It works with the tools of the shipped sources; an unknown tool is offered with its required arguments. The upstream must keep to a JSON schema in `response_format`; one that does not makes the call fail (exit code 1).

- Files the words name and that are there are read first. The model may write only a file the words name (or, when they ask for a file and name none, one it names).
- A file that was there and that this agent did not write is changed only when the words order it and name it: text is added at its end, or one line of it is changed (the model picks the line and writes the new one; the rest stays byte for byte; at most 60 lines). Neither may hold a word that no one gave (the order, the line as it was, what was read in the round): then nothing is written and it says so. For an order to delete, rename or move a file it says it cannot, and a goal is then not marked done.
- For a `[mail]` line it opens the letter (kept). A letter that says no answer is needed gets none; one that asks outright gets one; for the rest the model first judges whether the writer waits for something. The answer goes to that letter, with its title.
- A goal is worked on from the text in `goal_done`'s description or in the reminder. When the files it names are made, `goal_done` is called; if that is sent back (a check, for example), the work starts again. When a goal orders something about a file and the words do not say what in a way it knows, it says so and leaves the goal open.
- A round ends after 14 tool calls. Without `--max-tokens` it is 400: a weak model that does not stop would hold the upstream until `--timeout`.
- A call without tools (compact's) is a plain chat call. The usage of every call to the upstream is added up in the reply.
- What it costs: it decides by the words, in English and Chinese. Work that needs a plan, a tool's optional arguments, or another language is beyond it; a model that can call tools by itself is better off with `openai-text`.
