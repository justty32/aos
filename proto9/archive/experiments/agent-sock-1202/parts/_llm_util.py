"""Shared by parts/llm.py: the setting names, what each is, and how a text value becomes the value."""
import json
import math

CORE = ("model", "llm_url")
KEY = "api_key"
FLOAT, INT, STR, BOOL, STOP = "number", "integer", "string", "true|false", "string or JSON list of strings"
OWN = {"llm_timeout": (FLOAT, (0, None), "seconds one model call may take in total"),
       "context_window": (INT, (1, None), "tokens the model's context holds (for context; unknown if unset)")}
EXTRA = {"temperature": (FLOAT, (0, 2), "sampling temperature, sent to the endpoint"),
         "top_p": (FLOAT, (0, 1), "nucleus sampling, sent to the endpoint"),
         "max_tokens": (INT, (1, None), "longest answer in tokens, sent to the endpoint"),
         "max_completion_tokens": (INT, (1, None), "longest answer in tokens (newer name), sent to the endpoint"),
         "presence_penalty": (FLOAT, (-2, 2), "sent to the endpoint"),
         "frequency_penalty": (FLOAT, (-2, 2), "sent to the endpoint"),
         "seed": (INT, (None, None), "sent to the endpoint"),
         "stop": (STOP, None, "stop sequences, sent to the endpoint"),
         "reasoning_effort": (STR, None, "e.g. low, medium, high; sent to the endpoint"),
         "parallel_tool_calls": (BOOL, None, "sent to the endpoint")}
ABOUT_CORE = {"model": "the model's name", "llm_url": "the endpoint's base URL",
              KEY: "the API key: can be set (api_key=- reads it from stdin), never shown; sent only to the llm_url "
                   "in effect when it was given (llm_url from a save or --def: only if it is OPENAI_BASE_URL)"}
NAMES = CORE + (KEY,) + tuple(OWN) + tuple(EXTRA)
ABOUT = {
    "ls": "ls [-l] [--json]  the settings, one per line: NAME<TAB>VALUE<TAB>LAYER (-l: and what it is);\n"
          "                  llm alone is llm ls (llm -l, llm --json too)",
    "set": "set KEY=VALUE...  change settings now (all or none); the next call to the model uses them.\n"
           "                  keys: " + ", ".join(NAMES[:7]) + ",\n"
           "                  " + ", ".join(NAMES[7:11]) + ",\n"
           "                  " + ", ".join(NAMES[11:]),
    "rm": "rm KEY...         drop what was changed (a saved llm_timeout, context_window or extra field too)",
    "reset": "reset             drop every change of model, llm_url, api_key and the fields above"}


def parse(name, raw):
    """KEY's text value -> the value; ValueError says what is wanted."""
    kind, rng, _ = OWN.get(name) or EXTRA[name]
    want = "%s must be a %s" % (name, kind)
    if kind == BOOL:
        if raw not in ("true", "false"):
            raise ValueError(want + " (got %r)" % raw)
        return raw == "true"
    if kind == STOP and raw.startswith("["):
        try:
            v = json.loads(raw)
        except ValueError:
            v = None
        if not (isinstance(v, list) and v and all(isinstance(x, str) and x for x in v)):
            raise ValueError(want)
        return v
    if kind in (STR, STOP):
        if not raw:
            raise ValueError(want)
        return raw
    try:
        v = int(raw) if kind == INT else float(raw)
    except ValueError:
        raise ValueError(want + " (got %r)" % raw)
    lo, hi = rng
    strict = name == "llm_timeout"                       # seconds > 0
    if not math.isfinite(v) or lo is not None and (v <= lo if strict else v < lo) or hi is not None and v > hi:
        raise ValueError("%s %s (got %s)" % (want, "> %g" % lo if strict else ">= %g" % lo if hi is None
                                             else "from %g to %g" % (lo, hi), raw))
    return v


def show(v):
    if v is None:
        return "-"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    if isinstance(v, str) and v.isprintable():
        return v
    return json.dumps(v, ensure_ascii=False)
