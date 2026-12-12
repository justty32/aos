"""report: collects the problems, decides error or warning, and prints them (text: one a line, or JSON)."""
import json
import os

CATEGORIES = ["versions", "needs", "numbering", "map", "links", "citations"]
SHORT = {"citations": 20}       # categories printed short unless --all: at most this many lines per code


class Report:
    def __init__(self, base, only=None, warn=None, strict=False):
        self.base = base
        self.only = set(only or CATEGORIES)
        self.warn = set(warn or [])
        self.strict = strict
        self.items = []
        self.notes = {}          # category -> one-line note (e.g. how much the citation scan read)

    def wants(self, cat):
        return cat in self.only

    def add(self, code, path, line, msg, warning=False):
        cat = code.split(".")[0]
        if cat not in self.only:
            return
        sev = "warning" if warning else "error"
        if cat == "map":
            sev = "error" if self.strict else "warning"
        if cat in self.warn or code in self.warn:
            sev = "warning"
        shown = os.path.relpath(path, self.base) if os.path.isabs(path) else path
        item = {"category": cat, "code": code, "severity": sev, "file": shown, "line": line, "message": msg}
        if item not in self.items[-50:]:        # the same problem found twice on one line (e.g. a key written twice) is one
            self.items.append(item)

    def counts(self):
        c = {k: {"error": 0, "warning": 0} for k in CATEGORIES if k in self.only}
        for i in self.items:
            c[i["category"]][i["severity"]] += 1
        return c

    def errors(self):
        return sum(1 for i in self.items if i["severity"] == "error")

    def sorted_items(self):
        order = {k: n for n, k in enumerate(CATEGORIES)}
        return sorted(self.items, key=lambda i: (order[i["category"]], i["severity"] != "error", i["code"], i["file"], i["line"]))

    def text(self, show_all=False):
        out, per_code = [], {}
        items = self.sorted_items()
        for i in items:
            per_code[i["code"]] = per_code.get(i["code"], 0) + 1
        shown = {}
        for i in items:
            lim = None if show_all else SHORT.get(i["category"])
            n = shown.get(i["code"], 0)
            shown[i["code"]] = n + 1
            if lim is not None and n >= lim:
                if n == lim:
                    out.append("more %s: %d more not shown (--all prints them)" % (i["code"], per_code[i["code"]] - lim))
                continue
            out.append("%s %s %s:%d %s" % (i["severity"], i["code"], i["file"], i["line"], i["message"]))
        for cat, c in self.counts().items():
            codes = sorted({i["code"] for i in items if i["category"] == cat})
            detail = ", ".join("%s %d" % (k.split(".", 1)[1], per_code[k]) for k in codes)
            note = ("; " + self.notes[cat]) if cat in self.notes else ""
            out.append("summary %s: %d errors, %d warnings%s%s" % (cat, c["error"], c["warning"], (" (" + detail + ")") if detail else "", note))
        w = sum(1 for i in items if i["severity"] == "warning")
        out.append("TOTAL: %d errors, %d warnings" % (self.errors(), w))
        return "\n".join(out)

    def json(self, root, scan):
        return json.dumps({"root": root, "scan": scan, "errors": self.errors(),
                           "warnings": sum(1 for i in self.items if i["severity"] == "warning"),
                           "counts": self.counts(), "notes": self.notes, "issues": self.sorted_items()}, ensure_ascii=False, indent=1)
