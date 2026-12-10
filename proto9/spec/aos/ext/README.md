這夾放 aos 各領域規範的具名擴充：不需要納入主線的東西，一個擴充一個檔，有短名字與自己的版號，檔頭寫需要哪個系列幾版以上、換掉主線的哪一句。

← [aos 規範夾](../README.md)（規矩與誰需要誰在那裡；版號規則在 [aos 基礎通用規範](../base.md)「三、通則：版本號」）

一個跑著的東西每一級實際帶了哪幾個、怎麼看、怎麼當場帶上、原始碼夾裡怎麼寫，看[擴充通用規範](../ext-common.md)；agent的見[agent・原始碼第7條](../agent-src.md)，eca的（eca-a2a）見[eca 第11條](../eca.md)，wca的（這版還沒有）見[wca 第17條](../wca.md)。as-kernel 現在是X這一級多帶的kernel領域，不算agent的擴充，檔還放這夾。

| 檔 | 擴充 | 版號 | 需要 |
|---|---|---|---|
| [goal.md](goal.md) | goal | 0.2.0 | agent・執行中的本體 ≥ 0.4.0 |
| [compact.md](compact.md) | compact | 0.2.0 | agent・執行中的本體 ≥ 0.4.0、proc ≥ 0.2.0 |
| [tools-call.md](tools-call.md) | tools-call | 0.1.0 | agent・執行中的本體 ≥ 0.2.0、proc ≥ 0.2.0；在 agent・執行中的本體第5條加一個返回碼4，那條「其他非0」換成指3、4以外 |
| [llm-self.md](llm-self.md) | llm-self | 0.1.0 | agent・執行中的本體 ≥ 0.2.0；換掉agent・執行中的本體第36條裡「hook、llm、人的殼沒有AOS_AGENT_SELF，不會自動帶」那一句 |
| [as-kernel.md](as-kernel.md) | as-kernel（X這一級的kernel領域，不算agent的擴充） | 0.2.0 | 擴充通用規範 ≥ 0.1.0、agent・執行中的本體 ≥ 0.3.0、kernel ≥ 0.2.0、proc ≥ 0.2.0；在agent・執行中的本體第21、53條的停與再起順序裡各加一步 |
| [aos-mcp.md](aos-mcp.md) | aos-mcp | 0.1.0 | agent・執行中的本體 ≥ 0.2.0、擴充tools-call ≥ 0.1.0 |
| [eca-a2a.md](eca-a2a.md) | eca-a2a | 0.3.1 | eca agent ≥ 0.6.0、agent・執行中的本體 ≥ 0.2.0、llm介面 ≥ 0.1.0；在eca 第6條「畫面開著時，llm那條路直接擋掉」前面加一步（先投進畫面，投不進去才擋） |
