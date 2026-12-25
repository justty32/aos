#!/usr/bin/env python3
"""commit_queue — 多條線共用一個工作樹時的 commit 排隊：申請者自己拿鎖當場做，在 repo 外的快取樹組 commit（HEAD＋這次的檔＋共用索引檔操作；12-14 晚起不再跑生成器，只提交給的檔），CAS 推進 main，再補回共用 index 與工作樹。

  commit-request submit --line L [--files F…] [--rm F…] --msg-file M [--op JSON]… [--ops-file J]
                        [--dry-run] [--keep-claim] [--wait S] [--repo R] [--cache C]
  commit-request claim   --line L F…            開工時宣告「這些檔我在改」；被別條線 claim 著就失敗
                        可 claim 資料夾；資料夾和它底下的東西雙向算重疊；資料夾的 claim 交件不會放掉，要用 release
                        一個路徑一個參數；好幾個路徑黏成一個字串（有換行，或有空白又不像真的路徑）不收，zsh 的變數寫 ${=VAR}
  commit-request release --line L (F…|--all)    放掉自己的 claim；--force F… 不分是誰（頂層用）
  commit-request claims                         列出所有 claim
  commit-request doctor [--repair]              鎖、未完成的日誌、claim、共用 index 裡 staged 的、三份共用檔在工作樹的差異；--repair 照日誌補完

共用索引檔不收整檔，只收操作（--op 給 JSON，可重複；--ops-file 給 JSON 陣列）：
  {"op": "day_upsert", "date": "2026-11-14", "name": "x", "link": "x.md", "summary": "…"}   日索引表，以連結 link 認列，有就換、沒有加表尾；那天還沒有日索引就用範本開一份
  {"op": "month_bump", "date": "2026-11-14", "segment": "…"}   月索引那天的列：摘要（以；切段）沒有完全相同的這段才「份數加一、尾加；segment」；沒有那天的列就照日期插入
  {"op": "month_set", "date": "2026-11-14", "count": 10}   月索引那天的列：份數直接設成 count（非負整數；份數＝那天日索引的列數），摘要不動；已經是這個數就什麼都不改；沒有那天的列＝套不上
  progress：AGENTS/progress.json 是骨架（categories 進行中、freeze 凍結，各鍵 {"$ref": "progress/<類>.json"}）；分類檔是物件，小寫英數與 - 的鍵是條目（值任意 JSON），_ 開頭是備註。
  {"op": "progress_set", "key": "k", "value": V, "category": "doing-eca", "field": "next"}   無 field＝整條換成 V；有 field＝條目（物件，沒有就 {}）的那個欄位設成 V；value 可為 null
  {"op": "progress_append", "key": "k", "value": V, "field"?: F}   往條目（或欄位）的陣列加 V；沒有→[V]；原本不是陣列→[原值, V]（重送會加兩次）
  {"op": "progress_delete", "key": "k", "field"?: F}              刪整條或一個欄位（沒有只警告）
  {"op": "progress_desc_set", "text": "…"}                        骨架頂層 _description 整段換掉（字串或字串陣列）
  progress_upsert（舊，entry＝整條）＝progress_set 整條 value=entry，並警告；不再驗欄位。
  新鍵一定要 category（兩組的類名都可，缺或不認得就 FAILED 並列出）；舊鍵給了不同 category＝搬家（只收整條 set）。鍵跨所有分類檔唯一。
  新增分類：新的分類檔（物件，鍵為 _備註 或 slug）與只多一筆 {"$ref"} 的骨架（categories 或 freeze）用 --files 整檔交（窄口，見 commit_queue_gate）；其餘一律只收 op。
  舊格式（骨架沒有 freeze、分類檔是 open 包一層）：第一個 submit 先自動遷移（commit_queue_pjson），再套 op。
日索引、月索引的列也可由 README 自動來：--files 有 thinking/YYYY-MM/DD/<名>/README.md 或 <名>.md 時，用它第一行（去掉「這夾是…紀錄：」）合成 day_upsert、month_bump，月份數＝日索引列數；
  第一行空或 # 開頭只警告；明講的 day_upsert／month_* 排在後面，所以贏。
路徑：--files／--rm 的相對路徑從 repo 根算（不管 cwd）；--msg-file、--ops-file 從 cwd 算。
單檔大小：--files 點名的每個檔在工作樹的大小（bytes；符號連結看連結本身）超過門檻，整個申請不收（FAILED RequestBad，exit 3），什麼都不 commit。
  太大＝本該放 temp/ 的東西被交進來（使用者 11-22 決定 C）。門檻預設 1 MB（MAX_FILE_BYTES）；AGENTS/tools/commit_queue.json 的 max_file_bytes 改門檻、
  big_ok 放行（repo 根相對路徑或 glob）。設定從 HEAD 讀：改它要先交件，誰放行過什麼查得到；不在或讀不懂＝預設值並警告。--rm、--op 不查。
結果：stderr 給人看，stdout 最後一行 JSON {"status": DONE|BLOCKED|FAILED, "code", "commit", "files", "warnings", "hint"}。
exit：0 DONE、1 內部錯誤、2 BLOCKED、3 申請不合格、5 忙碌（等鎖逾時）、6 repo 狀態異常（4 原是生成器失敗，已退場）。
設計與測試：thinking/2026-11/14/commit-queue-1114.md。純標準庫；不改訊息、不開分支、不 push、不刪共用工作樹裡的檔。
程式分檔：本檔＝指令列；commit_queue_core（Queue）、commit_queue_submit（交件）、commit_queue_ops（共用索引檔操作）、commit_queue_progress（progress 的 op 照 $ref 派到分類檔）、
  commit_queue_pjson（progress JSON 操作與遷移）、commit_queue_dayrow（README 合成日列）、commit_queue_gate（新分類窄口）、commit_queue_base（常數、git、鎖）。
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
