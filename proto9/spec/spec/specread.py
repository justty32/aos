# Reading a spec tree for the spec checker: its folders, the lines of a file, and the headings and links outside code.
"""Used by speccheck.py and specsame.py; CannotTell is raised for what the checker answers with "error:" (exit 2)."""
import os
import re

HEAD_RE = re.compile(r'(#{1,6}) +(.*\S)')
LINK_RE = re.compile(r'\[[^\]]*\]\(([^)\s]+)\)')
# Inline code (CommonMark): a run of N backticks closes at the next run of exactly N.
CODE_RE = re.compile(r'(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)')


class CannotTell(Exception):
    """The answer is error: (exit 2)."""


def read_lines(path):
    """-> the lines of a text file, or None when it is not UTF-8. Raises CannotTell when it cannot be read."""
    try:
        with open(path, encoding='utf-8') as f:
            return f.read().split('\n')
    except UnicodeDecodeError:
        return None
    except OSError as e:
        raise CannotTell(f'cannot read {path}: {e.strerror}') from e


def prose(lines):
    """-> [(line number, line)] for the lines outside code blocks."""
    out, fenced = [], False
    for n, line in enumerate(lines, 1):
        if line.lstrip().startswith('```'):
            fenced = not fenced
        elif not fenced:
            out.append((n, line))
    return out


def headings(lines):
    """-> [(line number, level, text)] for the headings outside code blocks."""
    found = ((n, HEAD_RE.fullmatch(line.rstrip())) for n, line in prose(lines))
    return [(n, len(m.group(1)), m.group(2)) for n, m in found if m]


def links(lines):
    """-> [(line number, target without #anchor)] for the relative links outside code."""
    out = []
    for n, line in prose(lines):
        for target in LINK_RE.findall(CODE_RE.sub('', line)):
            target = target.split('#')[0]
            if target and '://' not in target and not target.startswith('mailto:'):
                out.append((n, target))
    return out


def join(rel, name):
    """-> the path of name, from the target, the way it is printed."""
    return os.path.normpath(os.path.join(rel, name))


FILE_FOLDERS = ('decl', 'test')     # folders of decl files and the scripts they run: not specs ("Runnable files" in aos-spec/spec)


def is_file_folder(path):
    """-> whether path is a decl/ or test/ folder holding no .md file: such a folder is master-tree files, not a spec."""
    if os.path.basename(path) not in FILE_FOLDERS or not os.path.isdir(path):
        return False
    try:
        return not any(n.endswith('.md') for n in os.listdir(path))
    except OSError:
        return False


def walk(root):
    """-> [(folder path, path from root, sorted names)] for root and every folder under it; hidden folders and decl/ and test/
    folders of files are not entered."""
    out = []
    try:
        for folder, dirs, files in os.walk(root):
            dirs[:] = sorted(d for d in dirs if not d.startswith('.') and not is_file_folder(os.path.join(folder, d)))
            out.append((folder, os.path.relpath(folder, root), sorted(dirs + files)))
    except OSError as e:
        raise CannotTell(f'cannot list {root}: {e.strerror}') from e
    return out
