# Turns a collected aos tree into one self-contained HTML page with an inline SVG node diagram.
import html

CW, ROW, IND, BH = 7.5, 46, 28, 38  # px per char, row height, indent per depth, box height
CSS = ("body{font-family:sans-serif;margin:16px}svg text{font-family:monospace;font-size:12px}"
       ".box{fill:#eaf4ea;stroke:#4a8a4a;stroke-width:1.5}.stopped{fill:#e4e4e4;stroke:#888}"
       ".warn{stroke:#d22;stroke-width:3}.line{stroke:#777;fill:none}pre{background:#f6f6f6;padding:8px}")


def rows(node, depth=0, parent=-1, out=None):
    out = [] if out is None else out
    out.append((node, depth, parent))
    me = len(out) - 1
    for c in node["children"]:
        rows(c, depth + 1, me, out)
    return out


def labels(n):
    kind = ",".join(n["ext"]) or "-"
    return "%s [%s]" % (n["name"], kind), "%s / %s" % (n["state"], n["status"] or "-")


def cls(n):
    c = "box"
    if n["state"] not in ("running", "added"):
        c += " stopped"
    if n["warnings"]:
        c += " warn"
    return c


def svg(tree):
    rs = rows(tree)
    geo = []  # (x, y, w) per row
    for i, (n, d, _) in enumerate(rs):
        w = max(len(t) for t in labels(n)) * CW + 20
        geo.append((10 + d * IND, 10 + i * ROW, w))
    width = int(max(x + w for x, _, w in geo) + 10)
    height = 10 + len(rs) * ROW
    p = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'
         % (width, height, width, height)]
    for i, (n, d, par) in enumerate(rs):
        x, y, w = geo[i]
        if par >= 0:
            px, py, _ = geo[par]
            p.append('<path class="line" d="M%d,%d L%d,%d L%d,%d"/>'
                     % (px + 12, py + BH, px + 12, y + BH // 2, x, y + BH // 2))
    for i, (n, d, par) in enumerate(rs):
        x, y, w = geo[i]
        a, b = labels(n)
        p.append('<rect class="%s" x="%d" y="%d" width="%d" height="%d" rx="7"/>' % (cls(n), x, y, w, BH))
        p.append('<text x="%d" y="%d">%s</text>' % (x + 10, y + 16, html.escape(a)))
        p.append('<text x="%d" y="%d">%s</text>' % (x + 10, y + 31, html.escape(b)))
    p.append("</svg>")
    return "\n".join(p)


def legend():
    items = [("box", "running (idle/busy)"), ("box stopped", "stopped"), ("box warn", "has warnings")]
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="480" height="30">']
    for i, (c, t) in enumerate(items):
        out.append('<rect class="%s" x="%d" y="6" width="22" height="16" rx="4"/>' % (c, 5 + i * 160))
        out.append('<text x="%d" y="19">%s</text>' % (33 + i * 160, html.escape(t)))
    out.append("</svg>")
    return "\n".join(out)


def all_warnings(node, path=None):
    """(where, text) pairs; where is "/" for the root, else the path under it, e.g. repo-aos/main."""
    here = "/" if path is None else (path + "/" if path not in ("", "/") else "") + node["name"]
    out = [(here, w) for w in node["warnings"]]
    for c in node["children"]:
        out += all_warnings(c, "" if path is None else here)
    return out


def page(tree, ascii_text):
    ws = all_warnings(tree)
    wl = "".join("<li>%s: %s</li>" % (html.escape(p), html.escape(w)) for p, w in ws) or "<li>none</li>"
    return ("<!DOCTYPE html>\n<html><head><meta charset=\"utf-8\"><title>tree-draw %s</title>"
            "<style>%s</style></head><body>\n<h1>%s</h1>\n%s\n%s\n<h2>Warnings (%d)</h2><ul>%s</ul>\n"
            "<details><summary>ASCII</summary><pre>%s</pre></details>\n</body></html>\n"
            % (html.escape(tree["name"]), CSS, html.escape(tree["name"]), legend(), svg(tree),
               len(ws), wl, html.escape(ascii_text)))
