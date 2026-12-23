# prose.py: writes a tree's shape as sentences in the words of a names file (en or zh), adding a word for what it does not name.
import os
import re
import sys

sys.dont_write_bytecode = True
import names  # noqa: E402

SAY = {
    "en": {"head": "This is the team under the top kernel {tops}.", "top": "{id} is {word}{where}.",
           "under": "{id}, under {parent}, is {word}{where}.", "folder": "; it works in the {word}",
           "own": "; it works in its own folder", "env": "{path} takes the env names: {names}.",
           "ext_add": "{path} adds at level {level} the extensions: {names}.",
           "ext_rm": "{path} removes at level {level} the extensions: {names}.", "join": ", "},
    "zh": {"head": "以下是最上層 kernel {tops} 底下的一隊。", "top": "{id} 是{word}{where}。",
           "under": "{id} 在 {parent} 底下，是{word}{where}。", "folder": "，在 {word} 裡工作", "own": "，在它自己的夾裡工作",
           "env": "{path} 需要這些環境變數：{names}。", "ext_add": "{path} 在 {level} 這一級加上擴充：{names}。",
           "ext_rm": "{path} 在 {level} 這一級拿掉擴充：{names}。", "join": "、"},
}


def _article(word, lang):
    if lang == "zh":
        return "一個 " + word if word == "kernel" else " " + word if word.isascii() else word
    return ("an " if re.match(r"[aeiouAEIOU]", word) else "a ") + word


class _Words:
    """The words of the names file, and new ones for targets and folders it does not name."""

    def __init__(self, *, table, values, home, work):
        self.table = {word: spec for word, spec in table.values()}
        self.home, self.work = home, work
        self.targets, self.folders = {}, {}
        for name, value in values.items():      # what this job's names resolved to: a model source, a folder, a copy
            word, spec = table[name]
            (self.targets if set(spec) & {"source", "base"} else self.folders)[value] = word
        for word, spec in self.table.items():      # a node added by hand may use a source no var was read for
            if "source" in spec:
                self.targets.setdefault(spec["source"].replace("$AOS_HOME", home), word)

    def _new(self, base, spec):
        word = base if names.slug(base) else "thing"
        number, taken = 2, {names.slug(w) for w in self.table}
        out = word
        while names.slug(out) in taken:
            out, number = f"{word} {number}", number + 1
        self.table[out] = spec
        return out

    def target(self, path):
        if path not in self.targets:
            inside = path == self.home or path.startswith(self.home + os.sep)
            source = "$AOS_HOME" + path[len(self.home):] if inside else path
            self.targets[path] = self._new(os.path.basename(path), {"source": source})
        return self.targets[path]

    def folder(self, path):
        if path not in self.folders:
            under = path == self.work or path.startswith(self.work + os.sep)
            spec = {"folder": os.path.relpath(path, self.work) if under else path}
            self.folders[path] = self._new(f"folder {os.path.basename(path)}", spec)
        return self.folders[path]


def write(*, shape, table, values, home, work, lang):
    """-> (the prose, the names file's object that makes prose + names a complete source). shape: {path: fields}, parents
    first; table: names.load's; values: {var: value} of the job; home, work: what the shape's paths are under."""
    say, words = SAY[lang], _Words(table=table, values=values, home=home, work=work)
    lines = [say["head"].format(tops=say["join"].join(p for p in shape if "/" not in p))]
    for path, node in shape.items():
        parent, _, proc_id = path.rpartition("/")
        where = say["own"] if node["cwd"] is None else say["folder"].format(word=words.folder(node["cwd"]))
        word = _article(words.target(node["target"]), lang)
        lines.append(say["under" if parent else "top"].format(id=proc_id, parent=parent, word=word, where=where))
        if node["env"]:
            lines.append(say["env"].format(path=path, names=say["join"].join(node["env"])))
        for key in ("ext_add", "ext_rm"):
            lines += [say[key].format(path=path, level=level, names=say["join"].join(items))
                      for level, items in node[key].items()]
    about = "what the words of the text beside this file point to (written by tree back)"
    return "\n".join(lines) + "\n", {"about": about, "names": words.table}
