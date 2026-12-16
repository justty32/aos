# oaimedia.py: images in for the OpenAI-format llms (aos-spec/llm/media.md): a user message's "media" read from its files
# and sent as data URLs (user_content, the media function of oailib.to_messages), what to say when they cannot go
# (refused: which message, which image, why; exit 2, nothing sent) and the note added when a call carrying images fails.
# Used by llm/openai-image (through oaicli) and llm-kernel (a model with "openai" recorded as taking images).
import base64

from oailib import MediaError

MIMES = ('image/png', 'image/jpeg', 'image/gif', 'image/webp')       # the four kinds (aos-spec/llm/media.md, details)


def user_content(n, e, text):
    """The content of a user message that carries media: the words (when there are any), then each image as a data URL.
    Raises MediaError (which image and why) when one cannot go: nothing of the call is sent then."""
    media = e['media']
    if not isinstance(media, list) or not media:
        raise MediaError(n, '"media" is not a list of images')
    parts = [{'type': 'text', 'text': text}] if text else []
    for k, it in enumerate(media, 1):
        who = f'image {k}' + (f' ({it["name"]})' if isinstance(it, dict) and it.get('name') else '')
        if not isinstance(it, dict) or it.get('type') != 'image' or not isinstance(it.get('path'), str):
            raise MediaError(n, f'{who} is not an image item ({{"type": "image", "mime", "path"}})')
        if it.get('mime') not in MIMES:
            raise MediaError(n, f'{who} has mime {it.get("mime")!r}, not one of {", ".join(MIMES)}')
        try:
            with open(it['path'], 'rb') as fh:
                data = fh.read()
        except OSError as ex:
            raise MediaError(n, f'{who} cannot be read ({type(ex).__name__}: {ex.strerror or ex})')
        parts.append({'type': 'image_url', 'image_url': {'url': f'data:{it["mime"]};base64,' + base64.b64encode(data).decode()}})
    return parts


def refused(e, off):
    """The English for a MediaError (every message at once), numbered as the whole history counts (off: the messages a
    --fresh call left out before these)."""
    ns = [n + off for n, _ in e.every]
    return (f'cannot send the images of history message{"" if len(ns) == 1 else "s"} {", ".join(map(str, ns))}, so nothing '
            'was sent: ' + '; '.join(f'message {n + off}: {why}' for n, why in e.every)
            + '. Take each such message away (for an agent: "agent history rm N", highest number first: '
            + ', '.join(f'history rm {n}' for n in sorted(ns, reverse=True)) + ').')


def media_note(hist, off):
    """When a call carrying images fails upstream: which messages carry them and how to take one away."""
    got = [f'{n + off} ({", ".join(str(m.get("name") or "?") for m in e["media"] if isinstance(m, dict))})'
           for n, e in enumerate(hist, 1) if isinstance(e, dict) and isinstance(e.get('media'), list) and e['media']]
    if not got:
        return ''
    return (f' -- This call carried images: history message {"; message ".join(got)}. If the model refused an image, every '
            'later call sends it again and fails the same way until that message is gone (for an agent: "agent ctl cancel" '
            'drops the stopped round, "agent history rm N" takes a message away, highest number first).')
