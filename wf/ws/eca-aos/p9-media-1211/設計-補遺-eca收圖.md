這檔是線 p9-media-impl-1211 的設計補遺：eca 這版改成收圖（使用者第 414、415 段），取代原設計「eca 不收圖」那部分（12-11，fable）。

# 設計補遺：eca 收圖

← [設計](設計.md)

取代：設計第三節 5 的 eca、eca-a2a 兩句與 D6；計劃第 5 步 eca-llm 那列、計劃定-6 的 eca-llm。wca 照舊。

## 一、大方向

eca-llm 不轉圖：在交給 Claude Code 的那句話後面多寫幾行英文，給本體那份圖的絕對路徑，請它自己讀。畫面關著、開著同一種寫法；送之前先查檔，查不過整次不問。

## 二、七件事

**1. 那幾行**（緊接那句話，不空行；句與句照舊空一行）：

```
[from alice] 這張圖是什麼顏色
[aos image 1/2] /abs/X/agent/media/9f86d081884c7d65.png (image/png, "red.png")
[aos image 2/2] /abs/X/agent/media/0a1b2c3d4e5f6071.jpg (image/jpeg, "b.jpg")
[aos] Read each image file above with your file tool before you answer.
```

路徑用 `media` 的 `path`；原檔名用 `json.dumps` 包，沒有就省。話是空的照送：從 `[aos image 1/1]` 起（有 from 時第一行只有 `[from alice]`）；「nothing to say」改成沒話也沒圖才擋。

**2. 兩條路同一種寫法。** a2a：那一塊（不含 `[from …]`）當那一則的內文，排在 `NOTE` 前；斜線只看原話。畫面開著而 a2a 關：照舊回 1，關畫面後重跑時走 `-p` 送圖。

**3. 重跑、compact。** 不記送過什麼：同一輪重跑原樣再寫。沒有 round 那次一樣，看尾端那幾則 user；更早的話與圖都不送。

**4. 讀不到。** 讀完 stdin、看畫面之前，查每張圖：絕對路徑、一般檔、`os.access(R_OK)`。不過回 2，CLI 不起、不投：

```
cannot hand over an image (history entry 12: image/png "red.png"): /abs/…/9f86….png: No such file or directory
```

N＝history 裡指到同一個 `path` 的最後一則 user。原因不能含 `the eca screen`。CLI 自己讀不到：`-p` 路看結果 JSON 的 `permission_denials`，Read 這輪的圖被擋 → 回 1 `claude was not allowed to read an image (history entry 12)`，沒這欄就不查；畫面那條路查不出來。

**5. 權限。** 只對 claude 加 `--add-dir`（它吃多個值，後面要接別的旗標）：`-p` 加這輪各張圖所在的夾（一次性的是 `/tmp/aos-media-XXXX`），沒圖不加；`eca open` 一律加 `<本體>/agent/media`（先建夾）。沒帶 `--dangerously-skip-permissions` 的 eca 這樣應該不卡：**沒查證**，haiku 第 1 次驗，不成立停手回報。

**6. codex、pi 不收**，帶圖回 2：`codex does not take images yet (history entry 12: image/png "red.png")`（使用者只講 Claude Code；另兩種沒額度實測）。

**7. 版號不升**：eca 0.16.0、eca-a2a 0.4.0、llm介面 0.3.0 今天才交、還沒裝，同版改字；map 三份各補一行。

## 三、條文

eca 第5條「CLI轉接這版不收圖…」起三行換成：

```
        CLI轉接收圖：這一輪要交給CLI的話帶 "media"（llm介面第3條）時，把每張圖的path寫在那句話後面，一張一行（帶mime與原檔名），由CLI用它自己的讀檔工具去讀（第 414、415 段）。有圖沒有話的句子照樣交。那幾行怎麼寫、哪幾種CLI收圖，是實作。
          交之前先查每張圖讀不讀得到；有一張讀不到，或這種CLI不收圖，照llm介面第8條整次不交：返回碼2，stdout用英文寫出哪一則、哪一張、為什麼。
          這一步在看畫面開著沒（第6條）之前：不算第6條的擋掉，畫面關了也不照第2條自動重跑。查得過的，畫面關著照上面交，開著照擴充eca-a2a第8條投。
          只交這一輪的話帶的圖：history裡更早的不再交（CLI在同一個對話裡，第6條）；同一輪重跑照樣再寫一次，CLI可能讀到兩次。
          CLI讀放圖那個夾的權限，由轉接在起CLI、開畫面時安排，是實作。CLI拿到路徑卻沒讀到：轉接查得出來的，返回碼非0（不用3）；查不出來的這版不管。
```

