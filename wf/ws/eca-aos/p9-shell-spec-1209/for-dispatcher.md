線 p9-shell-spec-1209 給 eca-aos 的回報：ext 定案（使用者第 309～315 段）寫進規範夾的這一筆。

# p9-shell-spec-1209：ext 定案寫進規範

← [eca-aos](../README.md)

## 結論

- 新開 `proto9/spec/aos/ext-common.md`：擴充通用規範 0.1.0（需要 基礎通用規範 ≥ 0.4.0），出處 `map/ext-common.md`。只寫使用者定了的：每一級各管自己底下的（`X ext`、`X agent ext`、`X eca ext`）、ls、add（當場、不重起、存進本體、不回寫原始碼夾）、rm 這版沒有、清單分級寫在 meta。基礎通用規範・版本號第3條沒動。
- 照原型 `3bb726339`（`extdom.py`、`agentext.py`、`tests/31-ext-domain.sh`）與它的回報「第二筆」一節對過。

## 版號

| 檔 | 舊 | 新 | 改了什麼 |
|---|---|---|---|
| ext-common.md（擴充通用規範） | — | 0.1.0 | 新檔 |
| ext/as-kernel.md | 0.1.0 | 0.2.0 | 改寫成「X 這一級多帶的 kernel 領域」（`X ext add kernel`、最上層 meta 列 kernel），不算 agent 的擴充；檔名沒動 |
| agent-src.md（agent・原始碼） | 0.3.0 | 0.3.1 | 第7條改成照擴充通用規範第5條：agent 的寫在 "agent" 那份、kernel 這種平級領域寫在最上層那份；檔頭加需要擴充通用規範 |
| agent.md（agent・執行中的本體） | 0.5.0 | 0.6.0 | 新的第61條「接上 ext」（分件 05 檔頭與入口表的範圍改 38～61）；檔頭加需要擴充通用規範 |
| eca.md（eca agent） | 0.10.0 | 0.11.0 | 第11條改成 `X eca ext ls／add` 接上擴充通用規範；檔頭加需要擴充通用規範 |
| kernel.md | 0.5.0 | 不動 | 單純 kernel 的 `K ext ls` 是程式線做的，記成洞 230，kernel 檔頭沒加需要 |

README 一覽（主線 15 個，加擴充通用規範一列）、「誰需要誰」、ext/README 那張表與指路句、map/README 都跟上。

## 洞

改記已裁（從拿不準拿掉、出處記段號）：
- 洞 215（一個領域一份 meta）：第 314 段。
- 洞 222（跑著的 agent 成為 kernel）：第 309、314 段（`X ext add kernel`、不重起）。

留著：216、217、218（補了一句跑著時已有 ext add）、219、220、221、223。

新開：
- 224：名字「擴充通用規範」是頂層舉的例、檔名 `ext-common.md` 是 AI 取的。
- 225：最上層 meta 的鍵名 `meta` 是頂層取的，條文沒寫死。
- 226：ls 的輸出格式與 `not-known`。
- 227：add 的四種結果與返回碼。
- 228：存在哪（`save.json` 的 `doms`、`exts`、`eca_exts`）。
- 229：新開 `X/ext/.sock`，頂層多一個 `ext/` 夾、`X/ext` 切法。
- 230：單純的 kernel 也有 `K ext ls`，kernel 規範沒聲明需要。
- 231：`X eca ext` 只有 eca 收、`X/eca ext` 沒做。
- 232：as-kernel 的檔名與名字（不算 agent 擴充了，檔還在 ext/、併在 map/agent.md）。
- 233：agent 第61條沒寫的細節（X ext ls 列不列 agent 本身、X 那一級寫 agent／eca 沒作用、agent 清單寫 as-kernel 算認不得）。

224～231 在 `map/ext-common.md`，232、233 在 `map/agent/03-拿不準與需要.md`。

## 要頂層看的

- as-kernel 要不要改名或搬出 ext/（洞 232）：照交代，檔名沒動、內容改寫。
- 跟原型回報對不上的：無。回報列的「替使用者定的八件事」都記成洞（第4、5件併進 233，第7件是 229，第8件的訊息字樣不進條文）。

## 續：ext 清單存在本體的 meta.json（使用者第 321～323 段）

- 擴充通用規範 0.1.0 → 0.2.0：第3條改成「記進本體裡的清單（第6條）」；新的第6條（小節「本體裡的清單」）：每一級在本體裡也有一份 meta.json，一個檔三個鍵 `"ext"`（一開始有的，第一次起來時從原始碼夾抄進來）、`"ext-added"`（後來 add 的）、`"ext-deleted"`（被移除掉的）；起來之後只看本體這份、不回寫原始碼夾；放在本體哪裡另定。README 一覽跟上。
- agent・執行中的本體第61條、eca 第11條沒寫存在哪，不用改。
- 洞 228（存在 save.json 的哪幾個鍵）、洞 231（`X/eca ext` 切法）改記已裁：第 321～323 段、第 321 段，從拿不準拿掉、出處表記段號。
- 新洞：234（ext-deleted 在改選乙之後照樣算數是頂層的讀法）、235（鍵名 ext-added 是頂層舉的例）、236（rm 沒做，ext-deleted 目前沒有指令會寫）、237（本體那份 meta.json 三級各放哪、有沒有 .aosm 指路、單純 kernel 怎麼辦，等程式線 p9-ext-switch-1209 第三筆交件後對；只搬 ext 清單是頂層讀法）。

