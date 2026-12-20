他 12-20 晚講清 decl 是降低適配成本、信任與視角（自訂 decl）是以後的 kernel 與標準、招牌改成「基於unix哲學的，AI agent時代的奇異作業系統框架」；招牌改進 AGENTS.md 與手冊、英文版措辭還沒做。

# decl-trust-view-1220：decl、信任、視角、招牌

← [12-20](../README.md)｜逐字 [原話.md](原話.md)

依據：收工後他說「想要來聊聊」，窗口提了他 12-17 想多談的「資源與標準都是自由的json」與視角／信任兩堆（[old-ideas-1217](../../17/README.md)），他答了這段。

## 他定的

- **decl 的定位**：程式變便宜，內部模塊、外部 lib 的介面都可以隨意設，適配便宜；decl 是讓雙方各自聲明遵守什麼、減少摩擦，不是強制統一。
- **信任**：信不信對方宣稱的 decl、信到什麼程度。aos 現在不管，使用者自理；以後可能出一個以信任度為成本／資源的特殊 kernel，管外部 lib 的使用與路由。
- **視角**：對方宣稱遵守某 spec，我們用了發現是舊版或方言，就在我們這邊另立一份 decl，不動對方原始碼，以後照我們這份用（像改下載來的 C lib 的 .h）。分不分享隨意。aos 現在不管；以後可能出一個標準，描述「只給自己用的另一套 decl」。
- **eca 不肯替人開 kernel（新人 K11）**：是初始 prompt 沒寫好，現在用 system 或初始 prompt 就能解；以後才是信任度 kernel 的事。
- **招牌**：「基於unix哲學的，AI agent時代的奇異作業系統框架」；說「框架」是因為除了基本的東西，大多要使用者依場景自己產生。取代「資料夾＝程式」。

## 窗口當時的補充（不是他的裁定）

- 視角的先例：TypeScript 的 DefinitelyTyped（第三方替沒寫型別的 JS lib 寫 `.d.ts`）、Debian 替上游打 patch。aos 現成的位子：metatable 查找路徑（`AOS_MTPP`），把「我們的視角 decl」排在對方自己那份前面。
- kernel 的模子：llm kernel 管 token／額度、eca-kernel 管 CLI 名額、attention 管他的注意力、將來的信任 kernel 管信任度；kernel 只仲裁資源，策略給使用者。

## 還開著

- 招牌改進 `AGENTS.md` 第一行與手冊開頭（明天派）；英文版措辭要他點頭，窗口擬 "A strange, Unix-minded OS framework for the age of AI agents."。