eca-a2a 第8條「這一輪有帶 "media"…」那行換成：

```
        這一輪有帶 "media"（llm介面第3條）的句子：照樣投，圖的那幾行（eca 第5條）寫在那一則的話後面；只有圖沒有話的也投。是不是斜線開頭只看話本身。
          轉接照eca 第5條在看畫面之前查不過的：不投，返回碼2，不算第7條的擋掉，畫面關了也不自動重跑。
```

llm介面第8條最後加一行：

```
        模型自己會讀檔的（例如eca的CLI）：llm把path寫進交給它的話裡、請它讀，也算交到；交之前llm要先查那個檔讀得到。
```

## 四、測試

假 CLI（記下 argv 與 stdin）：

1. `-p`：stdin 有那幾行；argv 有 `--add-dir`。沒圖的輪 `-p` 的 argv、stdin 跟改之前一字不差（畫面 argv 一律多 `--add-dir`，不在此列）。
2. 兩句（一句有 from 帶兩張、一句沒圖）分塊對；只有圖不被擋。
3. 抄的那份刪掉：回 2、有 `history entry N`、CLI 沒被叫、`eca close` 後沒重跑。codex、pi 帶圖回 2。
4. 畫面開著：收件口那則有那幾行；只有圖也投；斜線句帶圖照擋；畫面 argv 有 `--add-dir`。
5. 畫面開著加 `--no-a2a`：回 1，`eca close` 後重跑、`-p` 收到那幾行。
6. 假 JSON 帶 `permission_denials` → 回 1。

haiku（都不帶跳過權限的旗標）：

1. `-p`：`ask --image split.png` 問左半顏色 → blue。
2. 同一隻一句兩張（red、split）：第 1 張顏色、第 2 張右半 → red、green。
3. 畫面（`~/repo/aos`）：投一句帶 red.png → red。
4. 備用；沒用到就不加 `--add-dir` 手跑一次，記下 `permission_denials` 的長相。

## 五、替使用者定的事

第二節 1～7 都是。【看得見】：1 那幾行（畫面上看得到）、只有圖也送；2 畫面開著也收；4 檔讀不到那輪失敗（ask 回 3、話留著）；5 多帶 `--add-dir`；6 codex、pi 回 2。看不見：3、7。

## 六、帶隊細化（12-11）

- 施工提示（fable 壓字數拿掉的，補回）：`prompt_of`、`round_items` 併成一支，每句出一塊；`--add-dir` 不成立時的備案是 `--allowedTools` 加讀那個夾，備案也不成就停手回報。
- 錯誤訊息的 `history entry N`：round 項沒有行號，照二-4 用 path 對回 history（檔名是內容雜湊，同一張圖在兩則就報後面那則）；只有一則帶那張圖時，測試要驗 N 等於 `history ls` 的行號（從 1 算；計劃定-10：N 可直接拿去 `history rm N`）；同一張圖在兩則才不驗 N。
- haiku 第 3 次（畫面）要裝起一隻有 eca-a2a 的 eca 與 tmux；裝不起來或卡提示就收掉、不硬試，那次不算失敗，報「畫面路沒實測」。
- 實測改（12-11 16:25，haiku）：畫面那條路帶 `--add-dir` 時，Claude Code 一開就問「要不要信任這個夾」，會卡住（沒答、收掉）。改走備案：畫面改帶 `--allowedTools Read(//<本體>/agent/media/**)`，重試後不再問，也讀得到圖。`-p` 那條路照舊帶 `--add-dir`（不問信任，實測讀得到）。
