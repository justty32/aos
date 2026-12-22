aos 的安裝程式：把 `proto9/lib`（程式）、`proto9/src`（出廠的原始碼夾）與工具包照安裝佈局複製成一棵 `$AOS_HOME`，起停用裝進去的 `aos-boot`、`aos-shutdown`。

# proto9/install：安裝程式

[English](README.md) | 繁體中文

← [proto9](../README.md)｜佈局：[spec/base/home/](../spec/base/home/readme.md)｜開發經過看 git 歷史

## 怎麼裝

```sh
proto9/install/install ~/aos/home                  # 目的夾要不存在或是空的，不然退 2、什麼都不動
export AOS_HOME=~/aos/home PATH=~/aos/home/bin:$PATH   # 寫進殼設定，安裝程式不碰
```

安裝程式用路徑呼叫就行，不必在 repo 根目錄。

下一步：起停看 [docs/01](docs/01-tree-and-run.zh-TW.md)；出廠的 llm 是假的，接真模型看 [docs/02](docs/02-model.zh-TW.md)（手上有 OpenAI 相容端點：起 fsm-text 再 `agent llm set`）。

例子的 `~/aos`、根 `~/aos/run/root` 換成哪裡都可以。

全部用複製的，裝完 repo 拿掉也能跑。`--commit 雜湊` 只是記下來源；來源寫在 `doc/installed-from`。

## 其餘各段

> 超過 4 KB，按 `##` 標題拆開；本檔留前言與「怎麼裝」，其餘各段逐字在 `docs/` 的分檔（不裝進 `$AOS_HOME`）。

| 分檔 | 涵蓋的段 |
|---|---|
| [docs/01-tree-and-run](docs/01-tree-and-run.zh-TW.md) | 裝出什麼、起停 |
| [docs/02-model](docs/02-model.zh-TW.md) | 先接一個模型（出廠的 llm 是假的） |
| [docs/03-update-and-faq](docs/03-update-and-faq.zh-TW.md) | 換版、常見問題 |
| [docs/04-files-and-texts](docs/04-files-and-texts.zh-TW.md) | 這夾的檔、改這幾份字的規矩 |
| [docs/05-eca-kernel](docs/05-eca-kernel.zh-TW.md) | 起 eca kernel |

<a id="先接一個模型出廠的-llm-是假的"></a>
換版那一行在 [docs/03-update-and-faq](docs/03-update-and-faq.zh-TW.md)。
