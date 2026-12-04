# cli_fault.py - claude -p 的 result 行：哪個算這一輪的回答（turn_result）、失敗時判斷暫時或永久、計算這輪工具呼叫數。
import json


PERMANENT_TYPES = frozenset((
    "invalid_request_error", "authentication_error", "permission_error",
    "not_found_error", "request_too_large", "billing_error",
))
RETRY_TYPES = frozenset((
    "rate_limit_error", "overloaded_error", "api_error", "timeout_error",
))


def turn_result(ev):
    """ev（stream-json 的一個事件）是不是回應這次送進去那則 prompt 的 result：選回答（cli_print.print_claude）、
    起算收行程的 3 秒（cli_print.run_claude_stream）、live_mail 那條判斷要不要關 stdin（cli_stream）都用這一支。
    result＝is_result。
    跳過 origin.kind＝"task-notification" 的：那是 CLI 為背景任務的通知自己開的一輪，不是這封信的回答。12-02 ops 查明
    （aos-bug-resume-empty-result-20261202）：上一輪留下背景任務被 aos 收掉，下一次 --resume 時 CLI 先送 task_notification、
    再吐一個 num_turns 0、result ""、origin {"kind": "task-notification"} 的 result，然後才處理這次的 prompt；
    活樹各 live.jsonl 裡回應 prompt 的 result，origin 都是 null。
    不另外跳過「num_turns 0 且 result 空字串」：claude -p 的 /compact（slash.py）正常回答就是 num_turns 0、result ""、origin null
    （活樹 live.jsonl 有實例），跳過它會讓 /compact 變成失敗。判斷不看 is_error：錯誤的 result（例 模型不存在、API 錯；
    這次送的 prompt 引起的，origin 不會是 task-notification）照舊算，交給 classify_claude 判斷暫時或永久。"""
    if not is_result(ev):
        return False
    origin = ev.get("origin")
    return not (isinstance(origin, dict) and origin.get("kind") == "task-notification")


def skipped_results(lines):
    """lines 裡被 turn_result 跳過的 result 有幾個（是 result、卻不是這一輪的回答）。"""
    return sum(1 for ev in _events(lines) if is_result(ev) and not turn_result(ev))


def is_result(ev):
    """type 是 "result"，或沒寫 type 卻帶 result 鍵（舊的假 claude）。"""
    return isinstance(ev, dict) and (ev.get("type") == "result" or ("type" not in ev and "result" in ev))


def _events(lines):
    """忽略壞行與非物件；呼叫者傳入的是 stream 的原始 JSON 行。"""
    if isinstance(lines, str):
        lines = lines.splitlines()
    if not isinstance(lines, (list, tuple)):
        return
    for line in lines:
        if isinstance(line, (str, bytes, bytearray)):
            try:
                line = json.loads(line)
            except (ValueError, RecursionError):
                continue
        if isinstance(line, dict):
            yield line


def tool_calls(lines):
    """只數 assistant.message.content 中的 tool_use；壞欄位視為不存在。"""
    count = 0
    for ev in _events(lines):
        message = ev.get("message")
        if ev.get("type") != "assistant" or not isinstance(message, dict):
            continue
        content = message.get("content")
        if isinstance(content, list):
            count += sum(isinstance(block, dict) and block.get("type") == "tool_use"
                         for block in content)
    return count


def classify_claude(out, code, timed_out, lines):
    """依分類表由上往下取第一條；認不出的失敗一律永久，不讀檔或丟例外。"""
    status = out.get("api_error_status") if isinstance(out, dict) else None
    if not isinstance(status, int) or isinstance(status, bool):
        status = None
    rec = {"retry": False, "cause": "unknown", "status": status, "tools": tool_calls(lines)}

    def result(cause, retry=False):
        return dict(rec, cause=cause, retry=retry)

    if timed_out is True:
        return result("turn_timeout")
    if not isinstance(out, dict):
        return result("no_result")
    subtype = out.get("subtype")
    if subtype in ("error_max_turns", "error_max_budget_usd"):
        return result(subtype)
    if status is not None and 400 <= status <= 499 and status not in (408, 409, 429):
        return result("api_%d" % status)
    error_type = out.get("api_error_type")
    if not isinstance(error_type, str):
        error_type = None
    if error_type in PERMANENT_TYPES:
        return result(error_type)
    terminal = out.get("terminal_reason")
    if not isinstance(terminal, str):
        terminal = None
    if terminal in (None, "api_error"):
        if status in (408, 409, 429) or (status is not None and 500 <= status <= 599):
            return result("api_%d" % status, True)
        if error_type in RETRY_TYPES:
            return result(error_type, True)
        if out.get("api_error") == "connection_failed":
            return result("connection_failed", True)
    if any(ev.get("type") == "system" and ev.get("subtype") == "api_retry" for ev in _events(lines)):
        return result("api_retry_exhausted", True)
    if isinstance(subtype, str) and subtype.startswith("error_"):
        return result(subtype)
    return rec
