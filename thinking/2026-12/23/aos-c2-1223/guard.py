# guard.py: the checks made before a blueprint is loaded (an ast whitelist), its origins, lines that led to nothing, limits.
import ast
import os
import re
import sys

sys.dont_write_bytecode = True

FUNCTIONS = ("blueprint", "proc", "ref", "var")
PROC_KEYWORDS = ("cwd", "procs", "mail", "goal", "env", "ext_add", "ext_rm")


class _Check:
    def __init__(self, *, literal_paths, text):
        self.literal_paths, self.text = literal_paths, text
        self.assigned, self.problems = {}, []

    def bad(self, node, why):
        self.problems.append(f"line {getattr(node, 'lineno', '?')}: {why}")

    def module(self, tree):
        for i, stmt in enumerate(tree.body):
            if isinstance(stmt, ast.ImportFrom):
                if stmt.module != "aos_blueprint" or stmt.level or any(a.asname or a.name not in FUNCTIONS for a in stmt.names):
                    self.bad(stmt, "only `from aos_blueprint import blueprint, proc, ref, var` may be imported")
            elif isinstance(stmt, ast.Expr) and i == 0 and _is_str(stmt.value):
                continue
            elif isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
                self.expr(stmt.value)
            elif isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
                name = stmt.targets[0].id
                if name in FUNCTIONS or name.startswith("__"):
                    self.bad(stmt, f"{name} may not be assigned")
                self.expr(stmt.value)
                self.assigned[name] = stmt.value
            else:
                self.bad(stmt, f"{type(stmt).__name__} is not allowed")

    def expr(self, node):
        if _is_str(node):
            return
        if isinstance(node, ast.Name):
            if node.id not in self.assigned:
                self.bad(node, f"the name {node.id} is not allowed")
        elif isinstance(node, ast.JoinedStr):
            for part in node.values:
                if isinstance(part, ast.FormattedValue):
                    if part.format_spec is not None or part.conversion != -1:
                        self.bad(node, "format specs and conversions are not allowed")
                    self.expr(part.value)
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            self.expr(node.left)
            self.expr(node.right)
        elif isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values):
                if key is None:
                    self.bad(node, "** is not allowed")
                else:
                    self.expr(key)
                self.expr(value)
        elif isinstance(node, (ast.List, ast.Tuple)):
            for item in node.elts:
                self.expr(item)
        elif isinstance(node, ast.Call):
            self.call(node)
        else:
            self.bad(node, f"{type(node).__name__} is not allowed")

    def call(self, node):
        name = node.func.id if isinstance(node.func, ast.Name) else None
        if name not in FUNCTIONS:
            self.bad(node, f"only {', '.join(FUNCTIONS)} may be called")
            return
        if len(node.args) != 1 or isinstance(node.args[0], ast.Starred):
            self.bad(node, f"{name}() takes one argument by position")
        for kw in node.keywords:
            if name != "proc" or kw.arg not in PROC_KEYWORDS:
                self.bad(node, f"{name}() does not take {kw.arg or '**'}")
        for value in list(node.args) + [kw.value for kw in node.keywords]:
            self.expr(value)
        if name == "var" and not (node.args and _is_str(node.args[0])):
            self.bad(node, "var() takes a literal name")
        if name == "proc":
            self.proc_rules(node)

    def resolve(self, node):
        seen = set()
        while isinstance(node, ast.Name) and node.id in self.assigned and node.id not in seen:
            seen.add(node.id)
            node = self.assigned[node.id]
        return node

    def proc_rules(self, node):
        """Rules for a text that is not the caller's own blueprint (literal_paths False)."""
        if self.literal_paths:
            return
        kws = {kw.arg: kw.value for kw in node.keywords}
        for what, value in [("target", a) for a in node.args[:1]] + [("cwd", kws[k]) for k in ("cwd",) if k in kws]:
            if not _is_call(self.resolve(value), "var"):
                self.bad(node, f"the {what} must be var(...) of the names file")
        letters = self.resolve(kws.get("mail"))
        for letter in getattr(letters, "elts", []):
            letter = self.resolve(letter)
            pairs = zip(getattr(letter, "keys", []), getattr(letter, "values", []))
            if not any(_is_str(k) and k.value == "from" and _is_call(self.resolve(v), "ref") for k, v in pairs):
                self.bad(node, "the sender of a letter must be ref(...)")
        if "env" in kws:
            env = self.resolve(kws["env"])
            for item in getattr(env, "elts", [env]):
                if not (_is_str(item) and re.search(rf"\b{re.escape(item.value)}\b", self.text)):
                    self.bad(node, "an env name must stand in the text")


def _is_str(node):
    return isinstance(node, ast.Constant) and isinstance(node.value, str)


