這是 wave 2 base 子線的紀錄：base、base/req、base/ext 的 `test/`：查了與留下的規則、失敗的規則、格時間、證明。

# base 子線（decl-wave2-1221）

## 檔

| 規範 | test/ | 腳本 | 物件 |
|---|---|---|---|
| base | call.json、main-detail.json | call.sh、md-lookup.sh、md-run.sh（臨時夾裡真的 metatable 程式） | proc（只探測） |
| base/req | main.json、main-detail.json | req-main.sh、req-detail.sh、req-lib.sh、fakeep.py（假端點） | proc（只探測） |
| base/ext | main.json、main-detail.json | ext-main.sh、ext-record.sh（通用：`<ext-name> <層的字…>`） | base-ext（自己的 agent） |

`tests-base.tsv`、`tree-test-base.sh`（只 base-ext）；三個 readme/index 各加一列 test/。

## 查了

- call：exec 依第一個字送 `X/<域>/.exec`、只看第一個字、X 自有 exec 全字給它、退出碼 0 1 2 3 9 原樣、`aos call` 兩邊都能就都不選、連不上不跑、跑不起不送。
- main-detail：AOS_MTPP 順序與空段／`./`／`.`／被拒的段、mapping 與 `.aosm` meta（字串、物件、絕對、`$AOS_HOME/`、壞值一行英文）、各操作 argv、AOS_OBJ／AOS_OP、cwd、碼、遞迴護欄。
- req：框與碼、N 是 sock、`.sock` 先於 `.in/.out`、不完整回覆 125、首行引號、pointer 檔（不答／答錯／關線 125）、spelling 順序與不退而求其次。
- ext：ls、add、rm 的碼與一行英文、未知名與壞名、`meta.json` 四鍵一致、rm 不動 original／added、不寫 `.aosm`。

## 留著

- 停後重啟、meta 壞掉、source 夾不被寫（要停 X 或知道 S）；req 的 Cleanup、`N.in/N.out`；later*.md（base 沒有字登記它）。
- caller-side 字被 req 拒（2）：fixture 頂層沒有帶 `.exec` 的域（agent 只有更深的 `agent/mail/.exec`）。

## 失敗的規則

- 實作沒有。散文不清：ext/main.md 說四鍵，第一次寫的 meta.json 只有 ext、ext-original；ext-record.sh 把缺的兩鍵當空。

## 時間與證明

- CPU（user+sys）：base 格約 5 s，base/req 約 2.5 s，base/ext 約 3 s。負載 30–40 時牆鐘到 28 s 且超時；安靜時應 ≤ 6 s，請安靜時再量。
- 證明：base、base/req 在 proc、agent 過，在 folder、stopped、home 不過；base/ext 在 agent 過，在 folder、stopped、home、裸 proc 不過。
- 通用腳本兩層都過：頂層（kernel）與 agent 層（image agent），同一個 agent。
