"""toolio：這包工具共用的開頭——讀 stdin 的參數 JSON、照自己的 tooldef.json 驗、印錯誤行（從 proto8 py/aos/tool_io.py 刪減來的，只留這幾樣）。

跟 proto8 不同的地方：
- 參數只走 stdin（tooldef 0.2.0 第2條），沒有旗標映射、--help。
- 錯誤行只印 stdout（tooldef 第2條：stdout 是給模型看的結果；洞 181 使用者 12-09 定甲：agent 叫工具時只把 stdout 給模型，stderr 不給）。
  沒接住的例外也印一行錯誤到 stdout（start 裝的 excepthook），traceback 照舊去 stderr。
- 相對路徑照 cwd 算（agent 叫工具時 cwd 是 agent 的，agent・執行中的本體第28條），不再有 $AOS_WS。
"""
import json
import os
import signal
import sys

NAME = "tool"
_TYPES = {"string": str, "boolean": bool, "array": list, "object": dict, "null": type(None)}


def start(name):
    """記名字、接 Ctrl-C（退 130）與讀的人先關 stdout（照 Unix 預設退 141），不吐 traceback。"""
    global NAME
    NAME = name
    signal.signal(signal.SIGINT, lambda signum, frame: sys.exit(130))
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    sys.excepthook = _crashed


def _crashed(kind, value, tb):
    """沒接住的例外：stdout 印一行錯誤（模型只看得到 stdout，洞 181），traceback 照舊給 stderr，退 1。"""
    try:
        print(error_line("Crashed", "%s: %s" % (kind.__name__, value)), flush=True)
    except Exception:
        pass
    sys.__excepthook__(kind, value, tb)


def error_line(code, reason):
    return "%s: error: %s %s" % (NAME, code, str(reason).replace("\n", " "))


def die(code, reason):
    """印錯誤行「<名>: error: <代號> <原因>」到 stdout、退 1。"""
    print(error_line(code, reason), flush=True)
    sys.exit(1)


def _matches(value, t):
    if t == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if t == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return isinstance(value, _TYPES.get(t, object))


def arguments(here):
    """stdin 的 JSON 物件（空的當 {}），照 here/tooldef.json 的 inputSchema 驗最上層：不認得的鍵、缺必填、型別、enum。
    agent 叫之前已經照 inputSchema 驗過（agent・執行中的本體第17條）；這裡是給直接叫的人。"""
    try:
        with open(os.path.join(here, "tooldef.json"), encoding="utf-8") as f:
            schema = json.load(f)["inputSchema"]
    except (OSError, ValueError, KeyError) as e:
        die("ToolBad", "cannot read my own tooldef.json: %s" % e)
    try:
        raw = "" if sys.stdin is None or sys.stdin.isatty() else sys.stdin.read()
        args = json.loads(raw) if raw.strip() else {}
    except ValueError:
        die("ArgumentsBad", "stdin is not JSON")
    if not isinstance(args, dict):
        die("ArgumentsBad", "the arguments must be a JSON object")
    props = schema.get("properties", {})
    extra = sorted(k for k in args if k not in props)
    if extra:
        die("ArgumentsBad", "unknown key %s (known: %s)" % (", ".join(extra), ", ".join(props) or "none"))
    for k in schema.get("required", []):
        if k not in args:
            die("ArgumentsBad", "missing %s (required)" % k)
    for k, v in args.items():
        p = props[k]
        if "type" in p and not _matches(v, p["type"]):
            die("ArgumentsBad", "%s must be %s" % (k, "an " + p["type"] if p["type"][0] in "aeiou" else "a " + p["type"]))
        if "enum" in p and v not in p["enum"]:
            die("ArgumentsBad", "%s must be one of %s" % (k, ", ".join(map(str, p["enum"]))))
        if "minimum" in p and v < p["minimum"]:
            die("ArgumentsBad", "%s must be at least %s" % (k, p["minimum"]))
    return args
