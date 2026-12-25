根 README 搬出來的開發史：proto9 現況、proto8 的建置與安裝、aos-v1 封存、舊佈局與文件、授權沿革；不在必讀鏈裡。

# 根 README 的開發史

← [README](../../../README.md)

12-21（線 root-readme-1221）從根 README 搬出來；搬之前的全文見 `git show fd63467d1:README.md`。

「資料夾＝程式」的 AI agent 體系。現在的開發都在 **[proto9/](../../../proto9/README.md)**（第九版：規範、原型、安裝程式；兩台實際跑的是它裝出來的 `~/aos`（公司那台 12-16 起也是）；12-12 對齊現況，第 438 段）。
上一版本體是 **[proto8/](../../../proto8/README.md)**（第八版原型，程式 12-04 後沒再改）：
C／C++ 的基礎層與標準庫（aos-exec、aos-loop、aos-fsm、aos-daemon、aos-llm 等）在 `proto8/cpp/`，
給人打的指令、腦叫的工具、agent 範本是 Python／sh，概念／規範／慣例條文在 `proto8/docs/`。

## 建置與安裝

proto9：`proto9/install/install ~/aos/home` 裝成一棵 `$AOS_HOME`（全用複製、裝完不靠 repo），殼設定 `export AOS_HOME=~/aos/home`、`PATH=$AOS_HOME/bin:$PATH`，`aos-boot`／`aos-shutdown ~/aos/run/root` 起停（路徑照公司那台 12-16 的現況）；全文見 [proto9/install/README.md](../../../proto9/install/README.md)。

proto8（上一版）：
需要 Python 3.11 以上、支援 C++20 的 g++（10 以上）與 make；不用 CMake、不用 vcpkg（nlohmann json 已收進 `proto8/cpp/third_party/`）。
在 `proto8/` 跑 `python3 install.py`：查相依、編 `proto8/cpp/`、把指令放進 `proto8/bin/`、標頭放進 `proto8/include/`（兩夾不進 git）；重跑＝重新安裝。
裝好後先 `export AOS_HOME=<repo>/proto8`（每台一次，例如寫進 `~/.bashrc`），每個視窗再 `source "$AOS_HOME/env.sh"`（清掉 `AOS_HOME` 以外的 `AOS_*`、把 `$AOS_HOME/bin` 放到 PATH 最前；`AOS_HOME` 沒設就報 `EnvBad`、什麼都不改）。

repo 根沒有 CMake：08～09 月那一代單一執行檔 `aos`（根目錄 CMake、`core/`、`modules/`、`docs/`…）
11-05 整組封存在 `archive/`（11-17 已刪，見 git 歷史 c97d6ade8）的 `aos-v1/`，不再建。

## 舊 repo 佈局

```
spec/       aos 的概念（不屬於任何一版原型；現行規範在 proto9/spec/）
proto9/     現在的開發：規範、原型、安裝程式、工具包（一覽在 proto9/README）
proto8/     上一版本體（程式、條文、知識庫；一覽在 proto8/README）
thinking/   討論與調查紀錄（12-09 從 proto8/ 搬到頂層）
wf/         分層工作流文件（開發流程用，給 agent 看）
AGENTS.md   agent 的最頂層入口（CLAUDE.md 指向它）
```

## 舊文件表

| | |
|---|---|
| [proto9/README.md](../../../proto9/README.md) | 第九版各夾一覽；規範在 `proto9/spec/` |
| [proto8/README.md](../../../proto8/README.md) | 各夾一覽、入口（CONCEPTS／NORMS／CONVENTION）、現況 |
| [proto8/cpp/README.md](../../../proto8/cpp/README.md) | C／C++ 各專案與建置 |
| [AGENTS.md](../../../AGENTS.md) → [wf/](../../skills/index.md) | 開發流程（不是給使用者看的；`wf/INDEX.md` 11-17 退場）|

## 授權

程式與 repo 裡其他內容用 MIT（[LICENSE](../../../LICENSE)）；`docs/` 的網站（GitHub Pages）另用 CC BY 4.0（[LICENSE-docs](../../../LICENSE-docs)）；`docs/` 已刪，git 歷史裡的版本仍適用。
