This file is the implementation file of the image extension: the standard agent's limits on images and where copies are kept.

# image: implementation

← [image](readme.md)

Nothing in this file is required by the spec: another implementation may choose other numbers or keep copies elsewhere.

## Attaching images

Images given by people and images returned by the model share the same limits:

- At most 5 MiB per image.
- At most 8 images per entry.
- At most 25 million pixels (width times height); an image whose width and height cannot be read from its header is also rejected.

## Copied images live in the instance

- Copies are in `X/agent/media/`, named by the first 16 hex digits of the content hash plus the extension, for example `9f86d081884c7d65.png`. Images with the same content share one copy.
- The files are read-only.
- A copy no entry points to is deleted at the next save.
- If `X/agent/media/` does not exist, it is not created: an agent that never took an image has no such folder.
