這份紀錄說明 kernel-b 的 registry、rename、log、as-kernel 四頁 test/ 查了什麼、留了什麼、時間與驗證。

## 檔

`spec/proc/kernel/test/{registry,rename,log,as-kernel}.{json,sh}`、`fit/tree-test-kernel-b.sh`（物件 kb-carrier：自來源帶 kernel 的私有 fake agent）、`tests-kernel-b.tsv`、kernel readme.md 的 test/ 一列。

## 查了

- registry：私有 kernel 起停（不動 X）。預設寫表；執行中改 conf 不影響；off 不讀寫刪舊表、不列不刪舊實例、拒重名、自取名避開；壞 JSON 當 on 並留一行警告。
- rename：拒運行中、同名、重名、壞名、無此 id。改名後舊路徑沒了，inode、內容、狀態不變；重起沿用 cwd、env，log 接在新處；added 只改連結名、不碰目標。
- log：沒旗標丟輸出、早退不帶 log；拒壞檔名；0600、分隔行；start／wake 追加；失敗 wake 摘原樣末 20 行；不跟 log 連結。
- as-kernel：carrier 兩種請求路徑、AOS_KERNEL；拔 kernel 時 agent 仍答、只停自起的子 proc、留實例與 registry、tool 退回上層；加回只喚醒 sleeping。

## 留著

registry 錯值窮舉與權限錯誤；rename 中途崩潰與並行；log 大檔修剪、非一般檔；as-kernel 的 timer／started、子 agent 回合、registry off 的 carrier 循環。X 本身不停不重起。

## 實測（shell 幫手）

- 改了 log.sh：child 用 `readlink /proc/$$/fd/1 > 檔`，重導向讓 fd 1 指到該檔而讀到檔名；改成先取值再寫。
- 改了分格：registry、rename 在 kb-carrier 探針後 exit 0；log 在有 KB_CARRIER 而物件不是它時 exit 0。為了兩格各只多約 2.5 s CPU。timeout_ms 12000，as-kernel 15000。
- 沒動 kernel-a 的檔與 kernel-lib.sh。KB_CARRIER／KB_PARENT 經 fit-test 傳到 require。
- 時間（負載 17–25，CPU = user+sys）：registry 1.1、rename 1.45、log 1.2、as-kernel 1.4；kernel-a 三檔約 8.0。整格 ka-kern 牆鐘 18 s、CPU 10.0；kb-carrier 19 s、10.1（含 7 次探針約 2 s）。閒時估 0.73 倍，約 7–8 s；沒量到閒機。
- 實作不合的規則：無，四頁測到的都過。
- 證明：四個 json 在 folder、stopped、bare proc、無 kernel 的 agent 上都在探針失敗。as-kernel 在一般 kernel 上腳本不做事（設計）。
- trap：as-kernel（domain 拔掉後）、registry（私有 kernel 跑著）、rename、log（失敗 wake 後）各刻意 fail 一次，procs 與 ls -l 前後相同、無殘留行程、kernel 已加回。
