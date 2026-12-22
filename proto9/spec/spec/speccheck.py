# The spec checker's checks of one tree: names, contents, and each .md file's size, skeleton and links.
"""Each check_* function adds lines to the Report it is given (see .exec); rules are cited by heading in aos-spec/spec."""
import os
import re

from specread import CODE_RE, LINK_RE, headings, is_file_folder, join, links, prose, read_lines, walk

README_MAX = 4 * 1024          # bytes, "Sizes" in aos-spec/spec
OTHER_MAX = 8 * 1024           # bytes, same rule
CONTENTS = ('Contents', '夾裡有什麼')      # the contents heading in the English tree and in the Chinese tree
ENTRY, INDEX, MAIN_DIR = 'readme.md', 'index.md', 'main'
RESERVED_DIRS = ('readme', 'index', 'usage')            # "File names" in aos-spec/spec
NAME_RE = re.compile(r'[a-z][a-z0-9]*(-[a-z0-9]+)*')     # lowercase words; a leading digit would be numbering
LIST_RE = re.compile(r'\s*\d+\. ')


def in_main(folder):
    """-> whether folder is a main/ folder, which has no readme.md ("When it becomes a folder" in aos-spec/spec)."""
    return os.path.basename(os.path.abspath(folder)) == MAIN_DIR


def check_names(folder, rel, names, rep):
    """The names in one folder: "File names" and "When it becomes a folder" in aos-spec/spec."""
    is_main = in_main(folder)
    if is_main and ENTRY in names:
        rep.bad(join(rel, ENTRY), 'main/ has no readme.md; the entry is the readme.md one level up', 'When it becomes a folder')
    if not is_main and ENTRY not in names:
        rep.bad(rel, 'no readme.md; every spec folder has one as its entry', 'File names')
    for name in names:
        path, here = os.path.join(folder, name), join(rel, name)
        if name.startswith('.'):
            continue
        is_dir = os.path.isdir(path)
        if is_dir and is_file_folder(path):
            continue                                     # a decl/ or test/ folder of files: only has to be listed
        stem = name if is_dir else name[:-3] if name.endswith('.md') else None
        if stem is None:
            continue                                     # a program or decl.json in the folder: only has to be listed
        if not NAME_RE.fullmatch(stem):
            rep.bad(here, 'the name is not lowercase English words joined by "-" (and no number in front)', 'File names')
        if is_dir and name in RESERVED_DIRS:
            rep.bad(here, f'"{name}" cannot be the name of a branch or a subdomain', 'File names')
        if is_dir and name + '.md' in names:
            rep.bad(here, f'{name}/ and {name}.md are both here; keep the folder and move the file into it', 'When it becomes a folder')


def check_contents(folder, rel, names, texts, rep):
    """Every item of a folder is named in its contents: "readme.md and index.md" in aos-spec/spec."""
    if ENTRY not in names or texts.get(ENTRY) is None:
        return
    lines = texts[ENTRY]
    heads = [h for h in headings(lines) if h[1] == 2]
    at = [i for i, h in enumerate(heads) if h[2] in CONTENTS]
    listing, here = [], join(rel, ENTRY)
    if at:
        listing = lines[heads[at[0]][0]:]
        if at[0] != len(heads) - 1:
            rep.bad(here, f'"## {heads[at[0]][2]}" is not the last section', 'readme.md and index.md', heads[at[0]][0])
    if INDEX in names:
        listing = listing + (texts.get(INDEX) or [])
        if INDEX not in [t for _, t in links(lines)]:
            rep.bad(here, 'index.md is here but readme.md has no link to it', 'readme.md and index.md')
    items = [n for n in names if n not in (ENTRY, INDEX)]
    if items and not at and INDEX not in names:
        rep.bad(here, f'no "## {CONTENTS[0]}" section (and no index.md) to list what the folder holds', 'readme.md and index.md')
        return
    linked = {t.rstrip('/') for _, t in links(listing)}
    named = {t.split('/')[0] for t in linked} | {m.group(0).strip('`').rstrip('/') for line in listing for m in CODE_RE.finditer(line)}
    for name in items:
        if name not in named:
            rep.bad(here, f'the contents do not list {name}', 'readme.md and index.md')
        if name == MAIN_DIR and os.path.isdir(os.path.join(folder, name)):
            for sub in sorted(os.listdir(os.path.join(folder, name))):
                if f'{name}/{sub}' not in linked:
                    rep.bad(here, f'the contents do not list {name}/{sub}', 'When it becomes a folder')


def check_file(folder, rel, name, lines, rep):
    """One .md file: "Sizes" in aos-spec/spec, then the skeleton and the links ("Layout", "Links")."""
    here, path = join(rel, name), os.path.join(folder, name)
    size, limit = os.path.getsize(path), README_MAX if name == ENTRY else OTHER_MAX
    if size > limit:
        rep.note(here, f'{size} bytes, over the suggested {limit}', 'Sizes')
    if lines is None:
        rep.bad(here, 'not UTF-8 text')
        return
    heads = headings(lines)
    tops = [h for h in heads if h[1] == 1]
    if not lines[0].strip() or lines[0][0] in '#←|-':
        rep.bad(here, 'the first line is not a sentence saying what the file is', 'Layout', 1)
    if len(tops) != 1:
        rep.bad(here, f'{len(tops)} "#" headings; a file has exactly one', 'Layout')
    elif heads[0] is not tops[0]:
        rep.bad(here, 'a heading comes before the "#" heading', 'Layout', heads[0][0])
    for n, level, _ in heads:
        if level > 4:
            rep.bad(here, 'a heading deeper than "####"', 'Layout', n)
    for n, line in prose(lines):
        if LIST_RE.match(line):
            rep.bad(here, 'a "1." list; use "-" lists and one heading per rule', 'Layout', n)
    up = [(n, LINK_RE.findall(line)) for n, line in prose(lines) if line.startswith('←')]
    want = ENTRY if name != ENTRY else '../'
    if in_main(folder):
        want = '../' + ENTRY
    if not up:
        if not (rel == '.' and name == ENTRY):      # the top of the whole tree has nothing above it ("Links")
            rep.bad(here, 'no "←" line pointing one level up', 'Links')
    elif len(up[0][1]) != 1 or not (up[0][1][0] == want or want == '../' and up[0][1][0].startswith(want)):
        rep.bad(here, f'the "←" line should hold one link, to {want}{"<entry>" if want == "../" else ""}', 'Links', up[0][0])
    for n, target in links(lines):
        parts = target.rstrip('/').split('/')
        if len(parts) > 2 or '..' in parts[1:]:
            rep.bad(here, f'the link {target} goes further than the same folder, one level up or one level down', 'Links', n)
        elif not os.path.exists(os.path.join(folder, target)):
            rep.bad(here, f'the link {target} points to nothing', 'Links', n)


def check_tree(target, rep):
    """Run every per-folder and per-file check on target and the folders under it."""
    for folder, rel, names in walk(target):
        texts = {n: read_lines(os.path.join(folder, n)) for n in names if n.endswith('.md') and os.path.isfile(os.path.join(folder, n))}
        check_names(folder, rel, names, rep)
        check_contents(folder, rel, names, texts, rep)
        for name, lines in texts.items():
            check_file(folder, rel, name, lines, rep)
