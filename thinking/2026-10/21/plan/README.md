# 2026-10-21 計畫：loop、daemon、fsm、agent 搬到新 aos-exec 上

← [討論紀錄](../../../README.md)｜原則：[CONCEPTS](../../../../proto8/docs/CONCEPTS.md)、[NORMS](../../../../proto8/docs/NORMS.md)、[CONVENTION](../../../../proto8/docs/CONVENTION.md)｜今天的 aos-exec：[ideas 10-21](../ideas/README.md)｜上一份順序稿：[rewrite-order 10-19](../../19/rewrite-order.md)｜程式：[bin](../../../../proto8/cmd/README.md)、[demo](../../../../proto8/templates/README.md)

使用者 10-21 下午出門前：「aos-daemon和aos-fsm，乃至於agent也可以開始做了」「總之先做，可以先讓fable幫我規畫和考慮，然後按照他的建議先做。等一下我兩點有事情。等我回來後再來看看狀況」。

fable 通讀原則後排的計畫；使用者不在，照 [user.md 01「出門／不在時」](../../../../wf/workflows/common/user/01-說話授權與記憶.md) 代定、每條有編號、翻案就改回。**§ 1 是使用者要看的**；§ 2～§ 5 各塊。實作現在只有 impls（C++，[impls README](../../../../proto8/impls/README.md)），`proto8/bin` 只剩 `aos-tick`。本檔的名字是 10-21 的：入口 key `_exec` 現稱 `_entry`；loop／daemon 的 `run`、fsm 的 `val` 現稱 `exec`。

## 分檔目錄

| 分檔 | 涵蓋的段 |
|---|---|
| [01-1-使用者回來要看的](01-1-使用者回來要看的.md) | 1. 使用者回來要看的、2. loop |
| [02-3-daemon](02-3-daemon.md) | 3. daemon、4. fsm、5. agent |

<a id="1-使用者回來要看的"></a>
<a id="11-代定可翻案翻案影響寫在各條"></a>
<a id="12-留給你討論的不代定鐵律-5"></a>
<a id="13-跟既有條文相撞已照你今天的決定改的"></a>
<a id="2-loop"></a>
<a id="22-已定使用者-10-21-下午頂層轉述原話在-ideas-10-21"></a>
<a id="23-基礎標準拆法"></a>
<a id="24-簡化"></a>
<a id="25-代定"></a>
<a id="3-daemon"></a>
<a id="32-已定"></a>
<a id="33-基礎標準拆法"></a>
<a id="34-簡化"></a>
<a id="35-代定"></a>
<a id="4-fsm"></a>
<a id="42-已定"></a>
<a id="43-基礎標準拆法"></a>
<a id="44-簡化"></a>
<a id="45-代定"></a>
<a id="5-agent"></a>
<a id="51-proto8-現在的agent是什麼"></a>
<a id="52-兩種-kerneltasksticktool_calls"></a>
