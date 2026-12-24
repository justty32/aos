# aos_plain.py: text from a side that is not trusted, made plain for a terminal (no control characters; newline and tab are kept).
import codecs

# -> '?': every C0 control but newline and tab, DEL, the C1 controls, and the lone surrogates that stand for bytes that are not UTF-8
_PLAIN = {c: '?' for r in (range(0x20), range(0x7f, 0xa0), range(0xdc80, 0xdd00)) for c in r if c not in (0x09, 0x0a)}


def plain(text):
    """text (str) -> str with every character a terminal may obey shown as '?' (_PLAIN). Never fails."""
    return text.translate(_PLAIN)


class Plain:
    """plain() for bytes that come in pieces, one object per stream. Never fails."""
    def __init__(self):
        self._dec = codecs.getincrementaldecoder('utf-8')('surrogateescape')

    def feed(self, b, end=False):
        """The next piece -> bytes (UTF-8) to show, one '?' for each byte that is not UTF-8. A character cut between two
        pieces is held until it is whole; end=True: no more comes, so what is held is not UTF-8."""
        return plain(self._dec.decode(b, end)).encode('utf-8')
