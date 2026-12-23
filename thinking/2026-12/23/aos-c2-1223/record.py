# record.py: writes one line of calls.jsonl, the record every translator call leaves; an unchanged copy of aos-c1-1223/record.py (commit db4838dbf) below this line.
import datetime
import hashlib
import json
import os

OUTCOMES = ("done", "refused", "failed", "stopped")
SPENT = ("model_calls", "tokens_in", "tokens_out", "usd", "seconds", "asks")
KEYS = ("id", "parent", "by", "at", "input", "output", "outcome", "assumed", "refused", "touched", "spent", "origins", "gaps")


def now():
    """The time for `at`: take it when the call starts."""
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def named(name, data):
    """'job.md#a1b2c3d4': a name and the first 8 hex digits of the sha256 of its bytes."""
    if isinstance(data, str):
        data = data.encode()
    return f"{name}#{hashlib.sha256(data).hexdigest()[:8]}"


def row(*, id, by, at, outcome, parent=None, input=(), output=(), assumed=(), refused=None, touched=(), spent=None,
        origins=(), gaps=(), **extra):
    """-> one checked record. assumed, touched: None = unknown, () = none. A `spent` name not given is null (unknown), never 0."""
    if outcome not in OUTCOMES:
        raise ValueError(f"outcome {outcome!r} is not one of {', '.join(OUTCOMES)}")
    if (outcome == "refused") != bool(refused):
        raise ValueError("`refused` says what is missing exactly when the outcome is refused")
    if not isinstance(id, str) or not id or not isinstance(by, str) or not by:
        raise ValueError("id and by are non-empty strings")
    if parent is not None and not isinstance(parent, str):
        raise ValueError("parent is the id of another row, or None")
    unknown = set(spent or {}) - set(SPENT)
    if unknown:
        raise ValueError(f"spent has no {sorted(unknown)}; put other readings in a key of their own")
    for o in origins:
        if set(o) != {"thing", "text", "lines"}:
            raise ValueError(f"an origin has thing, text and lines, got {o!r}")

    def many(x):
        return None if x is None else list(x)

    return {"id": id, "parent": parent, "by": by, "at": at, "input": list(input), "output": list(output), "outcome": outcome,
            "assumed": many(assumed), "refused": refused, "touched": many(touched),
            "spent": {k: (spent or {}).get(k) for k in SPENT}, "origins": list(origins), "gaps": list(gaps), **extra}


def append(path, record):
    """Add the record as one line, in one write: lines of callers writing at the same time do not mix."""
    data = (json.dumps(record, ensure_ascii=False) + "\n").encode()
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    try:
        if os.write(fd, data) != len(data):
            raise OSError(f"{path}: the line was cut short; the disk may be full")
    finally:
        os.close(fd)


def read(path):
    """-> the records, in file order."""
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]
