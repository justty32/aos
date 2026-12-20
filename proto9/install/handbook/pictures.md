Pictures: how an agent draws an architecture or status picture as text that renders. Never generate an image for a diagram; its text is unreliable, it costs tokens, and nobody can diff or check it.

# what

A picture is text: an indented tree, an ASCII box diagram, or inline SVG in one HTML file. You can write it, diff it, and check it with a script.

# rules

## choose the form

- A tree of things: an indented tree.
- Boxes and arrows: a box diagram.
- Numbers over time or across categories: a table, or an SVG chart. Not ASCII art.
- More than about 12 boxes, crossing edges, or colour that means state: SVG (see below).

## width

At most 80 columns; 100 is the hard limit. Assume a fixed-width font. Put the picture in a fenced block marked `text`, so markdown does not reflow it.

## characters

- Pick one set per picture, never mixed. Plain ASCII (`+ - | > v`) when in doubt; it works everywhere. Or the Unicode box set (`┌ ─ ┐ │ └ ┘ ├ ┤ ┬ ┴ ┼ → ↓`).
- No tabs. No emoji.
- No CJK or other wide characters inside or beside a box or column. A CJK character takes two columns, so the right border shifts.
- A non-ASCII name goes in a legend under the picture, and the picture uses a short ASCII label.

```text
+--------+     +--------+
| kernel |---->| a1     |    a1 = the agent named in the legend
+--------+     +--------+
```

## boxes

- Every line of a box has the same width. Pad the label with spaces.
- One label line per box if you can, three at most. Nest two levels at most.
- An arrow ends at a box edge, not inside.
- Many-to-one: join the lines in a bus, do not cross them.
- About 12 boxes at most; more, split into several pictures.

```text
+-----------+  +-----------+
| agent a   |  | agent b   |
+-----------+  +-----------+
      |              |
      +------+-------+
             v
      +-------------+
      | mail        |
      +-------------+
```

The same in the Unicode set (do not mix it with the one above):

```text
┌───────────┐  ┌───────────┐
│ agent a   │  │ agent b   │
└─────┬─────┘  └─────┬─────┘
      └──────┬───────┘
             ↓
      ┌─────────────┐
      │ mail        │
      └─────────────┘
```

## trees

Use the `tree --charset=ascii` style: `|-- ` and `` `-- `` with `|   ` to continue. Put facts in aligned columns after the name.

```text
kernel k1            running
|-- agent a1         running   timers 2
|-- agent a2         stopped   exit 1
`-- kernel k2        running
    `-- agent b1     running
```

## check before you send

Count the width of each line, for example `awk '{print length}' f`, or `len()` in Python. All border lines of one box must be equal.
Check there is no tab (`grep -P '\t' f`). If you cannot run a check, keep to ASCII and short labels.

## when to switch to SVG

Switch when there are more than about 12 boxes, edges cross, colour carries meaning (state), or the reader is a person in a browser.

Write the SVG by hand with absolute coordinates:

- `<rect>` plus `<text>` with `font-family="monospace"`. Make the width from the label: about 8 px per character at `font-size="13"`, plus padding.
- `<line>` or `<path>` for edges, and a `<marker>` for the arrowhead.

# html

## skeleton

One self-contained file: no external scripts, fonts or images. Escape `<`, `>` and `&` in text as `&lt;`, `&gt;`, `&amp;`. CJK is fine in HTML text; only fixed-width ASCII art has the width problem.

```html
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>aos status</title>
<style>
body { font-family: sans-serif; margin: 1em; }
svg text { font-family: monospace; font-size: 13px; }
</style>
</head>
<body>
<h1>aos status</h1>
<svg viewBox="0 0 240 60" width="240" height="60">
<defs><marker id="ah" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
<path d="M0,0 L8,4 L0,8 z"/></marker></defs>
<rect x="10" y="15" width="72" height="30" fill="none" stroke="black"/>
<text x="18" y="35">kernel</text>
<line x1="82" y1="30" x2="150" y2="30" stroke="black" marker-end="url(#ah)"/>
<rect x="150" y="15" width="64" height="30" fill="none" stroke="black"/>
<text x="158" y="35">agent</text>
</svg>
</body>
</html>
```
