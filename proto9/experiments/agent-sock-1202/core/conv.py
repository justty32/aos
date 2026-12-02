"""The conversation in memory: kept records {"turn", "at", "msg"} (msg in OpenAI shape) and the turn in progress.
Only ended turns are kept (and saved); the turn in progress is in `cur` until it ends."""
import json

from core.text import jline, now


class Conv:
    def __init__(self, on_change=None):
        self.records = []            # kept turns
        self.cur = []                # records of the turn in progress
        self.count = 0               # kept turns so far (failed ones too)
        self.on_change = on_change   # on_change(who): the conversation was changed other than by a turn

    # ---- for parts
    def turns(self):
        """The kept turns: [{"turn": id, "records": [...]}] in order."""
        out = []
        for r in self.records:
            if not out or out[-1]["turn"] != r["turn"]:
                out.append({"turn": r["turn"], "records": []})
            out[-1]["records"].append(r)
        return out

    def messages(self, system=None):
        """What the model gets: the system prompt (when given), every kept message, then the turn in progress."""
        head = [{"role": "system", "content": system}] if system is not None else []
        return head + [r["msg"] for r in self.records + self.cur]

    def replace(self, start, end, new, who):
        """Put new records (each {"turn", "at", "msg"}, or a bare msg dict) in place of records[start:end].
        Only between turns (see agent.loop.exclusive). who: names the changer in the conv_changed event."""
        if self.cur:
            raise RuntimeError("a turn is in progress; change the conversation only between turns")
        fixed = []
        for r in new:
            if "msg" not in r:
                r = {"turn": self.records[start]["turn"] if start < len(self.records) else 0, "at": now(), "msg": r}
            if not isinstance(r.get("msg"), dict) or not isinstance(r.get("turn"), int):
                raise ValueError("a record is {\"turn\": int, \"at\": str, \"msg\": {...}}")
            fixed.append(r)
        self.records[start:end] = fixed
        self.count = len({r["turn"] for r in self.records})
        self._changed(who)

    def size(self):
        """{"turns", "messages", "bytes"}: bytes = the kept records as JSON lines (what a save writes)."""
        return {"turns": self.count, "messages": len(self.records),
                "bytes": sum(len(jline(r)) for r in self.records)}

    # ---- for core
    def take(self, records, count, who=None):
        """Replace everything with read records (a load)."""
        self.records, self.count = records, count
        if who:
            self._changed(who)

    def record(self, tid, msg):
        self.cur.append({"turn": tid, "at": now(), "msg": msg})

    def keep(self, note=None):
        """Move the turn in progress into the conversation. A failed turn keeps what it did: tool calls that got
        no result get one saying so (the endpoint requires it), then a note says why the turn ended."""
        if not self.cur:
            return False
        tid = self.cur[0]["turn"]
        if note is not None:
            # Tool results are recorded in call order right after their assistant message, so the calls after
            # the first `answered` ones got none (matched by position: two calls may carry the same id).
            i = next((i for i in range(len(self.cur) - 1, -1, -1) if self.cur[i]["msg"].get("role") == "assistant"),
                     None)
            if i is not None:
                answered = sum(1 for r in self.cur[i + 1:] if r["msg"].get("role") == "tool")
                for c in (self.cur[i]["msg"].get("tool_calls") or [])[answered:]:
                    self.record(tid, {"role": "tool", "tool_call_id": c["id"],
                                      "content": "error: no result: the turn ended before this call "
                                                 "finished (it may have started)"})
            self.record(tid, {"role": "assistant", "content": note})
        self.records.extend(self.cur)
        self.cur = []
        self.count += 1
        return True

    def answer_of(self, tid):
        """The last assistant text of kept turn tid, or None (for looking up ended turns)."""
        for r in reversed(self.records):
            if r["turn"] == tid and r["msg"].get("role") == "assistant" and r["msg"].get("content"):
                c = r["msg"]["content"]
                return c if isinstance(c, str) else json.dumps(c, ensure_ascii=False)
        return None

    def _changed(self, who):
        if self.on_change:
            self.on_change(who)
