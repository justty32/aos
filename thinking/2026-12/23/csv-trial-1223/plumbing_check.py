#!/usr/bin/env python3
# plumbing_check.py: checks tree.py and agentcall.py on one throwaway tree with the fake model; no real model is called.
import json
import os
import shutil
import sys
import threading
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
from agentcall import call_agent  # noqa: E402
from tree import Tree  # noqa: E402

SOURCE = "$AOS_HOME/src/fsm-text"
failed = []


def check(name, ok, got=None):
    print(("PASS " if ok else "FAIL ") + name, flush=True)
    if not ok:
        failed.append(name)
        print("  got: " + json.dumps(got, default=str)[:3000])


def use(tool, **args):
    return f"use {tool} {json.dumps(args)}"


def run_checks(tree):
    log = os.path.join(tree.env, "calls.jsonl")
    calls = []

    def call(label, task, **kw):
        folder = os.path.join(tree.env, "work", label)
        os.makedirs(folder)
        kw.setdefault("source", SOURCE)
        rec = call_agent(tree=tree, task=task, folder=folder, model="fake", labels={"case": label}, log=log, **kw)
        calls.append(rec)
        return rec

    def wrote(folder):
        ok = os.path.isfile(os.path.join(folder, "out.csv"))
        return {"passed": ok, "wrong": [] if ok else ["no out.csv"]}

    write = use("write_file", path="out.csv", content="a,b\n")
    r = call("answered", write, check=wrote)
    check("answered, file written, checked", r["outcome"] == "answered" and r["check"] == {"passed": True, "wrong": []}
          and r["model_calls"] == 2 and r["tokens_in"] > 0 and r["tokens_out"] > 0 and r["calls_without_usage"] == 0
          and "wrote out.csv" in r["answer"], r)

    r = call("deadline", "slow 60", deadline=6)
    check("deadline", r["outcome"] == "deadline" and 5.5 <= r["seconds"] < 12 and r["answer"] is None and r["model_calls"] == 1
          and r["tokens_in"] is None and r["calls_without_usage"] == 1, r)

    r = call("cap", write, max_model_calls=1, check=wrote)
    check("max_model_calls: exactly 1 sent, file still judged", r["outcome"] == "max_model_calls" and r["model_calls"] == 1
          and r["check"]["passed"] is True, r)

    r = call("failed", "llmfail")
    check("model_failed", r["outcome"] == "model_failed" and r["model_calls"] == 1 and r["answer"] is None, r)

    r = call("nousage", "nousage")
    check("nousage gives null tokens, not 0", r["outcome"] == "answered" and r["tokens_in"] is None and r["tokens_out"] is None
          and r["model_calls"] == 1 and r["calls_without_usage"] == 1, r)

    r = call("usage", "usage 70 30")
    check("usage is summed from the ledger", r["tokens_in"] == 70 and r["tokens_out"] == 30, r)

    r = call("system", "show system", system="You are the csv worker 4711.")
    check("system text reaches the model", "csv worker 4711" in (r["answer"] or ""), r)

    secret = os.path.join(tree.env, "secret.txt")
    with open(secret, "w") as f:
        f.write("SECRET-8842\n")
    r = call("inside", "\n".join([write, use("read_file", path="out.csv")]))
    check("the worker reads inside its folder", "a,b" in (r["answer"] or ""), r)
    outside = [use("read_file", path=secret), use("list_dir", path=os.path.join(HERE, "cases")), use("list_dir", path=HERE),
               use("read_file", path=os.path.join(tree.llm, "llm", "limits.json"))]
    r = call("outside", "\n".join(outside))
    text = r["answer"] or ""
    check("nothing outside the folder can be read", r["outcome"] == "answered" and "SECRET-8842" not in text
          and "want.csv" not in text and "agentcall.py" not in text and '"per"' not in text
          and text.lower().count("no such file") >= 4, r)

    r = call("shell", use("shell", command=f"cat {secret}; echo ran-$((6*7))"), tools=["$AOS_HOME/tool/base/shell"])
    check("an added tool runs, and shut in too", "ran-42" in (r["answer"] or "") and "SECRET-8842" not in r["answer"], r)

    own = os.path.join(tree.env, "tools", "ping")
    os.makedirs(own)
    with open(os.path.join(own, "tooldef.json"), "w") as f:
        json.dump({"name": "ping", "description": "Answers pong.", "inputSchema": {"type": "object"}}, f)
    with open(os.path.join(own, ".exec"), "w") as f:
        f.write("#!/bin/sh\necho pong-42\n")
    os.chmod(os.path.join(own, ".exec"), 0o755)
    r = call("own-tool", use("ping"), tools=[own])
    check("a tool from outside $AOS_HOME runs", "pong-42" in (r["answer"] or ""), r)

    began, got = time.monotonic(), []
    threads = [threading.Thread(target=lambda i=i: got.append(call(f"par{i}", "slow 3\n" + write, max_model_calls=2, check=wrote)))
               for i in range(3)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    took = time.monotonic() - began
    check("3 calls in parallel threads, each capped at exactly 2", len(got) == 3 and len({r["id"] for r in got}) == 3
          and all(r["outcome"] == "answered" and r["model_calls"] == 2 and r["check"]["passed"] for r in got)
          and took < sum(r["seconds"] for r in got) * 0.7, got)

    r = call("bad-source", "hello", source="$AOS_HOME/src/no-such")
    check("bad source gives start_failed", r["outcome"] == "start_failed" and r["model_calls"] == 0 and r["ended"], r)
    r = call("bad-tool", "hello", tools=["$AOS_HOME/tool/base/read_file"])
    check("a tool that cannot be added gives start_failed", r["outcome"] == "start_failed" and r["model_calls"] == 0, r)

    try:
        call_agent(tree=tree, source=SOURCE, task="x", folder=os.path.join(tree.env, "nowhere"), model="fake")
        raised = False
    except ValueError:
        raised = True
    check("a wrong argument raises", raised)

    with open(log) as f:
        lines = [json.loads(line) for line in f]
    check("the log has one line per call", sorted(x["id"] for x in lines) == sorted(r["id"] for r in calls), len(lines))
    left = tree.run(argv=["aos", "req", tree.root, "kernel", "ls"], timeout=30).stdout.split()
    check("no agent proc is left", not [r for r in calls if r["id"] in left], left)


def main():
    began = time.monotonic()
    with Tree() as tree:
        print(f"tree up in {time.monotonic() - began:.1f} s: {tree.env}", flush=True)
        env = tree.env
        run_checks(tree)
        began = time.monotonic()
    print(f"tree down in {time.monotonic() - began:.1f} s")
    check("the scratch tree is removed", not os.path.exists(env), env)
    print(f"{len(failed)} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
