"""mail：mail_send、mail_ls、mail_show 三支薄殼共用的部分——把工具的參數 JSON 轉成 `$AOS_AGENT_SELF agent mail send|ls|show …`（mail 第7、8條；0.5.0 起 send 帶 topic、ls 依 topic 篩），回覆原樣印出、返回碼原樣交回。

回信兩種（12-10 使用者第 360 段：修 mail_send 帶不了「收件人＋回哪一封」）：re＝信箱裡還在的那封的號碼（--re，可再加 to 改寄別處）；
那封讀完不在了，照 mail 第7條的退路：to＋re_id（那封的 "id"，mail_show 印的 id: 那行），"re" 放進 -j 的 JSON。--re 因為信不在而失敗時，多印一行告訴模型改用這個。

自己是哪隻 agent 靠 env 的 AOS_AGENT_SELF（agent・執行中的本體第17條：agent 叫工具時會給）；沒有就不叫。
寄件人一律是信箱的主人（mail 第1條），所以這幾支不收「寄件人」。標題放進 -j 的 JSON（第十七輪以前 argv 不能帶空白；請求規範第3條a 起可以帶，這裡照舊走 -j）。"""
import json
import os
import shutil
import subprocess
import sys

from aos_tool import toolio


def argv_of(op, a):
    """參數 JSON → mail 子指令的 argv 與 stdin。"""
    if op == "send":
        to = a.get("to")
        if to is not None and not to.startswith("/"):
            toolio.die("ArgumentsBad", "to must be an absolute path (the root of an agent)")
        if "re" in a and "re_id" in a:
            toolio.die("ArgumentsBad", "give re (a letter still in your mailbox) or re_id (one that is gone), not both")
        if "re_id" in a and to is None:
            toolio.die("ArgumentsBad", 're_id needs to as well: the root of the agent you answer (the "from:" line '
                       "mail_show printed)")
        if to is None and "re" not in a:
            toolio.die("ArgumentsBad", "give to (the root of an agent) or re (the number of a letter you got)")
        argv = ["send"] + (["--to", to] if to else []) + \
            (["--re", str(a["re"])] if "re" in a else []) + (["--keep"] if a.get("keep") else []) + ["-j"]
        body = dict(a.get("extra") or {})     # any other keys of the letter; send itself refuses id, from, at
        if "re_id" in a and "re" in body:
            toolio.die("ArgumentsBad", 'extra has "re" as well as re_id')
        body["title"] = a["title"]
        if "re_id" in a:                  # mail 第7條的退路：那封讀完不在了，--to 寄、"re" 放進 -j 的 JSON
            body["re"] = a["re_id"]
        if a.get("text"):
            body["text"] = a["text"]
        if "topic" in a:                  # mail 第2、7條：哪一件事；用 re 回信不給的，信箱沿用那封的
            body["topic"] = a["topic"]
        return argv, json.dumps(body, ensure_ascii=False).encode()
    if op == "ls":
        return ["ls"] + (["-a"] if a.get("all") else []) + (["-n", str(a["n"])] if "n" in a else []) + \
            (["--new"] if a.get("new") else []) + (["--topic", a["topic"]] if "topic" in a else []), b""
    return ["show"] + (["--keep"] if a.get("keep") else []) + [str(a["n"])], b""


def _aos():
    """The aos command: $AOS_HOME/bin/aos when it is executable, else aos on PATH, else None."""
    home = os.environ.get("AOS_HOME", "")
    if home:
        p = os.path.join(home, "bin", "aos")
        if os.path.isfile(p) and os.access(p, os.X_OK):
            return p
    return shutil.which("aos")


def main(op, here):
    """mail_<op> 的 .exec 叫這裡；here＝工具自己的夾。"""
    toolio.start("mail_" + op)
    a = toolio.arguments(here)
    argv, data = argv_of(op, a)
    me = os.environ.get("AOS_AGENT_SELF", "")
    if not me.startswith("/"):
        toolio.die("SelfMissing", "AOS_AGENT_SELF is not set (an agent sets it when it runs its tools)")
    aos = _aos()
    if aos is None:
        toolio.die("AosMissing", "no aos: neither $AOS_HOME/bin/aos nor aos on PATH")
    try:
        p = subprocess.run([aos, "req", me, "agent", "mail"] + argv, input=data, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, timeout=120)
    except subprocess.TimeoutExpired:
        toolio.die("CallFailed", "timed out after 120 s")
    except OSError as e:
        toolio.die("CallFailed", "calling %s: %s" % (me, getattr(e, "strerror", None) or e))
    rc, out = p.returncode, p.stdout
    if rc in (126, 127):                       # aos itself could not reach the agent: its stderr line starts with "aos: "
        for line in p.stderr.decode("utf-8", "replace").splitlines():
            if line.startswith("aos: "):
                toolio.die("AgentDown", line[5:])
    if op == "send" and rc != 0 and "re" in a and b"no received letter" in out:
        out = out.rstrip(b"\n") + (b'\nmail_send: a letter read without keep is gone: to answer it, give "to" (its "from:" '
                                   b'line) and "re_id" (its "id:" line), as mail_show printed them, instead of "re"\n')
    if op == "ls" and rc == 0 and not out.strip():
        out = b"[no letters]\n"                   # 信箱空的時候 mail ls 什麼都不印；給模型一句，免得它以為沒跑
    sys.stdout.buffer.write(out + p.stderr)
    sys.stdout.flush()
    sys.exit(rc)
