使用者 12-01 下午看完 proto9/spec 後說：Inferno 先不管、借 Linux 的 v9fs 就夠，有限度借用 Plan 9，要不要變成檔案是自由的；kernel＝有 `.aos/kernel`，用 `.aos/kernel/exec` 起另一支 proc，可放 `.aos/kernel/decl/cmd` 宣告能 `K CMD`；`.aos/interfaces` 可選、想改名 `.aos/decl`，也可放自己的地盤。已寫進 proto9/spec；程式還沒改，四個細項待定。

# proto9：kernel 與 decl（12-01 下午，公司）

← [2026-12-01](README.md)｜前情：[以unix路徑為核心-1201](以unix路徑為核心-1201.md)（proto9/spec 由來與「kernel 兩種意思」那題）、[不要inst格式-1201](不要inst格式-1201.md)、[完全體規劃-1130](../../2026-11/30/完全體規劃-1130.md) 題 1

## 原話（逐字）

> inferno先不管，linux本身的v9fs就很夠了，或者說，之所以想要用plan9或inferno，要的就是他的"一切都檔案"，可是依據aos的核心概念，其實要不要變成檔案都可以，你可以把一些東西暴露成檔案，一些不要，這是自由的，所以那些底層機制，我們在proto9中都先不管，我們就是有限度的借用plan9思想，也就是v9fs之類就好。然後kernel這塊我覺得可以更加簡單：只要你有.aos/kernel，那我們應該可以使用.aos/kernel/exec，讓你做為kernel，去啟用另一個proc。當然，你也可以放一個.aos/kernel/decl/cmd，宣告你可以用K CMD來使用。對，就連.aos/interfaces也是可選的(老實說我想改名為.aos/decl)，這是一個集中式的介面宣告，方便大家查找，不過你也可以放在自己的一畝三分地。

## 定了的（已寫進 proto9/spec）

1. Inferno 不試。proto9 有限度借用 Plan 9：要不要擺成檔案是自由的；底層機制先不管，借 Linux 現成的（v9fs 之類）。→ concept 第 7 條。
2. **kernel＝有 `K/.aos/kernel`**；用 `K/.aos/kernel/exec` 起另一支 proc；可選的 `K/.aos/kernel/decl/cmd` 宣告能寫成 `K CMD`。→ 規範第 13～15 條改寫；早上【擬】的「kernel＝能 `K CMD` 的東西」被取代，「kernel 兩種意思」那題也跟著解了：pack 的子層不必是 kernel（第 27 條加一句【擬】）。
3. **宣告可選；集中的叫 `.aos/decl`（從 `.aos/interfaces` 改名），也可以放自己的地盤**（例 `.aos/kernel/decl/`）。→ 規範第一節開頭與第 3 條。

## 要使用者定的細項（eca-aos 列，附推薦）

1. **舊的 `.aos/exec` 還要不要？** 11-30 題 1 甲【擬】把「執行這個東西本身」與「kernel 入口」合成 `.aos/exec`；現在 kernel 入口搬去 `.aos/kernel/exec`。
   - 甲（推薦）：`.aos/exec` 先不定義（規範沒寫就是允許）；現有擺 `.aos/exec` 的程式全部搬到 `.aos/kernel/exec`。
   - 乙：`.aos/exec` 留著當「執行這個東西本身」（就是 11-30 題 1 的乙）。多一個名字。
2. **`decl/cmd` 裡面寫什麼？**
   - 甲（推薦）：放了就算宣告，內容不規定。
   - 乙：一行「放在 CMD 前面的命令」（例 `timeout 10`），讓工具照著拼。
3. **`.aos/kernel/exec` 的叫法**沿用 `K/.aos/kernel/exec CMD [ARGS…]`（已在規範標【擬】）。
4. **程式什麼時候跟著改名搬家？** 會動到 aos-daemon（daemon 目錄與每隻 proc 擺的宣告與入口、入口程式認宣告的那段、測試）、pack-1129、aos-boot-1130、pi-pack-1130、kernel-exec-1129、aos-run-1130、pi-sandbox 的 llm kernel、mini-sandbox 的網路 kernel 與文件。
   - 推薦：派一隻 opus 照舊做法改（單獨 commit、可撤；daemon 先同時認新舊名一版），再送 fable 審。今天公司這邊 16:45 收件來不及，下次開工做。

