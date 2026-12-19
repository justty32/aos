這夾是他 12-19 晚運動回來口述的 aos 三層（原話第 723～726 段）的整理，對到現在 repo 裡已有的東西，與請 fable、astra 去想的題目。

# layers-1219：aos 的三層（之後是應用：RSI、愈用愈順手，726）

← [12-19](../README.md)｜簡報 [brief](brief.md)、[brief-2](brief-2.md)｜想的 [fable](fable.md)、[astra](astra.md)｜審 [review](review.md)｜原話：[第722段起](../../../quotes/aos-原話/第722段起.md)（723、724）、[第725段起](../../../quotes/aos-原話/第725段起.md)（725、726）

他說第一層的比喻不妥、之後再講精確；這份只整理，不替他定。

## 第一層：以檔案系統為抽象的程式語言（723）

- aoslua＋plan9，用 .decl 暴露介面。層級式（像 lisp），但定址是 unix 路徑字串。
- 要點是**能展開也能折疊**：一個動作可以只看代號，也可以隨時打開看它由哪些動作組成。
- 由此有「視角」：同一個東西只挑它某幾個介面看，不管背後實作，開發中想到就加一個介面（像 golang 的 struct 符合多個 interface）。**共通的視角＝共識**，專案大了特別要緊。
- 現在對到：`proto9/spec/base/`（物件、七個基本操作、metatable）、.decl v1（include＝宣稱、at＝掛載、`--check` 當連結器）。

## 第二層：proc／kernel（723、724）

- proc 是「正在跑的過程」的介面，req 是跟它溝通的基本指令；反面是靜態檔，靜態檔支援 exec 就是原始碼介面。一個物件可以兩者都是。
- kernel 是管 proc 的基本物件；排程、資源管理之後各自做。user 暫時偽裝成 agent，真的要時再做 user 介面。proc／kernel／agent 三個介面齊了，OS 的底就有了。
- **精髓：kernel 本身是 proc，所以能層層疊。** 普通 OS 管 cpu／mem，只能一層；aos 管任何東西，agent 吃的資源還有 token、人的注意力。例：下層 kernel 按 token 額度放行 API 請求，上層 kernel 按任務的重要與緊急排隊，過了再交給下層。多 agent 時代要的是省 token、可理解、確定性，不是速度；寫一個特殊 kernel 只是一句話的事。
- 現在對到：`proto9/spec/proc/`（含 `kernel/`、`ns/`）、`spec/agent/`、llm-proxy、eca-kernel（名額與帳本）、attention。

## 第三層：aos 的「C 語言＋gcc／gdb」（725）

- 把 C 拆成四件：從常用組合語言片段固化成的通用標準；上層語言；把上層翻成下層的程式；管流程的工具（make 等）；執行中操控程式並對回原始碼的工具（gdb）。
- 不同處：第一層固定的東西很少，不能像 機器碼→匯編→C 一路貫穿。所以挑常用介面當基礎（共識）做一套 gcc／gdb，再告訴大家可以挑自己要的介面做自己的。
- 「編譯器」可能的樣子：①一個 python lib，寫程式規劃檔案佈局；②人用自然語言講想要的 agent 架構，替他生成，背後的模型例如「公司」（llm＝電力、agent 數＝人力），優化＝按 token 與使用者偏好精簡，途中可以問人；③**把人用 agent 的軌跡當原始碼**，累積多次後去改 agent 設定與整個網路（常用的固化成工具、便宜模型能做的在 system prompt 說一句並加一隻 agent）。
- 現在對到：還沒有這層的東西。近的是 token-cost-1219 的「愈用愈順手」、工具箱（scratch、codemap、end-check）、eca 的帳本、對話紀錄。

## 請 fable、astra 想的

四題：三層哪裡跟現況對不上；kernel 疊起來請求怎麼往下傳、帳怎麼算；第三層 gcc／gdb 是什麼、哪種編譯器先做小樣；只留沒有明顯答案的方向題。結論與合併的第一步看 [review](review.md)。

## 他的裁決（12-20 凌晨）

- kernel 是一族：替別的 proc 管某種資源的 proc；佇列、限額、帳本是共同介面，管 proc 起停的是資源為「proc」的那一種。proc/kernel 的規範頁之後照這樣改。
- eca（CLI 自己連模型）的 token 先不歸 token kernel 管，照舊只受 eca-kernel 名額管；疊層小樣用非 eca 的 agent。
