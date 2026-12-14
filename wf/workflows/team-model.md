# team-model — 誰來做：角色三層、聰明度分級、選人判準

← [WORKFLOWS](../WORKFLOWS.md)

本檔記**誰來做**——分幾層角色、每層派哪一級的模型、按什麼順序選人（分級與速度是使用者定的、跨專案共通，源頭是 `~/repo/moddings/skyrim/agentctl/docs/team-model.md`，兩邊要一起改；aos 這份的隊形部分那邊還沒對過）。**怎麼做**在別處：切線與交接書見 [dispatch](dispatch/README.md)（含本專案的隊形），資源鎖見 [resources](resources.md)，通訊見 [inbox](inbox.json)。

**何時用**：要開一個 agent 團隊、要決定某一層派哪級模型、要按用途分角色。
**何時不用**：只有一條線、一兩個檔的小改（見 [dispatch](dispatch/README.md) 的「何時不用」）；只是要送一則情報 → [inbox](inbox.json)。

## Done when

- [grades](team-model/grades.md) 的分級表與消耗速度表已按**你自己的模型清單**填完。
- 這一輪要開的每一層都**指名了誰**——頂層、領導、工人各自是哪一格。


## 分檔目錄

> 超過 8 KB，依 [拆檔做法](../STRUCTURE/02-結構整理原則.md#拆檔做法) 按 `##` 標題拆開；本檔留前言，各段逐字在下列分檔。

| 分檔 | 涵蓋的段 |
|---|---|
| [01-一角色三層](team-model/01-一角色三層.md) | 一、角色三層 |
| [02-二聰明度分級總分](team-model/02-二聰明度分級總分.md) | 二、聰明度分級（總分）、三、token 消耗速度、四、選人判準（按序看這七項）、五、方案與時間軸、六、context 管理、七、信箱——每個角色一格 |

<a id="一角色三層"></a>
<a id="頂層-agent使用者直接面對的那一個"></a>
<a id="團隊領導計畫制定者"></a>
<a id="工人"></a>
<a id="二聰明度分級總分"></a>
<a id="三token-消耗速度"></a>
<a id="四選人判準按序看這七項"></a>
<a id="五方案與時間軸"></a>
<a id="六context-管理"></a>
<a id="七信箱每個角色一格"></a>
## 內容

| 檔案 | 內容 |
|------|------|
| [team-model/grades.md](team-model/grades.md) | 二、聰明度分級（總分）、三、token 消耗速度（兩張表）|
| [team-model/context.md](team-model/context.md) | 每層怎麼管下級的 context、compact 間隙怎麼預定 |
| [team-model/speed.md](team-model/speed.md) | 執行速度三因素相乘、逐模型指揮心得表 |
| [team-model/plans.md](team-model/plans.md) | 方案與時間軸（隨帳單變動的活頁）|

## 交接

- 切線、交接書、領地表 → [dispatch](dispatch/README.md)。
- 獨佔資源與鎖 → [resources](resources.md)。
- 通訊契約 → [inbox](inbox.json)。