## 續二：跟程式線第三筆（f9c43f258）對本體 meta.json（洞 237）

- 擴充通用規範 0.2.0 → 0.3.0（README 一覽跟上）。第6條原本「放在本體的哪裡另定」改成照原型寫，程式線替他定的標「暫定（洞 N）」：
  - 起來之後只看本體這份、停著時改了下次起來算（第 323 段「之後只看本體這份」推得出，照寫）。
  - 現在帶的＝ext＋ext-added－ext-deleted；add 記進 ext-added、當場寫檔、先從 ext-deleted 拿掉（暫定，洞 244）。
  - 放哪：X 這一級 X/meta.json（第 333 段，使用者當場裁）、X/<領域>/meta.json；本體不放 .aosm（暫定，洞 239）。
- 洞 237 已對：拆成下面幾個新洞。
- 新洞（都在 map/ext-common.md）：
  - 238：X 這一級放哪——第 333 段已裁成 X/meta.json，從拿不準拿掉；出處表註明程式 f9c43f258 還是 X/ext/meta.json、改動在路上。
  - 239：本體裡不放 .aosm。
  - 240：三份每隻都寫，不是 eca 的頂層也多一個 eca/ 夾。
  - 241：舊 save.json 的 doms／exts／eca_exts 整串搬進 "ext"。
  - 242：meta.json 寫壞時警告、照沒檔時的清單跑、不覆寫，這時 add 的只在記憶裡。
  - 243：單純的 kernel 不留檔、K ext ls 固定印 kernel。
  - 244：「現在帶的」怎麼算、add 時從 ext-deleted 拿掉，是頂層讀法。
- 規範與程式對不上的：
  - X 這一級：條文寫 X/meta.json（第 333 段），程式 f9c43f258 還是 X/ext/meta.json（程式線第四筆在改）。
  - 洞 242：meta.json 寫壞時 add 的不寫檔，停了就沒了，跟第3條「停了再起還在」對不上。
  - 洞 241：條文只寫第一次起來從原始碼夾抄；原型對舊本體是從 save.json 搬，不是從原始碼夾。
  - 其他照程式對過沒有出入（extdom.py add、carried、meta_path；agentext.py ext_load；tests/32-ext-meta.sh）。
- 16:42～17:00 沒 claim、沒 submit；頂層說 push 已推完後才交。

## 續三：本體 meta.json 換四個鍵、是 eca 才寫 eca/（使用者第 335 段）

- 擴充通用規範 0.3.0 → 0.4.0（鍵名換了，不相容），README 一覽跟上。
- 第6條：四個鍵 "ext"（現在有的全部）、"ext-original"（一開始有的，第一次起來從原始碼夾抄；原始碼夾那份照舊叫 "ext"）、"ext-added"、"ext-deleted"——他給的，照寫不標暫定。是 eca 才寫 X/eca/meta.json、不是 eca 的沒有 eca/ 夾——照寫。
- 標暫定的：四個鍵怎麼一起動（起來時以 ext 為準、寫檔時四個一致、add 記進 ext 與 ext-added、停著時手改 ext 算數、對不上以 ext 為準）→ 洞 244 改寫來收；「那一級不在就不寫那一級的檔」推到別的領域 → 新洞 245。
- 已裁、從拿不準拿掉：洞 240（第 335 段甲）；洞 234、235（ext-deleted 算不算、鍵名 ext-added：四個鍵名是他自己給的）。
- 洞 241 改寫：舊 save.json 搬家照頂層讀法整份進 ext-original 與 ext。
- 跟程式對不上：程式 f9c43f258 還是三個鍵、每隻都寫 eca/ 夾、X 這一級放 X/ext/meta.json；程式線第四筆在改，map 已註明。

## 續四：子領域不寫死（使用者第 336 段）

- 擴充通用規範 0.4.0 → 0.4.1（講清楚：第1條本來就寫「別的領域照這個樣子接」），README 一覽跟上。
- 第5條「各領域那一級」改成「任何一個子領域那一級」（子領域不限 agent、eca）；第6條放哪改成「任何一個子領域那一級都是 X/<領域>/meta.json，子領域不限這幾個；那一級在才有那一級的檔（例如是 eca 才寫 X/eca/meta.json）」，agent、eca 只當例子。
- 洞 245（那一級不在就不寫推到別的領域）由第 335、336 段答掉，從拿不準拿掉，出處表加一列。
- 第 336 段撐不住、留暫定的：沒有新的；第5條「原始碼夾有 S/agent/ 就算有 agent 領域」是第 315 段他對 agent 說的，照原樣只講 agent，沒推廣（推廣要他說）。

## 續五：收回「有 S/agent/ 就算有 agent 領域」（使用者第 337 段）

- 擴充通用規範 0.4.1 → 0.4.2：第5條「X這一級」那行刪掉「原始碼夾有 S/agent/ 就算有agent領域，不用寫。」；同一行「只寫額外多帶的平級領域」標暫定（洞 247），並指到洞 246。
- agent・原始碼 0.3.1 → 0.3.2：第7條同一個意思的「這份定義本身就是agent，最上層不用寫agent。」拿掉，改成指到洞 246、247（暫定）。
- README 一覽兩個版號跟上。map/ext-common.md 的依據段與第5條出處列改註「第 337 段收回」；map/agent-src.md 出處表加一列。
- 新洞：246（拿掉之後原始碼夾有哪些領域怎麼認；註明程式還是照舊：agent 當成一定有、eca 看 llm）、247（最上層清單是不是要改成全寫）。
