This file is the branch "Images" of the llm interface: how the `"media"` of a user message is written, no silent dropping, and not asking at all when images cannot be passed on; details at the end of the file.

# llm: images

← [llm](readme.md)

stdin, message, the caller, exit code: see main.

## Images attached to a message

A user message may also carry `"media": [item, ...]`, the images attached to it.

```
{"type": "image", "mime": "image/png", "path": "/absolute/path"}
```

- An item may also carry `"name"` (the original file name) and `"bytes"` (the size).
- path is a file the caller prepared. The llm only reads it; it does not change or delete it.

## media cannot be ignored

`"media"` is not a key that may be ignored when unused (see "stdin may carry other keys" in main); follow "Do not drop images silently". A copy of the same message in a field the caller adds counts too, for example the `"media"` in the `"round"` item an agent adds.

## Do not drop images silently

When the llm passes a message to the model, the `"media"` of that message must reach the model too.

If it cannot, the whole call is not asked: the exit code is non-zero (not 3), and stdout says in English which message, which image, and why.

## How images are passed to the model

The llm decides how to convert images to the vendor's format and whether they go before or after the text.

If the model reads files itself (for example, a CLI with a file-reading tool), the llm may write the path into the message it passes and ask the model to read it; that also counts as passed. Before passing, the llm checks that the file can be read.

## Details

### Images attached to a message

- `type` is only `image`.
- `mime` is only `image/png`, `image/jpeg`, `image/gif`, `image/webp`.

### Do not drop images silently

- Examples of "cannot": this llm takes no images, this model takes no images, this mime is not taken, the file cannot be read, the file is too large.
- "Which message" is the message's position in the history, counting from 1.
