換版前全套測試（舊 B＝`5770aa8e0`、新 H＝`2c9303dfd`）：H 沒有任何 B 沒有的失敗，剩下的全是 fit 的 2000 ms 逾時雜訊，可以換版。

← [2026-12-22](../README.md)

依據：他 12-22「換版前先跑一次全套測試」。線 fulltest-1222。

## 怎麼跑的

- B＝公司現在裝的 `5770aa8e0`，H＝開工時的 `git rev-parse HEAD`＝`2c9303dfd`（中間 22 個 commit）。釘住 H，不在工作樹上跑（lib-underscore-1222 同時在改 `proto9/lib`）。
- `wf/tools/scratch up --line fulltest-1222 --name B|H --commit … --no-boot`，各用自己那份 repo 的 `proto9/test/run <home>`；先 B 後 H，不同時跑。失敗的組各重跑一次（`--only fit`，B 加 `fit-test`）。
- 機器很忙（load 約 8，8 核）。

## 數字

| | 全套 | 失敗在哪 | 重跑那組 |
|---|---|---|---|
| B | 2870 過、48 不過 | fit 46、fit-test 2 | fit 1589／23，fit-test 294／0 |
| H | 2916 過、21 不過 | 只有 fit 21 | fit 1591／21 |

H 多出的過：新測試 mail-pointer 16 項（pointer-sock-1222）、audit-misc 多 3 項、fit 少掉的逾時。

## 分類

- (a) B 也有：H 的失敗全在 B 的失敗表裡（兩次合起來比也是 0 條多出來）。
- (b) H 新出、真的壞：**沒有**。
- (c) 逾時雜訊：H 兩次、B 的 fit 全是 `timeout`（2000 ms）。一直逾時的是 `decl/source.json#/requires/1` 和 `decl/hook.json#/requires/0`，過的那幾次也要 1.9～2.0 秒，B、H 一樣，是機器慢，不是這 22 個 commit。B 的 fit-test 兩條（`test/ext.json` exit 1、8.6 秒）重跑就過了，也算這類。

## 沒涵蓋的

- `4cc4f5ec8`（lib-underscore-1222，09:59）與之後的 commit 不在 H 裡；要裝比 H 新的版，得再跑一次。

## 收尾

- 開工 82 支活樹行程、1 個掛載；收尾掛載還在。少了的是 webchats-maigpt 的 test、test-2（09:34:47 停，commit `88233b6a3` 記了 WSL MaiGPT 被刻意 kernel kill）與 comp-wsl 的 eca（10:07 換過），都不是這條線動的；這條線沒起樹，自己的行程一支不剩。
- 留下的只有 log：`~/aos/scratch/fulltest-1222/logs/`（B、H 各自的 run.out、rerun.out 與每組 log）、`pgrep-start.txt`、`pgrep-end.txt`；repo 與 home 的拷貝已刪。
