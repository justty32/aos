他 12-20 晚講清 decl 是降低適配成本、信任與視角是以後的 kernel 與標準、招牌改成「基於unix哲學的，AI agent時代的奇異作業系統框架」，又談 v1.0（想 2027/01/01 發佈）、注意力網路、使用者當 agent、管家當門口；招牌改字與原話搬進 quotes 還沒做。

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

## 第二段他說的（同晚）

- **v1.0**：先針對幾個場景實際長出樣子（py/c++ coder、公司體制、aos repo 自己的開發），抽出通用、常用的組件包成 v1.0；想在 2027/01/01 發佈，卡公司政策。
- **注意力網路**：kernel 層層疊，只有少數 agent 直接碰他的注意力，其他的先丟給某個 kernel（可能是一隻 agent）看狀況打回（他在忙別的專案、不在家）；用久了固化成程式省 token。
- **使用者**：作業系統是讓人更好操控多 agent 網路，使用者的可理解性、注意力是跟 token 一樣的資源；多使用者先不考慮，使用者當成一個 agent。
- **工作方式**：以後以 eca 當窗口管一群 agent，像董事長只面對幾個高管；他先跟管家 butler 說「我去找 repo-aos 談」，管家擋掉這段時間其他團隊的求見，重大事項除外；管家平常是常開的 eca 畫面，出門時佔一個 Telegram 對話或 Claude remote。

## 還開著

- 原話要搬進 thinking/quotes（他說明天讓 agent 搬各種原話）。

- 招牌改進 `AGENTS.md` 第一行與手冊開頭（明天派）；英文版措辭要他點頭，窗口擬 "A strange, Unix-minded OS framework for the age of AI agents."。
