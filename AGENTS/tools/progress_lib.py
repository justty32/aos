# progress_lib: read the AGENTS/progress.json hub and its category files (new and old format) and make one-line summaries of entries.
import json, os, re

LIMIT = 160
PREFIX_RE = re.compile(r"(這夾是.*?紀錄[：:]|這夾是[^：:]*[：:]|This folder is .*?:)")      # same as commit_queue_dayrow
GROUPS = ("categories", "freeze")


class ProgressError(Exception):
    pass


def default_repo(here):
    """The repo root for a script in AGENTS/tools: the parent of the tools dir's parent."""
    return os.path.dirname(os.path.dirname(os.path.abspath(here)))


def _load_json(path, what):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except OSError as e:
        raise ProgressError("cannot read %s %s: %s" % (what, path, e.strerror or e))
    except ValueError as e:
        raise ProgressError("bad JSON in %s %s: %s" % (what, path, e))


def load(repo):
    """Return {group: {category: (title or None, {key: value})}} for 'categories' and 'freeze' (a missing freeze is empty)."""
    base = os.path.join(repo, "AGENTS")
    hub = _load_json(os.path.join(base, "progress.json"), "hub")
    if not isinstance(hub, dict):
        raise ProgressError("hub %s is not a JSON object" % os.path.join(base, "progress.json"))
    out = {}
    for g in GROUPS:
        out[g] = {}
        cats = hub.get(g) or {}
        if not isinstance(cats, dict):
            raise ProgressError("hub: %s is not an object" % g)
        for name, ref in cats.items():
            p = ref.get("$ref") if isinstance(ref, dict) else None
            if not isinstance(p, str):
                raise ProgressError("hub: %s/%s has no $ref" % (g, name))
            doc = _load_json(os.path.join(base, p.split("#", 1)[0]), "category file")
            if not isinstance(doc, dict):
                raise ProgressError("category file for %s is not a JSON object" % name)
            body = doc["open"] if isinstance(doc.get("open"), dict) else {k: v for k, v in doc.items() if not k.startswith("_")}
            title = doc.get("_title")
            out[g][name] = (title if isinstance(title, str) else None, body)
    return out


def entries(data):
    """Yield (group, category, key, value) for every entry in load()'s result."""
    for g, cats in data.items():
        for c, (_t, body) in cats.items():
            for k, v in body.items():
                yield g, c, k, v


def _first_line(text):
    for ln in text.splitlines():
        if ln.strip():
            return ln.strip()
    return ""


def _file_line(repo, rel, base=None):
    p = os.path.normpath(os.path.join(base or repo, rel))
    if p.startswith(os.path.join(os.path.normpath(repo), "")) and os.path.isfile(p):
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                line = _first_line(f.read().replace("\r", "")).lstrip("#").strip()
                return PREFIX_RE.sub("", line, count=1).strip() or line
        except OSError:
            pass
    return None


def _cut(s):
    return s if len(s) <= LIMIT else s[:LIMIT - 1] + "…"


def _sum(v, repo):
    if isinstance(v, str):
        s = v.strip()
        if s and "\n" not in s:
            got = _file_line(repo, s)
            if got:
                return got
        return _first_line(v)
    if isinstance(v, list):
        if not v:
            return "[]"
        s = _sum(v[0], repo)
        return s + (" (+%d)" % (len(v) - 1) if len(v) > 1 else "")
    if isinstance(v, dict):
        if isinstance(v.get("$ref"), str) and len(v) == 1:
            got = _file_line(repo, v["$ref"].split("#", 1)[0], os.path.join(repo, "AGENTS", "progress"))
            return got if got else "(missing: %s)" % v["$ref"]
        pre = "[%s] " % v["status"] if isinstance(v.get("status"), str) and v["status"] != "open" else ""
        if isinstance(v.get("title"), str):
            body = _first_line(v["title"])
        else:
            body = next((_sum(x, repo) for f, x in v.items() if f not in ("status", "since", "date") and isinstance(x, (str, list))), "")
        post = ""
        for f in ("since", "date"):
            if isinstance(v.get(f), str):
                post = " (since %s)" % v[f]
                break
        return pre + body + post
    return json.dumps(v, ensure_ascii=False)


def summary(v, repo):
    """A one-line summary (at most 160 chars) of any entry value."""
    return _cut(_sum(v, repo))
