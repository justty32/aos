# agents-check 的一部分：skills/ 與 memory/ 的檢查。由 .exec 呼叫，不單獨執行。
import os, re

TYPES = ("user", "feedback", "project", "reference")


def check(ROOT, read, bad, skill_fields=()):
    for top, main in (("skills", "SKILL.md"), ("memory", "memory.md")):
        base = os.path.join(ROOT, top)
        if not os.path.isdir(base):
            bad(base, "不存在")
            continue
        names = sorted(os.listdir(base))
        real = {n for n in names if os.path.isdir(os.path.join(base, n))}
        indexes = ("index.md", "index-detail.md", "index-code.md")    # index-code.md 可有可無
        for n in names:
            if n not in real and n not in indexes:
                bad(os.path.join(base, n), "這一層只放索引和資料夾")
        for n in indexes[:2]:
            if not os.path.isfile(os.path.join(base, n)):
                bad(base, "沒有 %s" % n)

        path = os.path.join(base, "index.md")
        if os.path.isfile(path):
            text = read(path)
            if os.path.getsize(path) > 4096:
                bad(path, "超過 4 KB，開場要讀的索引要短")
            listed, started = [], False
            for line in text.splitlines():
                m = re.match(r"- \[([^\]]+)\]\(([^)]+)\)：(.+)$", line)
                if m:
                    started = True
                    listed.append(m.group(1))
                    if m.group(2) != "%s/%s" % (m.group(1), main):
                        bad(path, "%s 要連到 %s/%s" % (m.group(1), m.group(1), main))
                    if len(m.group(3)) > 80:
                        bad(path, "%s 的簡介太長（%d 字，上限 80）" % (m.group(1), len(m.group(3))))
                elif line.strip() and (started or line.lstrip().startswith("-")):
                    bad(path, "每項只能一行，格式是 - [名稱](名稱/%s)：簡介；不合的行：%s" % (main, line[:30]))
            for k in sorted(real - set(listed)):
                bad(path, "漏了 %s" % k)
            for k in sorted(set(listed) - real):
                bad(path, "%s 不存在" % k)
            for k in sorted({k for k in listed if listed.count(k) > 1}):
                bad(path, "%s 重複" % k)

        path = os.path.join(base, "index-detail.md")
        if os.path.isfile(path):
            heads = set(re.findall(r"^## (.+)$", read(path), flags=re.M))
            for k in sorted(real - heads):
                bad(path, "漏了 ## %s" % k)
            for k in sorted(heads - real):
                bad(path, "## %s 沒有對應的資料夾" % k)

        for k in sorted(real):
            path = os.path.join(base, k, main)
            if not os.path.isfile(path):
                bad(os.path.join(base, k), "沒有 %s" % main)
                continue
            m = re.match(r"---\n(.*?)\n---\n", read(path), flags=re.S)
            meta = dict(re.findall(r"^(\w+): *(.+)$", m.group(1), flags=re.M)) if m else {}
            if meta.get("name") != k:
                bad(path, "frontmatter 的 name 要是 %s" % k)
            if not meta.get("description"):
                bad(path, "frontmatter 缺 description")
            for field in skill_fields if top == "skills" else ():
                if not meta.get(field):
                    bad(path, "frontmatter 缺 %s" % field)
            if top == "memory":
                if meta.get("type") not in TYPES:
                    bad(path, "frontmatter 的 type 要是 %s 之一" % "、".join(TYPES))
                if os.path.getsize(path) > 2048:
                    bad(path, "超過 2 KB，細節移到 notes")
