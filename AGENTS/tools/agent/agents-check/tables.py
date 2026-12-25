# agents-check 的一部分：library/ 與 tools/ 的 _index.json 檢查。由 .exec 呼叫，不單獨執行。
import fnmatch, os, re

MAX_ITEMS, MAX_INDEX = 15, 6656


def check(ROOT, CFG, read, strip_code, load_index, bad):
    indexed = {}
    for top in ("library", "tools"):
        queue = [os.path.join(ROOT, top)]
        while queue:
            folder = queue.pop(0)
            path = os.path.join(folder, "_index.json")
            if not os.path.isfile(path):
                bad(folder, "沒有 _index.json")
                continue
            table = indexed[path] = load_index(path)
            wide = os.path.relpath(path, ROOT).replace(os.sep, "/") in CFG["wide_index"]
            if (len(table) > MAX_ITEMS and not wide) or os.path.getsize(path) > MAX_INDEX:
                bad(path, "索引超過 %d 項或 6.5 KB，要再分子資料夾" % MAX_ITEMS)
            entries = sorted(n for n in os.listdir(folder) if n not in ("_index.json", "__pycache__"))
            dirs = {n for n in entries if os.path.isdir(os.path.join(folder, n))}
            tools = {n for n in dirs if os.path.isfile(os.path.join(folder, n, "tooldef.json"))}
            covered = parts(folder, path, table, top, bad)
            for k in entries:
                if k not in table and not (covered(k) if k not in dirs else all(covered(f) for f in under(folder, k))):
                    bad(path, "漏了 %s" % k)
            for k in sorted(set(table) - set(entries)):
                bad(path, "%s 不存在" % k)
            for k in sorted(set(entries) & set(table)):
                item = table[k]
                if not isinstance(item, dict):
                    bad(path, "%s 不是物件" % k)
                    continue
                # 資料夾：library 一定要有下一層索引；tools 可以不分索引，整個算這一項的
                sub = k in dirs and k not in tools and (top == "library" or "index" in item)
                if sub:
                    need = ["description", "index"]
                    queue.append(os.path.join(folder, k))
                    if item.get("index") != k + "/_index.json":
                        bad(path, "%s 的 index 要是 %s/_index.json" % (k, k))
                elif top == "tools":
                    need = ["description", "writes"]
                else:
                    group = os.path.relpath(folder, os.path.join(ROOT, top)).split(os.sep)[0]
                    version = CFG["version_fields"].get(group, CFG["version_fields"][""])
                    need = ["description", "keywords", version, "verified", "evidence"]
                for field in need:
                    if not item.get(field):
                        bad(path, "%s 缺 %s" % (k, field))
                if not isinstance(item.get("keywords", []), list):
                    bad(path, "%s 的 keywords 要是陣列" % k)
                if k in tools and not os.access(os.path.join(folder, k, ".exec"), os.X_OK):
                    bad(path, "%s 缺可執行的 .exec" % k)
                if top == "library" and k not in dirs and k.endswith(".md"):
                    marks(CFG, strip_code(read(os.path.join(folder, k))), path, k, item, bad)
    return indexed


def under(folder, name):
    """folder/name 底下的檔案，相對 folder。"""
    out = []
    for d, ds, names in os.walk(os.path.join(folder, name)):
        ds[:] = [x for x in ds if x != "__pycache__"]
        out += [os.path.relpath(os.path.join(d, n), folder).replace(os.sep, "/") for n in names]
    return out


def parts(folder, path, table, top, bad):
    """回傳「這個相對路徑有沒有被某一項的 parts 涵蓋」。只有 tools/ 用 parts。"""
    patterns = []
    if top == "tools":
        everything = under(folder, ".")
        for k, item in table.items():
            got = item.get("parts", []) if isinstance(item, dict) else []
            if not isinstance(got, list):
                bad(path, "%s 的 parts 要是陣列" % k)
                continue
            for p in got:
                patterns.append(p)
                if not any(fnmatch.fnmatch(f, p) for f in everything):
                    bad(path, "%s 的 parts 沒有對到任何檔案：%s" % (k, p))
    return lambda name: any(fnmatch.fnmatch(name, p) for p in patterns)


def marks(CFG, text, path, k, item, bad):
    known, used = r"(%s)(?:\s[^】]*)?" % "|".join(CFG["marks"]), set()
    for mark in re.findall(r"【([^】\n]*)】", text):
        m = re.fullmatch(known, mark)
        if m:
            used.add(CFG["marks"][m.group(1)])
        else:
            bad(path, "%s 有不認得的標記【%s】" % (k, mark))
    used = used or ({CFG["unmarked"]} if CFG["unmarked"] else set())     # 整篇沒標記＝未評
    if used != set(item.get("evidence", [])):
        bad(path, "%s 的 evidence 與內文標記不同，內文是 %s" % (k, sorted(used)))
