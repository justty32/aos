portable-1220 的尾巴收完：scratch `--overlay-changed` 碰到「連結改成檔」不再放錯地方；lualib 造的 agent 夾、peer 的港口與 stub、幾份文件都改成可搬的寫法（小程式＋mapping，不連進安裝）；quotes 工具不在安裝裡，照舊連 repo。

# portable-tails-1220：portable-1220 的尾巴

← [12-20](../README.md)｜前一條 [portable-1220](../portable-1220/README.md)｜規範 proto9/spec/proc/portable/

## 1. scratch 疊工作樹（commit 2741a1efb）

`wf/tools/scratch_env.py` 的 `overlay`：舊的 `cp -a --remove-destination` 碰到複本裡「連到夾的連結」，把檔抄進那個夾。現在路徑上複本是連結或檔、工作樹是真夾的那段先換成真夾；目標先刪（連結不跟）再 `cp -a -T`；刪檔收掉多出的空夾；改名的舊名字也刪。拋棄式 git repo 驗：舊程式 6 處不同，新的 36 條全同。

## 2. 可搬的寫法

- **lualib**（不裝）：`aos.agent` 的 runtime 在 `$AOS_HOME` 底下（預設）時，`.exec` 寫小程式、`meta.json` 加 mapping；tool、hook 給的路徑在 `$AOS_HOME` 底下就寫小程式（和 aosmt 的 stub_text、file_stub_text 逐位元組相同），其他路徑照舊連結。`aos.lua` 超過 24 KB，拆成 `aos.lua`＋`aos_agent.lua`＋`aos_build.lua`（三檔同夾，loadfile 找）。
- **peer**（裝進 lib/peer）：stub 的 `agent/mail/.exec`、`N/peer/.exec`、`.src/eca-peer-<M>` 的 `.exec` 都用安裝的 `aosmt.place_stub`；來源夾的工具與 hook 用 `file_stub_text`。舊連結下次 sync 或重跑 peer-setup 時換成小程式並說出來；是夾就停。規範 `other/peer/impl.md` 三處跟上；fit 的 peer 夾具改成同樣寫法（舊的用了 mail-put，改 mail-exec）。
- **文件**：tool/docs/03（抄出廠的 now 小程式）、install/docs/02-model（乙直接 `cp -r $AOS_HOME/src/llm`）、lualib 三份、quotes（不在安裝裡，說明是連 repo）、install-copy 的註解。超過大小的 README 拆檔：peer、blueprint。

## 驗了什麼

- `proto9/test/run`（暫存 home，HEAD 加這條線的檔）：2189 過、0 不過（fit 1612、fit-test 191、portable-move 26、base-fixes 41）。
- lualib 三個範例 `--show` 與真建；建出來的 `.exec`、工具小程式與 aosmt 的輸出相同；建出來的夾在暫存樹起得來、`agent tools ls` 看得到兩支工具。
- peer：stub 舊連結轉成小程式、信經小程式進 spool、AOS_HOME 沒設退 1、drop 收乾淨；peer-setup 的 build_source、peer_folder 直接跑過（沒起真 agent、沒碰真 hub）。

## 還開著

- `proto9/install/docs/04-files-and-texts.md` 提到 `proto9/example/fsm/agent/system.md` 是連出範例夾的相對連結（連 repo 裡的檔，不是安裝）；範例夾要不要也守 portable，是規範那邊的事。
- peer-setup 起 agent、真 hub 的 sync 沒在這條線跑。
