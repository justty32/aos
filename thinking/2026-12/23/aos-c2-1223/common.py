# common.py: the places (this folder, the repo, the state outside it), small file helpers and the record of the last build.
import json
import os
import sys

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.realpath(os.path.join(HERE, "..", "..", "..", ".."))
LINE = "aos-c2-1223"
SCRATCH = os.path.join(os.path.expanduser("~"), "aos", "scratch", LINE)
RESULTS = os.path.join(SCRATCH, "results")
CALLS = os.path.join(RESULTS, "calls.jsonl")
CURRENT = os.path.join(RESULTS, "current.json")


class Refused(Exception):
    """The job cannot start; the message says what is missing (exit 3)."""


class Failed(Exception):
    """The job started and did not work (exit 1)."""


class BadUse(Exception):
    """The command was used wrongly (exit 2)."""


def read_text(*, path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write_text(*, path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(path + ".tmp", path)


def write_json(*, path, value):
    write_text(path=path, text=json.dumps(value, ensure_ascii=False, indent=1) + "\n")


def read_json(*, path):
    return json.loads(read_text(path=path))


def load_current():
    """-> the record of the last build, or raises BadUse when there is none."""
    if not os.path.exists(CURRENT):
        raise BadUse("nothing is built: run ./tree build TEXT first")
    return read_json(path=CURRENT)


def new_run():
    """-> (run id, its new folder) under RESULTS."""
    os.makedirs(RESULTS, exist_ok=True)
    n = max([int(x) for x in os.listdir(RESULTS) if x.isdigit()], default=0) + 1
    folder = os.path.join(RESULTS, str(n))
    os.mkdir(folder)
    return str(n), folder
