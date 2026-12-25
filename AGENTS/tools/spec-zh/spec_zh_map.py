# The heading map of spec-zh: English heading text -> the Chinese text used for it in the Chinese tree (and the headings kept as is).
"""Also puts the spec checker's folder on the import path so that specread can be used from here and from spec_zh_page."""
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), 'proto9', 'spec', 'spec'))
import specread                     # noqa: E402  (the spec checker's reader, reused as it is)


class HMap(dict):
    """English heading -> Chinese heading where they differ; .kept holds the headings that are the same in both languages."""
    kept = frozenset()


def heading_map(spec_root, zh_root, old_en=None):
    """-> HMap from every pair of pages whose heading levels agree; the first one seen wins.
    old_en {rel: English text or None}: for these (stale) pages the Chinese headings are paired with that old text, not the
    current English; None means the old text is unknown and the page is skipped."""
    old_en = old_en or {}
    hmap, kept = HMap(), set()
    for folder, _, names in specread.walk(spec_root):
        for name in names:
            en_path = os.path.join(folder, name)
            zh_path = os.path.join(zh_root, os.path.relpath(en_path, spec_root))
            if not (name.endswith('.md') and os.path.isfile(en_path) and os.path.isfile(zh_path)):
                continue
            rel = os.path.relpath(en_path, spec_root)
            if rel in old_en and old_en[rel] is None:
                continue
            try:
                en_lines = old_en[rel].split('\n') if rel in old_en else specread.read_lines(en_path)
                en, zh = specread.headings(en_lines), specread.headings(specread.read_lines(zh_path))
            except (specread.CannotTell, TypeError):
                continue
            if [h[1] for h in en] == [h[1] for h in zh]:
                for a, b in zip(en, zh):
                    if a[2] != b[2]:
                        hmap.setdefault(a[2], b[2])
                    else:
                        kept.add(a[2])
    hmap.kept = frozenset(kept)
    return hmap
