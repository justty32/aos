"""fsguard：read_file、list_dir、write_file 三支共用的部分——限時跑（FUSE 掛載、特殊檔卡住時不陪它等）、錯誤、檔案種類的名字、找不到時指給模型最近一個在的夾。

限時：真正碰檔案系統的事放在另一條執行緒做，主執行緒最多等 LIMIT 秒；等不到就印一行 TimedOut、直接 os._exit(1)
（卡在核心裡的那條執行緒收不回來，不等它）。agent 自己對工具還有一道 300 秒（agentbase.TOOL_TIMEOUT），這道比它短得多。
錯誤一律丟 Fail(代號, 原因)，由 run() 交給 toolio.die 印「<工具>: error: <代號> <原因>」、退 1；原因要讓模型看得懂下一步。"""
import errno
import os
import stat
import sys
import threading

from aos_tool import toolio

LIMIT = 15      # 秒：一次叫工具碰檔案系統最多等這麼久


class Fail(Exception):
    def __init__(self, code, reason):
        super().__init__(reason)
        self.code, self.reason = code, reason


def run(name, here, work, *, exact=False):
    """工具的 .exec 叫這裡：讀參數（照 here/tooldef.json 驗），在限時裡跑 work(args) 拿到要印的字，印出來（exact 時原樣印，不補換行）。"""
    toolio.start(name)
    args = toolio.arguments(here)
    box = {}

    def body():
        try:
            box["out"] = work(args)
        except Fail as e:
            box["fail"] = e
        except OSError as e:
            box["fail"] = os_fail(e, args.get("path", "."))
        except BaseException as e:      # 不該發生的：照 toolio 的 Crashed 印
            box["crash"] = e

    t = threading.Thread(target=body, daemon=True)
    t.start()
    t.join(LIMIT)
    if t.is_alive():
        print(toolio.error_line("TimedOut", "gave up after %d s: the file system did not answer for %s "
                                "(a hung mount, or a special file?); try another path" % (LIMIT, args.get("path", "."))),
              flush=True)
        os._exit(1)
    if "fail" in box:
        toolio.die(box["fail"].code, box["fail"].reason)
    if "crash" in box:
        e = box["crash"]
        sys.excepthook(type(e), e, e.__traceback__)
        sys.exit(1)
    out = box.get("out", "")
    sys.stdout.write(out if exact or out.endswith("\n") or not out else out + "\n")
    sys.stdout.flush()


def os_fail(e, path):
    """一個沒料到的 OSError 換成看得懂的錯誤行。"""
    if e.errno in (errno.EACCES, errno.EPERM):
        return Fail("NoPermission", "%s: permission denied" % path)
    if e.errno == errno.ELOOP:
        return Fail("LinkLoop", "%s: too many links (a link loop?)" % path)
    if e.errno == errno.ENAMETOOLONG:
        return Fail("PathBad", "%s: the name is too long" % path)
    if e.errno == errno.EROFS:
        return Fail("ReadOnly", "%s: that file system is read-only" % path)
    if e.errno == errno.ENOSPC:
        return Fail("DiskFull", "%s: no space left on the disk" % path)
    return Fail("OSError", "%s: %s" % (path, e.strerror or e))


def kind(mode):
    """st_mode → 給模型看的種類名。"""
    for test, name in ((stat.S_ISREG, "file"), (stat.S_ISDIR, "folder"), (stat.S_ISLNK, "link"),
                       (stat.S_ISFIFO, "fifo"), (stat.S_ISSOCK, "socket"), (stat.S_ISCHR, "device"),
                       (stat.S_ISBLK, "device")):
        if test(mode):
            return name
    return "other"


def missing(path, tool="list_dir"):
    """path 不在：找它上面最近一個在的夾，告訴模型去列那個夾。"""
    p = path.rstrip("/") or "/"
    up = os.path.dirname(p)
    while up and not os.path.isdir(up):
        if up == os.path.dirname(up):
            break
        up = os.path.dirname(up)
    up = up or "."
    return Fail("FileMissing", '%s: no such file or folder; %s with "path": "%s" shows what is in the nearest folder '
                "above it that is there" % (path, tool, up))


def check_path(path):
    if path == "":
        raise Fail("ArgumentsBad", 'path is empty (give a file path; "." is the cwd)')
    if "\0" in path:
        raise Fail("ArgumentsBad", "path has a NUL character")
