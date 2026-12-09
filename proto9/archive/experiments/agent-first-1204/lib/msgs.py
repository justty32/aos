# msgs.py: the agent's `prompts` (a list of messages), kept one of two ways for question 2: in memory (a) or as real files (b).
"""A message is a dict: {"role": system|user|assistant|tool, "text": str, "calls": [{"name", "args"}]}
("calls" only on assistant messages that ask for tools).

As a file (q2=b): name NNNN-ROLE, body = the text; an assistant message's tool calls are extra
lines "call NAME ARGS" at the end. Files whose names start with "." are ignored (temp files).
"""
import json, os


def parse(role, body):
    if role != "assistant":
        return {"role": role, "text": body}
    text, calls = [], []
    for line in body.split("\n"):
        if line.startswith("call "):
            name, _, args = line[5:].partition(" ")
            calls.append({"name": name, "args": args})
        else:
            text.append(line)
    return {"role": role, "text": "\n".join(text).strip("\n"), "calls": calls}


def render(m):
    lines = [m["text"]] if m["text"] else []
    lines += [f"call {c['name']} {c['args']}".rstrip() for c in m.get("calls") or []]
    return "\n".join(lines)


def load_dir(d):
    out = []
    for name in sorted(os.listdir(d)):
        if name.startswith(".") or "-" not in name:
            continue
        with open(os.path.join(d, name)) as f:
            out.append(parse(name.split("-", 1)[1], f.read()))
    return out


def show(msgs):
    """Human-readable listing, one message per block: 'N role: text'."""
    return "\n".join(f"{i} {m['role']}: {render(m)}" for i, m in enumerate(msgs))


class MemPrompts:
    """q2=a: the list lives in the agent's memory. Nothing is written. Read it through P/prompts (a program)."""
    how = "memory"

    def __init__(self, P):
        self.items = []

    def add(self, m):
        self.items.append(m)

    def all(self):
        return list(self.items)

    def llm_arg(self):
        """How to hand the table to `llm`: not addressable, so '-' and JSON on stdin (small 【擬】 4)."""
        return "-", json.dumps(self.items)


class FilePrompts:
    """q2=b: P/prompts/ is a real folder, one file per message. The folder is the truth: others may cat, ls, rm."""
    how = "files"

    def __init__(self, P):
        self.d = os.path.join(P, "prompts")
        os.makedirs(self.d)

    def add(self, m):
        names = [n for n in os.listdir(self.d) if n[:4].isdigit()]
        n = max([int(x[:4]) for x in names], default=-1) + 1
        tmp = os.path.join(self.d, f".new{os.getpid()}")
        with open(tmp, "w") as f:
            f.write(render(m))
        os.replace(tmp, os.path.join(self.d, f"{n:04d}-{m['role']}"))

    def all(self):
        return load_dir(self.d)

    def llm_arg(self):
        """Addressable: pass the path (small 【擬】 4)."""
        return self.d, None


KINDS = {"a": MemPrompts, "b": FilePrompts}
