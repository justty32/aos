新人 K2：寫了公開 repo 用的英文 README 草稿與中文摘要，根 README 沒換，何時採用等他定。

# readme-k2-1222：公開 README 草稿

← [12-22](../README.md)｜卡點 [newcomer-run-1220](../../20/newcomer-run-1220/README.md)

依據：他的原話（12-22 在 alt 畫面選「新人流程最後一項 K2」）；線 readme-k2-1222。

| 檔 | 內容 |
|---|---|
| [draft.md](draft.md) | 公開版英文首頁，假設把 `proto9/` 內容放到 repo 根。 |
| [zh.md](zh.md) | 中文摘要、要他決定的題目，及沒放進公開首頁的內容。 |

## 怎麼對過的

- **開頭、三部分、現況**：沿用根 `README.md` 的 Plan 9 與三部分說法；對 `proto9/spec/base/main.md` 的物件、領域和介面、`proto9/spec/readme.md` 的「How to read」及英文正本說明。手冊入口是 `proto9/install/handbook/readme.md`。
- **需求與安裝**：`proto9/install/README.md` 說明可從任意目錄按路徑執行及目的地須空；`proto9/install/install` 用 Bash、拒絕空白路徑，`proto9/install/install-end` 叫 `python3`。`proto9/lib/proc/kernel/kernold.py` 的行程處理用 Linux 的 `/proc`，沒有推定其他平台可用。
- **起停與真模型**：對 `proto9/install/docs/01-tree-and-run.md` 的起停、接畫面與信任提示，`02-model.md` 的相容端點、`chmod 600`、設定成功不印字及用 `agent ask` 驗，`03-update-and-faq.md` 的 Claude Code 預設權限旗標。另看 `proto9/src/llm/llm/conf.json`、`proto9/src/eca-claude/agent/llm`、`proto9/lib/llm/openai-text`、`proto9/lib/agent/eca/ecascreen.py`、`proto9/spec/agent/eca/main-screen.md` 及 `proto9/install/install-bin`，確認旗標、畫面、指令與安裝路徑。K1、K4、K6 各補在讀者會遇到的步驟。
- **第一步**：核對 `proto9/install/handbook/kernel.md`、`agent.md`、`mail.md`、`source.md`。新人第 10 站複查也確定 `source.md` 能帶到 `proto9/spec/agent/decl/source.json`。
- **目錄與授權**：用 `proto9/README.md` 的現況表、`proto9/lib/README.md`、`proto9/tool/README.md`、`proto9/test/README.md`、`proto9/blueprints/README.md`，並看 `proto9/src/`、`proto9/example/` 證實目錄；授權讀根 `LICENSE`。
- **發佈前的差異**：草稿的相對路徑都有對到今天的檔案，但 `proto9/install/install` 及 `proto9/install/install-copy` 目前仍從外一層定位 `proto9/`。只把目錄平放，現有安裝程式不會照跑；公開樹須先調整取檔路徑。只對讀文件與程式，沒有跑安裝或測試。
