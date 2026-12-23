#!/usr/bin/env python3
# check_calls.py: on one throwaway tree with the fake model, checks agentcall's calls cap and the record's ledger fields.
import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent / "csv-trial-1223"))      # after HERE, so this folder's agentcall wins
import agentcall  # noqa: E402
from tree import Tree  # noqa: E402

failed = []


def check(name, ok, got):
    print(("PASS " if ok else "FAIL ") + name, flush=True)
    if not ok:
        failed.append(name)
        print("  got: " + json.dumps(got, default=str)[:2000])


write = "use write_file " + json.dumps({"path": "out.csv", "content": "a,b\\n"})
with Tree(line="csv-decider-1223") as tree:
    def call(label, task, **kw):
        folder = os.path.join(tree.env, "work", label)
        os.makedirs(folder)
        return agentcall.call_agent(tree=tree, source="$AOS_HOME/src/fsm-text", task=task, folder=folder, model="fake",
                                    **kw)

    two = call("two", write, max_model_calls=2, parent="a-run", check_version="abc")
    check("capped at 2: exactly 2 calls", two["outcome"] == "answered" and two["model_calls"] == 2, two)
    one = call("one", write, max_model_calls=1)
    check("capped at 1: exactly 1 call", one["outcome"] == "max_model_calls" and one["model_calls"] == 1, one)
    check("this tree's kernel lets no extra call through", tree.spare_calls == 0, tree.spare_calls)
    check("parent, limits, source_version, check_version are filled",
          two["parent"] == "a-run" and two["limits"] == {"deadline": 120, "max_model_calls": 2}
          and len(two["source_version"] or "") == 16 and two["source_version"] == one["source_version"]
          and two["check_version"] == "abc", two)
    check("cache fields are null when no row has them", two["cache_read"] is None and two["cache_write"] is None, two)
    cached = call("cached", "usage 70 30 cache_read=9 cache_write=4")
    check("cache fields are the ledger's sums", (cached["cache_read"], cached["cache_write"]) == (9, 4), cached)
print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
