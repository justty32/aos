This file covers the branch "Images returned by the model" of the image extension: how the agent takes in images in the llm's reply, where it records them, how it shows them, and what happens when they are rejected, when there is no instance, and when image is not carried; details are at the end.

# image: images returned by the model

← [image](readme.md)

`"media"` in the reply, "Returned images are files written by the llm", "Images in assistant messages": see the branch "Images out" of aos-spec/llm. ask, listen, chat, the `done` event, failed llm call, `llm_failed`, usage, the one-shot `agent ask`, log: see aos-spec/agent. "Attaching images", "Where images are recorded", "Copied images live in the instance", "No entry, no image", "Removing image clears the images": see main. Below, X is an agent's endpoint; except in "A model returns images without image", the agent carries image.

## Taking in images returned by the model

When the llm's reply carries `"media"`, the agent takes the images in on receiving it:

- Check each image as in "Attaching images": path is absolute, the file is readable, its header is one of the four kinds, and it is within the limits.
- Only if all pass, copy them into the instance (see "Copied images live in the instance") and record them in the assistant entry's `"media"`. `path` in each item is the instance's copy; there is no `name`.
- Leave the llm's file alone (see "Returned images are files written by the llm" in aos-spec/llm).
- The next model call passes this entry with its `"media"` to the llm: the model can see what it drew and change it.
- If the reply also carries calls, record the images in that entry and run the tools as usual.

The model decides whether to draw. The agent has no flag asking it to draw: say so in the message.

## Images printed after the answer

In a round where the model returned images, the answer printed by ask, listen, and chat has one more line per image after the text: kind, size, and the absolute path of the instance's copy.

```
[image png 998404B /abs/X/agent/media/9f86d081884c7d65.png]
```

- If several replies in one round carry images, all their lines follow the round's final answer.
- The `done` event JSON also carries `"media"`: the images taken in this round, with items as in the history entry.

## Returned images that are rejected

If any image fails the check, the whole reply does not count and nothing is copied; stop per failed llm call in aos-spec/agent.

- The reason states in English which image, why, and where the file is. Files already drawn are still on the llm's side.
- `"exit"` in `llm_failed` is 0.
- Still record this call's usage: the images were drawn.

## The instance holds the only copy

For an image given by a person, the original is still theirs. For an image drawn by the model, the instance's copy is the only one: when its entry is gone (see "No entry, no image" and "Removing image clears the images"), so is the image.

To keep one, copy it from the path on the line after the answer. Copy, do not move: once moved, every later model call fails to pass that image.

## Returned images without an instance

Without an instance (the source's one-shot `agent ask`), still check images returned by the model, but do not copy them. The line after the answer gives the llm's original path; that file is kept at least one hour, so copy it to keep it.

## A model returns images without image

If an agent that implements this extension does not carry image, yet the llm's reply carries `"media"` (for example after switching only the llm to one that returns images):

- Text and calls proceed as usual, and the round is not a failed llm call. If it were, the next message would send it again and draw again.
- Do not copy the images or put them in history.
- Do not drop them silently: after the answer, add one line per image with kind, size, and the llm's original path, then say in English that it was not kept, how to add image, and that the file is kept at least one hour. Write the same line to X's log.

## Details

### Images printed after the answer

- In `history ls`, the mark of an image returned by the model has no file name: `[image png 998404B]`.
- After say, a later `listen <id>` prints the same lines.

### A model returns images without image

An example of that line:

```
[image png 998404B /tmp/pics/ab12.png not kept: this agent does not carry the extension image ("X agent ext add image" takes it on); the file stays there at least one hour]
```
