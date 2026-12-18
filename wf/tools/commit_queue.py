#!/usr/bin/env python3
"""commit_queue — 多條線共用一個工作樹時的 commit 排隊：申請者自己拿鎖當場做，在 repo 外的快取樹組 commit（HEAD＋這次的檔＋共用索引檔操作；12-14 晚起不再跑生成器，只提交給的檔），CAS 推進 main，再補回共用 index 與工作樹。

  commit-request submit --line L [--files F…] [--rm F…] --msg-file M [--op JSON]… [--ops-file J]
                        [--dry-run] [--keep-claim] [--wait S] [--repo R] [--cache C]
  commit-request claim   --line L F…            開工時宣告「這些檔我在改」；被別條線 claim 著就失敗
  commit-request release --line L (F…|--all)    放掉自己的 claim；--force F… 不分是誰（頂層用）
  commit-request claims                         列出所有 claim
  commit-request doctor [--repair]              鎖、未完成的日誌、claim、共用 index 裡 staged 的、三份共用檔在工作樹的差異；--repair 照日誌補完

共用索引檔不收整檔，只收操作（--op 給 JSON，可重複；--ops-file 給 JSON 陣列）：
  {"op": "day_upsert", "date": "2026-11-14", "name": "x", "link": "x.md", "summary": "…"}   日索引表，以連結 link 認列，有就換、沒有加表尾；那天還沒有日索引就用範本開一份
  {"op": "month_bump", "date": "2026-11-14", "segment": "…"}   月索引那天的列：摘要（以；切段）沒有完全相同的這段才「份數加一、尾加；segment」；沒有那天的列就照日期插入
  {"op": "month_set", "date": "2026-11-14", "count": 10}   月索引那天的列：份數直接設成 count（非負整數；份數＝那天日索引的列數），摘要不動；已經是這個數就什麼都不改；沒有那天的列＝套不上
  {"op": "progress_upsert", "key": "short-name", "category": "doing-eca", "entry": {"title": "…", "status": "open", "what": "…", "see": ["[x](x.md)"]}}
      wf/progress.json 是骨架：categories 每鍵用 {"$ref": "progress/<類>.json"} 指到分類檔（wf/progress/，檔內 _title 是中文類名、open 是條目）。
      upsert 先照骨架的 $ref 找到存這一鍵的分類檔，把那一鍵整條換掉；鍵跨所有分類檔唯一。
      新鍵一定要給 category（骨架 categories 的鍵，例如 doing-eca、user-decide、chores、paused、later、frozen）；少了或不認得就 FAILED，錯誤訊息列出全部類名。
      舊鍵可省 category；給了且跟原來不同＝搬家（原檔刪、新檔加）。新增一個類：把新的分類檔（wf/progress/<類>.json，{_title, open}）與只多一筆 {"$ref": "progress/<類>.json"} 的骨架用 --files 整檔交（窄口，見 commit_queue_gate）；op 做不到。
      key 小寫英數與 -；title、status、what 必填，status 是 open｜等使用者｜暫停｜凍結；flow、next、see、since 可省（since 省了就沿用舊的，新條用今天）
      what、next 也可以寫成 {"$ref": "x.md"}：大段內文放 md，路徑照 $ref 慣例從「分類檔所在夾」（wf/progress/）算；只查形狀，不查檔在不在
      what、next 也可以寫成字串陣列（大段用陣列，一句一個元素）：非空陣列，每個元素是非空、不含換行的字串
  {"op": "progress_delete", "key": "short-name"}                 照骨架找到那一鍵所在的分類檔、刪掉（沒有這鍵只警告）
  {"op": "progress_desc_set", "text": "…"}                       骨架 wf/progress.json 頂層的 _description 整段換成 text（非空字串，或同 what／next 的字串陣列；一樣就什麼都不改）
  progress 的分類檔（wf/progress/*.json）與骨架一樣不收整檔，只收 op，唯一例外是上面新增分類的窄口（既有分類檔、骨架的其他改動一律拒；wf/progress/*.md 之類照常用 --files）。
路徑：--files／--rm 的相對路徑從 repo 根算（不管 cwd）；--msg-file、--ops-file 從 cwd 算。
單檔大小：--files 點名的每個檔在工作樹的大小（bytes；符號連結看連結本身）超過門檻，整個申請不收（FAILED RequestBad，exit 3），什麼都不 commit。
  太大＝本該放 temp/ 的東西被交進來（使用者 11-22 決定 C）。門檻預設 1 MB（MAX_FILE_BYTES）；wf/tools/commit_queue.json 的 max_file_bytes 改門檻、
  big_ok 放行（repo 根相對路徑或 glob）。設定從 HEAD 讀：改它要先交件，誰放行過什麼查得到；不在或讀不懂＝預設值並警告。--rm、--op 不查。
結果：stderr 給人看，stdout 最後一行 JSON {"status": DONE|BLOCKED|FAILED, "code", "commit", "files", "warnings", "hint"}。
exit：0 DONE、1 內部錯誤、2 BLOCKED、3 申請不合格、5 忙碌（等鎖逾時）、6 repo 狀態異常（4 原是生成器失敗，已退場）。
設計與測試：thinking/2026-11/14/commit-queue-1114.md。純標準庫；不改訊息、不開分支、不 push、不刪共用工作樹裡的檔。
程式分檔：本檔＝指令列；commit_queue_core（Queue）、commit_queue_submit（交件）、commit_queue_ops（共用索引檔操作）、commit_queue_progress（progress 的 op 照 $ref 派到分類檔）、commit_queue_base（常數、git、鎖）。
"""
import argparse
import json
import os
import sys

