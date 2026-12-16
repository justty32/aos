This file covers the branch "Images" of the agent spec: attaching images to say and ask, recording, keeping, and deleting them, history commands with images, and llms that take no images.

# agent: images

← [agent](readme.md)

Message: see "stdin" in aos-spec/llm. `"media"`, and returning non-zero when images cannot be passed on: see "Images attached to a message" and "Do not drop images silently" in aos-spec/llm. say, ask, chat, history, failed llm call, `ctl cancel`, `ctl retry`, "Carry on from the instance": see main. `received`, `before_received`, being blocked: see the branch [hook.md](hook.md). `"round"`: see the branch [park.md](park.md). Below, X is an agent's endpoint.

## Attaching images

say and ask accept `--image <absolute path>`, which can be repeated to attach several images to one message. For example, `X agent ask --image /home/u/shots/red.png what color is this image`.

- Only absolute paths are accepted: for a relative path, return exit code 2 and explain in English on stdout, suggesting an absolute path (such as `$(realpath x)`). URLs are also rejected with exit code 2.
- Read and copy the file when the message is accepted; later changes to or deletion of the original do not affect the message.
- Identify images by the file header, not the extension. Recognize four kinds: png, jpeg, gif, webp. Limits on image size and images per message are up to the implementation.
- Reject the whole message if any image is invalid (relative path, URL, unreadable, not one of these four kinds, over the limit). Accept no images and keep no copies. Return exit code 2 and explain in English on stdout which image was invalid and why.
- With images, the message text may be empty.
- chat does not accept `--image`: treat it as an unknown flag and return exit code 2.

## Where images are recorded

Record images in the history entry's `"media"`, in the format of "Images attached to a message" in aos-spec/llm: one item per image with `type`, `mime`, `path`, and optionally `name`, `bytes`.

- Include it in `history ls -j`, the history entry sent to the llm, the `"round"` item, and the event JSON of `received` and `before_received`. Without images, omit the field.
- Only user entries have it; assistant and tool entries do not.

## Copied images live in the instance

Keep the copy under `X/agent/` in the instance; its location and file name are up to the implementation. It follows "Carry on from the instance" in main: it remains after a restart.

- `path` in `"media"` is the copy's absolute path. llm and hooks only read it; they do not change or delete it.
- Without an instance (the source's one-shot `agent ask`), keep images only until this question is answered.

## No entry, no image

When an entry is gone, do not keep its images: this includes `history rm`, `set`, `summarize`, `ctl cancel`, an ask withdrawn automatically on timeout, a block by `before_received`, and replacement by someone else (for example compact replacing it with a summary).

Keep a copy if another entry still points to it.

## history with images

- `ls`: before the entry's content, print one mark per image (kind, size, original file name), for example `[image png 97B red.png]`. `-j` prints `"media"` unchanged, per "Where images are recorded".
- `append`: accepts `--image` (as in "Attaching images"), only with `--role user`. `--image` with another role returns exit code 2.
- `set`, `summarize`: do not accept `--image`. The replacement is plain text; do not keep the original images, per "No entry, no image".
- When a message refers to an entry by number (for example the llm saying which entry's images could not be sent), use the line number from `history ls` (starting at 1), which matches `history rm`.

## When the llm takes no images

An llm that takes no images and returns non-zero follows failed llm call in main; there is no separate mechanism. The round stops, the message and images stay in history and are sent again with the next message, and ask ends with exit code 3.

- To remove that message, use `ctl cancel <id>` or `history rm`. After switching to an llm that takes images, rerun with `ctl retry`.
- The agent does not turn images into text for the llm or drop images and send again.
- Ignore `"media"` in the llm reply (the model returning images), per "Extra keys in the llm reply" in main.
