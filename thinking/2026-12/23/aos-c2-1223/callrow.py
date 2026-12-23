# callrow.py: the only user of record.py's writer: one row of calls.jsonl per call, in the format of aos-c1-1223/record-format.md.
import os
import sys

sys.dont_write_bytecode = True
import record  # noqa: E402


def now():
    return record.now()


def write_row(*, path, id, parent, by, at, input, output, outcome, assumed, refused, touched, spent, origins, gaps, extra):
    """Append one row to path -> the row. input, output: [(name, text or bytes)]. origins: [{"thing", "lines"}], lines of
    the first input. refused: None or a list of what is missing. extra: our further keys (job, model, exam, unused,
    claim_from, at_least, outside)."""
    named = [record.named(name, data) for name, data in input]
    row = record.row(id=id, parent=parent, by=by, at=at, outcome=outcome, input=named,
                     output=[record.named(name, data) for name, data in output], assumed=assumed,
                     refused="; ".join(refused) if refused else None, touched=touched, spent=spent,
                     origins=[{"thing": o["thing"], "text": named[0], "lines": o["lines"]} for o in origins], gaps=gaps,
                     **extra)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    record.append(path, row)
    return row


def rows(*, path):
    return record.read(path) if os.path.exists(path) else []
