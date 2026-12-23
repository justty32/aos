# show.py: `tree show`: the tree as it runs, with the source lines of each node, what it spent and what changed since the build.
import json
import os
import sys

sys.dont_write_bytecode = True
import build  # noqa: E402
import common  # noqa: E402
import exam  # noqa: E402
import scratchenv  # noqa: E402
import shape  # noqa: E402


def current_env():
    """-> (the Env, the record of the last build)."""
    record = common.load_current()
    if not os.path.exists(os.path.join(scratchenv.ENVDIR, "scratch.json")):
        raise common.BadUse("no scratch aos is up: run ./tree build TEXT")
    return scratchenv.Env(), record


def statuses(*, env, root, prefix=""):
    """-> {node path: (status, kind)} from `kernel ls -j`, down through the running kernels."""
    r = env.run(argv=["aos", "req", root, "kernel", "ls", "-j"], timeout=30)
    if r.returncode:
        return {}
    out = {}
    for entry in (json.loads(x) for x in r.stdout.splitlines()):
        path, x = prefix + entry["id"], os.path.join(root, "kernel", "procs", entry["id"])
        out[path] = (entry.get("status", "?"), entry.get("kind"))
        if entry.get("kind") != "add" and entry.get("status") == "running" and os.path.isdir(os.path.join(x, "kernel")):
            out.update(statuses(env=env, root=x, prefix=path + "/"))
    return out


def changes(*, built, now, comments):
    """-> one line per way the running tree is not what the text built. built, now: shapes; comments: of the read text."""
    out = []
    present = dict(now, **{p: {} for p in comments["added"]})
    for line in shape.compare(built, present):
        sign, path = line.split(" ")[:2]
        if path in comments["added"]:
            if sign == "+":
                out.append(f"+ {path} (in the tree, not in the text; origin unknown; added with kernel add)")
            elif line == f"~ {path} target: {built[path]['target']} -> None":
                out.append(f"~ {path}: now added with kernel add ({comments['added'][path]}) (changed)")
        elif sign == "+":
            out.append(f"+ {path} (in the tree, not in the text; origin unknown)")
        elif sign == "-":
            out.append(f"- {path} (in the text, not in the tree)")
        else:
            out.append(f"{line} (changed)")
    out += [f"~ {p}: llm line changed after start (changed)" for p in comments["llm_changed"]]
    out += [f"~ {p}: {s}, what is under it was not read" for p, s in comments["stopped"].items()]
    return out + [f"? not read: {why}" for why in comments["not_read"]]


def _tokens(n):
    if n is None:
        return "tokens unknown"
    return f"{n} tokens" if n < 1000 else f"{round(n / 1000)}k tokens"


def _what(*, env, record, path, node):
    """The last column of a node's line."""
    root = build.node_root(out_root=record["out_root"], path=path)
    got = env.spent(roots=[root], before={})
    if got["model_calls"] or (node or {}).get("target") in record["models"]:
        total = None if got["tokens_in"] is None else got["tokens_in"] + got["tokens_out"]
        return f"{got['model_calls']} calls, {'at least ' if got['partial'] else ''}{_tokens(total)}"
    return "kernel" if os.path.isdir(os.path.join(root, "kernel")) else "no model"


def _short(n):
    return "unknown" if n is None else str(n) if n < 1000 else f"{round(n / 1000)}k"


def translated_lines(*, translated):
    """The last lines of `tree show`."""
    if translated is None:
        return ["translated     not needed (the text is a blueprint)"]
    low = "at least " if translated["partial"] else ""
    calls = "calls unknown" if translated["model_calls"] is None else f"{translated['model_calls']} calls"
    head = (f"translated     {calls}, {low}{_short(translated['tokens_in'])} tokens in, {_short(translated['tokens_out'])} out, "
            f"money unknown; assumed {len(translated['assumed'])}")
    if not translated["assumed"]:
        return [head]
    return [f"{head}: {translated['assumed'][0]}"] + ["                 " + x for x in translated["assumed"][1:]]


def show():
    env, record = current_env()
    seen, why = exam.read_shape(env=env, root=record["out_root"])
    if seen is None:
        raise common.Failed(f"the tree cannot be read: {why}")
    now, comments, _ = seen
    built = common.read_json(path=os.path.join(record["folder"], "shape.json"))
    lines_of = {o["thing"]: o["lines"] for o in common.read_json(path=os.path.join(record["folder"], "origins.json"))}
    listed = statuses(env=env, root=record["out_root"])
    settings = f"not shipped: {', '.join(record['settings'])}" if record["settings"] else "all settings shipped"
    by = f"{record['by']} ({record['model']})" if record["by"] == "worker@1" else record["by"]
    print(f"{record['text_name']}  built {record['built_at']} under {record['out']} by {by}; {settings}")
    paths = list(built) + [p for p in listed if p not in built]
    width = max(len(p) for p in paths)
    for path in paths:
        status = listed[path][0] if path in listed else "gone"
        source = f"{record['text_name']} {lines_of[path]}" if path in lines_of else "not in the text"
        print(f"{path:{width}}  {status:8}  {source:20}  {_what(env=env, record=record, path=path, node=now.get(path))}")
    found = changes(built=built, now=now, comments=comments)
    print("since the last build: " + ("nothing" if not found else found[0]))
    for line in found[1:]:
        print("                      " + line)
    print("not in the text: mail, history, env values")
    print("\n".join(translated_lines(translated=record["translated"])))
    return 0
