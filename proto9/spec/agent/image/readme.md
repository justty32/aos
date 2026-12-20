This file is the spec of image, an agent extension: only an agent carrying it takes images, both those attached to say and ask and those returned by the model.

# image: the image extension

← [agent](../readme.md)

image exists only as an agent extension. With it, say and ask accept `--image`: the agent copies each image into its instance, records it in the history entry's `"media"`, and passes it to the llm with the model call; it also takes in images in the llm's reply. An agent without it is text only: `--image` is refused at the door, and its history never has images.

Whether the model understands images or can draw depends on the llm in use. image decides only whether the agent side takes them.

Read this if you give an agent images, want the images a model draws, or build an agent.

## Why

A text-only agent need not carry anything for images; when its llm takes no images, an image accepted earlier would only be rejected at the model call. So taking images is an extension: an agent that wants it carries it, and one that does not says no at the door.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | As an extension (who can add it, adding and removing, clearing images on removal, where things are, stop and start again, without it), attaching images, recording, keeping and deleting them, history with images, llms that take no images |
| Branch | [image-gen.md](image-gen.md) | Images returned by the model: taking them in, printing them after the answer, rejected images, the single copy, without an instance, without image; details at the end |
| Declaration | [decl.json](decl.json) | Read-only requires of an agent that carries image: the extension is listed and history answers, `meta.json` ext, the shape of `"media"` and the copies under `X/agent/`, the marks `history ls` prints; `_note` names the heading of each |
| Implementation | [impl.md](impl.md) | Not required by the spec: limits on image size and images per message, where copies are kept |

Runnable files: none.