**使用者回（逐字）：「都按照推薦。」** → 四項都照推薦，照規範的標法記【擬】（一次蓋多題）：
1. `.aos/exec` 不定義；現有擺 `.aos/exec` 的入口全搬到 `.aos/kernel/exec`。
2. `decl/cmd` 放了就算宣告，內容不規定。
3. 叫法 `K/.aos/kernel/exec CMD [ARGS…]`。
4. 程式改名搬家：下次開工派一隻 opus（單獨 commit、可撤、daemon 先新舊名都認一版），再送 fable 審。

## 接著：kernel＝機制＋namespace、一百個 kernel 怎麼合（逐字）

> 然後我再多說一些：在proto9中，kernel就是由一些機制和一個namespace組成，機制包括cpu/mem/net等，各kernel依據其實作而各有不同，有些沒有cgroup，有些有seccomp...，然後namespace這塊就是決定了以該kernel啟動的proc能看到的世界，至於是否會占用32層中的一層，同樣依據各kernel的實作而各有不同，有些kernel的實作很簡單，只是普通的檔案遮蔽，沒啥大需求。假設現在有一百個kernel想要合併使用，那首先要確定他們是否有機制，如果有的話要怎麼處理，再來是看看namespace能否合併，綜上，將這一百個kernel盡量合併成一個新的kernel，如果不行的話，那就合併成數個需要串聯使用的kernel。

**定了的（寫進 proto9/spec：concept 第 8 條、規範第 41～43 條）**：kernel 由一些機制（cpu、mem、net、cgroup、seccomp…，各 kernel 有的不同）和一個 namespace（決定用它起的 proc 看到的世界）組成；佔不佔 32 層中的一層看各 kernel 的實作；多個 kernel 合用時，先看各有哪些機制、怎麼處理，再看 namespace 能不能合，盡量合成一個新 kernel，不行就合成數個串聯使用的 kernel。這是 11-29 kernel pack（資源一層＋檔案縮成一層，規範第 26 條）的一般化。

**eca-aos 挖的邊緣（沒定，下次問）**：
1. **合併要知道一個 kernel 有哪些機制、namespace 長什麼樣**，只有 `.aos/kernel/exec` 的 kernel 看不進去。推薦：kernel 在 `.aos/kernel/decl/` 宣告自己的機制與 namespace（名字之後定）；沒宣告的（含 `K CMD` 那種程式 kernel）不合、照順序串聯。
2. **合得對不對的判準**。推薦：合出來的行為要跟照原順序串聯一樣；做不到就斷開成兩段串聯。
3. **同種機制怎麼合**。推薦沿用 11-27 實測的「同一種疊兩層取較緊的」；不同種並存；表達不了的（例兩個不同的網路 namespace）斷開。
4. **namespace 怎麼合**。11-29 pack 已有「後蓋前、合出來唯讀」等八條【擬】，推薦直接當 namespace 合併的起點。
5. **順序**。串聯時誰在外層，沿用 11-27 mini-sandbox「寫在前面的是外層」。

## 12-02 程式跟上（3027d8c5b）與使用者的回答

施工時 opus 替使用者先定了 10 條【擬】（eca-aos 筆記 12-02）。eca-aos 一次給了三條，連同「spec 第 29 條條文的 `K/.aos/exec` 改不改」（推薦改），使用者 12-02 回（逐字）：「都按照推薦。」

- 定：aos-daemon 的舊位置 `.aos/exec` 擺入口同一份內容的另一個節點，不用 symlink（入口不從 symlink 跑）；這一版之後拿掉。
- 定：aos-daemon 以前擺的 `aos/exec/path` 宣告拿掉，不搬到 `decl`；aos-run 讀不到就用預設 `.aos/kernel/exec`。
- 定：pack 子層自己的入口在天空裡是 `/.aos/layers/<名>/kernel/exec`。
- 定：spec 第 29 條條文改成 `K/.aos/kernel/exec CMD…`。
- 還沒給使用者看的另 7 條【擬】：`.aos/interfaces` 用指到 `decl` 的相對 symlink；`.aos/kernel/` 一律擺（沒入口也擺）；入口看自己所在的夾判新舊位置、不看 argv[0]；`procs/<名>/` 也一樣有新舊兩處；kernel-exec 的 live kernel socket、`daemon` 連結、`.env` 搬進 `.aos/kernel/`；README 裡 12-01 以前的紀錄改寫成新名、`results/` 舊輸出不改；搬檔用普通 `mv`。