def _is_call(node, name):
    return isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == name


def check_source(*, source, literal_paths, text):
    """-> list of problems; empty when the blueprint may be loaded. literal_paths: the caller's own .py (literal targets,
    cwds and senders allowed). text: the text the blueprint was made from."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError) as e:
        return [f"not Python: {e}"]
    check = _Check(literal_paths=literal_paths, text=text)
    check.module(tree)
    return check.problems


def loaded_problems(*, bp, targets, folders, text):
    """The rules for a translation judged again on the loaded Blueprint, which no way of writing can hide from: every target
    is in targets (the values of source and base names), every cwd in folders (of folder and copy names), every sender a
    ref(), every env name in the text."""
    out = []

    def level(procs, prefix):
        for proc_id, p in procs.items():
            path = prefix + proc_id
            if not isinstance(p.target, str) or p.target not in targets:
                out.append(f"{path}: the target must be var(...) of a source or base name")
            if p.cwd is not None and p.cwd not in folders:
                out.append(f"{path}: the cwd must be var(...) of a folder or copy name")
            if any(isinstance(letter.sender, str) for letter in p.mail):
                out.append(f"{path}: the sender of a letter must be ref(...)")
            for name in list(p.env) + list(p.env_set):
                if name in p.env_set or not re.search(rf"\b{re.escape(name)}\b", text):
                    out.append(f"{path}: the env name {name} must stand in the text")
            level(p.procs, path + "/")

    level(bp.procs, "")
    return out


def empty_letters(*, bp):
    """-> what is missing for each letter of the loaded Blueprint that says nothing."""
    out = []

    def level(procs, prefix):
        for proc_id, p in procs.items():
            for letter in p.mail:
                if not letter.text.strip():
                    sender = "/".join(getattr(letter.sender, "proc_ids", ())) or str(letter.sender)
                    out.append(f"what the letter from {sender} to {prefix + proc_id} says")
            level(p.procs, prefix + proc_id + "/")

    level(bp.procs, "")
    return out


def vars_read(*, source):
    """-> the names given to var() in a source that passed check_source."""
    return sorted({n.args[0].value for n in ast.walk(ast.parse(source)) if _is_call(n, "var")})


def origins_of(*, source):
    """-> [{"thing": node path, "lines": "a-b"}] from the proc() calls of a source that passed check_source. A proc with
    procs under it has the lines up to where those begin."""
    tree = ast.parse(source)
    check = _Check(literal_paths=True, text="")
    check.assigned = {s.targets[0].id: s.value for s in tree.body if isinstance(s, ast.Assign)}
    out = []

    def level(node, prefix):
        node = check.resolve(node)
        for key, value in zip(getattr(node, "keys", []), getattr(node, "values", [])):
            key, value = check.resolve(key), check.resolve(value)
            if not (_is_str(key) and _is_call(value, "proc")):
                continue
            below = next((kw.value for kw in value.keywords if kw.arg == "procs"), None)
            last = value.end_lineno if below is None else max(value.lineno, below.lineno - 1)
            out.append({"thing": prefix + key.value, "lines": span(first=value.lineno, last=last)})
            if below is not None:
                level(below, prefix + key.value + "/")

    for stmt in tree.body:
        if isinstance(stmt, ast.Expr) and _is_call(stmt.value, "blueprint") and stmt.value.args:
            level(stmt.value.args[0], "")
    return out


def span(*, first, last):
    return str(first) if first == last else f"{first}-{last}"


def _lines(value):
    m = re.fullmatch(r"([0-9]+)(?:-([0-9]+))?", str(value))
    if not m:
        return None
    first, last = int(m.group(1)), int(m.group(2) or m.group(1))
    return range(first, last + 1) if 1 <= first <= last else None


def coverage_problems(*, text, origins, unused):
    """-> problems: an origin or unused entry with lines that are not there, and non-blank lines in neither."""
    lines = text.splitlines()
    covered, out = set(), []
    for entry in list(origins) + list(unused):
        got = _lines(entry.get("lines"))
        if got is None or got[-1] > len(lines):
            out.append(f"lines {entry.get('lines')!r} of {entry.get('thing', 'unused')} are not in the text")
        else:
            covered |= set(got)
    left = [n for n, line in enumerate(lines, 1) if line.strip() and n not in covered]
    runs = []
    for n in left:
        if runs and n == runs[-1][1] + 1:
            runs[-1][1] = n
        else:
            runs.append([n, n])
    return out + [f"lines {span(first=a, last=b)} led to nothing" for a, b in runs]


def limit(*, stated, granted):
    """-> (effective limit, "text" or "default"): the text may ask for less than the caller grants, never more."""
    if stated is not None and stated < granted:
        return stated, "text"
    return granted, "default"
