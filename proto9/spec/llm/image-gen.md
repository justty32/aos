This file is the "Images out" branch of the llm interface: images in the reply, who writes and deletes their files, passing images in assistant messages back to the model, no silent dropping of returned images, and failed drawing; details are at the end.

# llm: images out

← [llm](readme.md)

stdin, stdout, message, the caller, exit code, "stdin may carry other keys": see main. A `"media"` item and "Do not drop images silently": see the branch [media.md](media.md).

## Images in the reply

A reply may carry `"media": [item, ...]`: the images the model returned this time.

- An item is as in "Images attached to a message": `type`, `mime`, and `path` are required; `"bytes"` is optional.
- With images, text may be empty.
- Images always go in files, never on stdout.
- An llm that returns no images omits this key.

## Returned images are files written by the llm

path identifies a finished file written by the llm: an absolute path the caller can read.

- A file appears in the reply only after it is completely written.
- The caller only reads it; it does not change or delete it. To keep an image, the caller copies it on receiving the reply.
- The llm deletes the file itself: keep it for at least one hour after that reply; after that the llm may delete it. Do not delete files not yet returned in a reply.

## An llm that returns images can do so on every call

The model decides whether to draw. There is no separate argument asking it to draw, and the llm does not look at extra stdin keys: an llm that returns images can return them on every call.

Expecting images from an llm that returns none is not an error; the reply has no images.

## Images in assistant messages

An assistant message in history may carry `"media"`: images the model returned earlier. The next call passes them to the model so it can see what it drew and change it.

- Follow "Do not drop images silently": when the llm passes that message to the model, its images must reach the model too.
- If the vendor's format has no "the model's own image", pass them in a message placed right after it, stating that these are the images of its previous reply. This also counts as passing them. An llm that takes images but returns none passes them this way too.
- An llm that takes no images sends no part of the call, per "stdin may carry other keys" in main.

## Do not drop returned images silently

If the model returned images, the llm either passes them on per "Images in the reply" or treats the whole call as not answered: return a non-zero exit code (not 3), with stdout explaining in English which image and why. It cannot return only the text and drop the images.

## When drawing fails

If the model tried to draw and failed (refused, or failed partway):

- If there is text, return it, followed by one English line saying the drawing failed and why.
- If there is no text, no calls, and no image, the call was not answered: return a non-zero exit code (not 3).

## Details

### Returned images are files written by the llm

- Do not let the caller see a partly written file; for example, write under another name and rename when done.
- Who writes: an llm run directly writes as the caller's user. For an llm in front of another llm, the llm behind writes and the path is passed back unchanged; the file must be where the caller can read it.
- The llm later deletes partial files left by a timeout or a kill.
