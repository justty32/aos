"""mail：mail_send、mail_ls、mail_show 三支薄殼共用的部分——把工具的參數 JSON 轉成 `$AOS_AGENT_SELF agent mail send|ls|show …`（mail 0.2.2 第7、8條），回覆原樣印出、返回碼原樣交回。

自己是哪隻 agent 靠 env 的 AOS_AGENT_SELF（agent・執行中的本體第17條：agent 叫工具時會給）；沒有就不叫。
寄件人一律是信箱的主人（mail 第1條），所以這幾支不收「寄件人」。標題放進 -j 的 JSON（argv 不能帶空白，基礎通用規範・呼叫第7條）。"""
import json
import os
import sys

from aostool import call, toolio


def argv_of(op, a):
    """參數 JSON → mail 子指令的 argv 與 stdin。"""
    if op == "send":
        to = a.get("to")
        if to is not None and (not to.startswith("/") or any(ch.isspace() for ch in to)):
            toolio.die("ArgumentsBad", "to must be an absolute path without white space (the root of an agent)")
        if to is None and "re" not in a:
            toolio.die("ArgumentsBad", "give to (the root of an agent) or re (the number of a letter you got)")
        argv = ["send", "--status", a["status"]] + (["--to", to] if to else []) + \
            (["--re", str(a["re"])] if "re" in a else []) + (["--keep"] if a.get("keep") else []) + ["-j"]
        body = {"title": a["title"]}
        if a.get("text"):
            body["text"] = a["text"]
        return argv, json.dumps(body, ensure_ascii=False).encode()
    if op == "ls":
        return ["ls"] + (["-a"] if a.get("all") else []) + (["-n", str(a["n"])] if "n" in a else []) + \
            (["--new"] if a.get("new") else []), b""
    return ["show"] + (["--keep"] if a.get("keep") else []) + [str(a["n"])], b""


def main(op, here):
    """mail_<op> 的 .exec 叫這裡；here＝工具自己的夾。"""
    toolio.start("mail_" + op)
    a = toolio.arguments(here)
    argv, data = argv_of(op, a)
    me = os.environ.get("AOS_AGENT_SELF", "")
    if not me.startswith("/"):
        toolio.die("SelfMissing", "AOS_AGENT_SELF is not set (an agent sets it when it runs its tools)")
    try:
        rc, out = call.call(me, ["agent", "mail"] + argv, data)
    except call.NotRunning as e:
        toolio.die("AgentDown", "the agent %s is not running: %s" % (me, e))
    except OSError as e:
        toolio.die("CallFailed", "calling %s: %s" % (me, getattr(e, "strerror", None) or e))
    if op == "ls" and rc == 0 and not out.strip():
        out = b"[no letters]\n"                   # 信箱空的時候 mail ls 什麼都不印；給模型一句，免得它以為沒跑
    sys.stdout.buffer.write(out)
    sys.stdout.flush()
    sys.exit(rc)