from commit_queue_base import EXIT, PROG, Stop, say
from commit_queue_core import Queue

HERE = os.path.dirname(os.path.realpath(__file__))


def main(argv):
    ap = argparse.ArgumentParser(prog=PROG, description="commit 排隊（見檔頭）")
    ap.add_argument("--repo", default=os.path.dirname(os.path.dirname(HERE)))
    ap.add_argument("--cache")
    ap.add_argument("--wait", type=float, default=120)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("submit")
    s.add_argument("--line", required=True)
    s.add_argument("--files", nargs="*", default=[])
    s.add_argument("--rm", nargs="*", default=[])
    s.add_argument("--msg-file", required=True)
    s.add_argument("--op", action="append", default=[])
    s.add_argument("--ops-file")
    s.add_argument("--dry-run", action="store_true")
    s.add_argument("--keep-claim", action="store_true")
    c = sub.add_parser("claim")
    c.add_argument("--line", required=True)
    c.add_argument("paths", nargs="+")
    r = sub.add_parser("release")
    r.add_argument("--line")
    r.add_argument("--all", action="store_true")
    r.add_argument("--force", action="store_true")
    r.add_argument("paths", nargs="*")
    sub.add_parser("claims")
    d = sub.add_parser("doctor")
    d.add_argument("--repair", action="store_true")
    for sp in (s, c, r, d):       # 讓 --wait/--repo/--cache 也能寫在子指令後面
        sp.add_argument("--repo", dest="repo_", default=None)
        sp.add_argument("--cache", dest="cache_", default=None)
        sp.add_argument("--wait", dest="wait_", type=float, default=None)
    a = ap.parse_args(argv)
    repo = getattr(a, "repo_", None) or a.repo
    cache = getattr(a, "cache_", None) or a.cache
    wait = getattr(a, "wait_", None) or a.wait
    a.wait = wait
    q = None
    try:
        q = Queue(repo, cache)
        if a.cmd == "submit":
            ops = []
            for o in a.op:
                ops.append(json.loads(o))
            if a.ops_file:
                with open(a.ops_file, encoding="utf-8") as f:
                    more = json.load(f)
                ops += more if isinstance(more, list) else [more]
            res = q.submit(a, ops)
        elif a.cmd == "claim":
            res = q.claim(a.line, a.paths, wait)
        elif a.cmd == "release":
            if not a.line and not a.force:
                raise Stop("FAILED", "ArgumentsBad", EXIT["invalid"], "give --line (or --force)")
            res = q.release(a.line, a.paths, a.all, a.force, wait)
        elif a.cmd == "claims":
            res = {"status": "DONE", "code": "Claims", "claims": q.claims()}
        else:
            res = q.doctor(a.repair, wait)
        code = 0
    except Stop as e:
        say(f"{e.status} {e.code}: {e.msg}")
        res = dict({"status": e.status, "code": e.code, "error": e.msg}, **e.extra)
        code = e.exit_code
    except json.JSONDecodeError as e:
        say(f"FAILED OpBad: --op/--ops-file is not JSON: {e}")
        res, code = {"status": "FAILED", "code": "OpBad", "error": str(e)}, EXIT["invalid"]
    if q and q.warnings:
        for w in q.warnings:
            say("warning: " + w)
        res["warnings"] = q.warnings
    print(json.dumps(res, ensure_ascii=False))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
