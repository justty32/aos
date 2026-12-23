# _words.py: says a decider's meaning in whichever word set it was offered.
import json

OTHER = {"go": "pass", "stop": "refuse", "yes": "pass", "no": "refuse", "new": "pass", "old": "refuse",
         "wait": "wait", "ask": "wait"}


def many(n, one, more):
    return f"{n} {one if n == 1 else more}"


def reply(data, meaning, why, zh=None):
    """zh: the same reason for the user, sent with a `new` when the user reads Chinese."""
    got = {"answer": meaning if meaning in data["answers"] else OTHER[meaning], "why": why}
    if zh and meaning == "new" and data.get("language") == "zh":
        got["why_user"] = zh
    print(json.dumps(got))
