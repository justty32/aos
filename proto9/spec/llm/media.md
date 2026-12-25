This file is the "Images in" branch of the llm interface: message media, no silent dropping, and rejecting calls when images cannot be passed on; details are at the end.

# llm: images in

← [llm](readme.md)

stdin, message, the caller, exit code: see main.

## Images attached to a message

A user message may carry `"media": [item, ...]` for its attached images.

```
{"type": "image", "mime": "image/png", "path": "/absolute/path"}
```

- An item may also carry `"name"` (original file name) and `"bytes"` (size).
- path identifies a file prepared by the caller. The llm only reads it; it does not change or delete it.
- Whoever opens the file (the llm, or a tool of its model) does so with its own rights, not the caller's.

## media cannot be ignored

`"media"` cannot be ignored merely because it is unused. An llm that takes no images sends no part of the call, per "stdin may carry other keys" in main; an llm that takes images follows "Do not drop images silently".

- An empty list (`"media": []`) does not count as carrying images.
- This also applies to copies of the message in caller-added fields, for example `"media"` in an agent's `"round"` item.

## Do not drop images silently

When the llm passes a message to the model, its `"media"` must reach the model too.

If this is impossible, do not send any part of the call. Return a non-zero exit code (not 3), with stdout explaining in English which message, which image, and why.

## How images are passed to the model

The llm decides how to convert images to the vendor's format and whether they precede or follow the text.

If the model can read files itself (for example a CLI with a file-reading tool), the llm may put the path in the message and ask the model to read it. This also counts as passing the image. First check the file as an llm that reads it does (see "Do not drop images silently").

## Details

### Images attached to a message

- `type` is only `image`.
- `mime` is only `image/png`, `image/jpeg`, `image/gif`, `image/webp`.

### Do not drop images silently

- Examples of "cannot": the llm or model accepts no images, the mime is unsupported, the file is unreadable, or the file is too large. Also: the path is not absolute, it is not a regular file, its first bytes are not one of the four kinds, or they say another kind than `mime`. An llm that reads the file judges the file it opened, not its name.
- An llm that puts the path in the message judges the file the same way. A tool of the model opens the path again, later: the check is of what was there when the call came.
- "Which message" means its position in history, counting from 1.
