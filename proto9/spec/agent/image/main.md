This file contains main of the image extension: the parts of being an extension (including clearing images on removal and behavior without it), attaching images to say and ask, recording, keeping, and deleting them, history commands with images, and llms that take no images.

# image: main

← [image](readme.md)

`ext` and the meta of the source folder: see aos-spec/base/ext. Message: see "stdin" in aos-spec/llm. `"media"`, and returning non-zero when images cannot be passed on: see "Images attached to a message", "Do not drop images silently", and "stdin may carry other keys" in aos-spec/llm. say, ask, chat, history, failed llm call, `ctl cancel`, `ctl retry`, "Carry on from the instance", `received`, `before_received`, being blocked, `"round"`, and the one-shot `agent ask`: see aos-spec/agent. Below, X is an agent's endpoint and S is its source.

## As an extension

### Who can add image

An agent can carry image at the agent level (`X agent ext`); there are no other preconditions. Whether its llm takes images is not checked: with one that takes none, follow "When the llm takes no images".

### Adding and removing image

- To carry image from the start, list `image` in `"ext"` in the source folder's agent-level meta (by default `S/agent/meta.json`).
- While running, `X agent ext add image` adds it immediately; images are taken from the next call on. Nothing needs preparing.
- `X agent ext rm image` removes it immediately: first clear the images per "Removing image clears the images", then remove the extension.

### Removing image clears the images

`X agent ext rm image` means this agent no longer takes images. Remove the images from every entry in history and every message not yet taken in:

- Keep the text. For each image, leave a mark before that entry's text (the kind `history ls` prints, for example `[image png 97B red.png]`).
- Delete the copies per "No entry, no image".
- Do not ask, and require no flag. State in English on stdout how many images were removed, in how many entries, and how many of them the model drew.
- Removed images do not come back: a later `ext add image` only takes images again from then on.
- A round in progress still finishes: its next model call has no images.

When only one image is the problem (damaged, or rejected by the llm), do not use this: remove that entry with `history rm`.

### Where image's things are

- It accepts no requests of its own. It adds `--image` to say, ask, and `history append`, and `"media"` to history entries.
- The copies are under `X/agent/` in the instance (see "Copied images live in the instance").

### image when X stops and starts again

History with its `"media"`, and the copies, follow "Carry on from the instance" in aos-spec/agent: they remain after a stop and a start.

If someone edits the list while the agent is stopped and removes image while history still has images: keep the images and keep sending them. At start, write one warning line in English suggesting `ext add image` or `ext rm image`. Then `ext rm image` still clears the images per "Removing image clears the images" and leaves the list as it is (no `"ext-deleted"`).

### Without image

An agent without image takes no images: `--image` on say, ask, `history append`, or the one-shot `S agent ask` (which goes by S's list) returns exit code 2 and accepts nothing. Explain in English on stdout that this agent does not carry the image extension and how to add it (`X agent ext add image`).

So the history of an agent without image never has images.

## Giving images

### Attaching images

say and ask accept `--image <absolute path>`, which can be repeated to attach several images to one message. For example, `X agent ask --image /home/u/shots/red.png what color is this image`.

- Only absolute paths are accepted: for a relative path, return exit code 2 and explain in English on stdout, suggesting an absolute path (such as `$(realpath x)`). URLs are also rejected with exit code 2.
- Read and copy the file when the message is accepted; later changes to or deletion of the original do not affect the message.
- Identify images by the file header, not the extension. Recognize four kinds: png, jpeg, gif, webp. Limits on image size and images per message are up to the implementation.
- Reject the whole message if any image is invalid (relative path, URL, unreadable, not one of these four kinds, over the limit). Accept no images and keep no copies. Return exit code 2 and explain in English on stdout which image was invalid and why.
- With images, the message text may be empty.
- chat does not accept `--image`: treat it as an unknown flag and return exit code 2.

### Where images are recorded

Record images in the history entry's `"media"`, in the format of "Images attached to a message" in aos-spec/llm: one item per image with `type`, `mime`, `path`, and optionally `name`, `bytes`.

- Include it in `history ls -j`, the history entry sent to the llm, the `"round"` item, and the event JSON of `received` and `before_received`. Without images, omit the field.
- A user entry carries images given by the speaker. An assistant entry carries images returned by the model (see the branch [image-gen.md](image-gen.md)). Tool entries have none.

### Copied images live in the instance

Keep the copy under `X/agent/` in the instance; its location and file name are up to the implementation. It follows "Carry on from the instance" in aos-spec/agent: it remains after a restart.

- `path` in `"media"` is the copy's absolute path. llm and hooks only read it; they do not change or delete it.
- Without an instance (the source's one-shot `agent ask`), keep images only until this question is answered.

### No entry, no image

When an entry is gone, do not keep its images: this includes `history rm`, `set`, `summarize`, `clear`, `ctl cancel`, an ask withdrawn automatically on timeout, a block by `before_received`, and replacement by someone else (for example with one summary).

Keep a copy if another entry still points to it.

### history with images

- `ls`: before the entry's content, print one mark per image (kind, size, original file name), for example `[image png 97B red.png]`. `-j` prints `"media"` unchanged, per "Where images are recorded".
- `append`: accepts `--image` (as in "Attaching images") with `--role user` and `--role assistant`. `--image` with `--role tool` returns exit code 2.
- `set`, `summarize`: do not accept `--image`. The replacement is plain text; do not keep the original images, per "No entry, no image".
- When a message refers to an entry by number (for example the llm saying which entry's images could not be sent), use the line number from `history ls` (starting at 1), which matches `history rm`.

### When the llm takes no images

An llm that takes no images and returns non-zero follows failed llm call in aos-spec/agent; there is no separate mechanism. The round stops, the message and images stay in history and are sent again with the next message, and ask ends with exit code 3.

- An llm that takes no images checks the whole history: while any entry carries images, every message is rejected.
- The way out depends on the cause. To remove that message, use `ctl cancel <id>` or `history rm`. If the llm is the wrong one, switch to an llm that takes images, then rerun with `ctl retry`. If this agent should no longer take images, use `ext rm image`.
- The agent does not turn images into text for the llm or drop images and send again.
