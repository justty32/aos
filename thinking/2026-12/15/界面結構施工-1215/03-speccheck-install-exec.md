這份是施工計畫的第三部分：speccheck 要改的每一行（已在暫存區照抄的 repo 上試過）、每個介面這次放不放 `.exec`／`.iface`、install 改的那一行與 `$AOS_HOME/iface/` 的清單（12-15，【擬】）。

# speccheck、install、.exec／.iface

← [入口](README.md)｜上一份 [02-兩夾前後](02-兩夾前後.md)｜下一份 [04-動到的檔與驗法](04-動到的檔與驗法.md)

## speccheck：為什麼非改不可

只搬檔、不改 speccheck 的話（暫存區實跑）：`base/map.md` 這種沒有檔頭的 `.md` 會被當成 `base/README.md` 的分件；map 那一類完全看不到這三份（不報錯，等於沒檢查）；它們裡面的引用從 warning 變成 error（多出 2 個 `citations.removed`）。

## speccheck：要改的行（`proto9/tool/speccheck/`）

規則：一個介面的夾裡叫 `map.md` 的檔，是那個夾的介面的出處表，不是規範、也不是分件；`map/<名>.md`、`map/<名>/README.md`、`map/ext-<短名字>.md` 照認。兩種位置都在時兩份都查（不加新的檢查代號）。

`lib/aosspeccheck/model.py`

```diff
 HEAD_LINES = 15
+MAP_FILE = "map.md"          # a spec folder's own map (where each rule came from); not a spec, not a part
@@ Model.__init__
         self.specs, self.units = {}, {}
+        self.folder_maps = {}      # rel of <folder>/map.md -> the id of the spec whose folder it is in (None: no spec there)
@@ Model._find, the loop over the files of a folder
             if not f.endswith(".md") or f == "README.md":
                 continue
+            if d and f == MAP_FILE:
+                self.folder_maps[rel] = owner.id if owner is not None else None
+                continue
```

`_find` 的說明字串最後一句「map/ is no spec.」改成「map/ and a folder's map.md are no spec.」。

`lib/aosspeccheck/c_map.py`

```diff
 def map_files(m):
 ...
-    return out
+    return out + sorted(m.folder_maps)

 def spec_of_map(m, rel):
+    if rel in m.folder_maps:
+        return m.folder_maps[rel] or False
     parts = rel.split(os.sep)[1:]
@@ check
-        if rel.split(os.sep)[1] == "history":
+        if rel.split(os.sep)[0] == "map" and rel.split(os.sep)[1] == "history":
@@ _main_map
-    for cand in ("map/%s.md" % sid, "map/%s/README.md" % sid, "map/ext-%s.md" % sid):
+    entry = m.specs[sid].entry
+    near = os.path.join(os.path.dirname(entry), MAP_FILE) if os.path.basename(entry) == "README.md" else None
+    for cand in ((near,) if near else ()) + ("map/%s.md" % sid, "map/%s/README.md" % sid, "map/ext-%s.md" % sid):
```

（`MAP_FILE` 從 `.model` 匯入。）檔頭說明字串補「or <folder>/map.md next to the spec's README.md」；`orphan` 的訊息補「or <folder>/map.md」。

`lib/aosspeccheck/c_cites.py`（map 裡的引用問題一律降成 warning，夾裡的 `map.md` 也一樣）

```diff
-                found += one(m, rep, p, n, kind, mt, citing, rp.startswith(mapdir))
+                found += one(m, rep, p, n, kind, mt, citing, rp.startswith(mapdir) or (citing is not None and os.path.basename(rp) == MAP_FILE))
```

`lib/aosspeccheck/c_versions.py`（`map.md` 抄了現行版號，同 `map/` 報 `map.copies-version`）

```diff
-            in_map = rel.startswith("map" + os.sep)
+            in_map = rel.startswith("map" + os.sep) or f == MAP_FILE
```

說明跟著改：

- `speccheck` 開頭的 usage：map 那一段「map/<spec>.md keys its …」改成「map/<spec>.md, or map.md in the spec's own folder, keys its …」。
- `README.md`：「檢查什麼」表 map 那一列的說明與 `orphan` 那一格各補「或那夾裡的 `map.md`」；「是猜的」那節「哪些檔是規範」一條末尾的「`map/` 不算」改成「`map/` 與各夾的 `map.md` 不算」。

`names.tsv`、`allow-dup.tsv` 不用改（base 的三個分件沒搬）。`map/history/` 的排除照舊（只認 `spec/aos/map/history/`）。

暫存區實跑（`git archive HEAD` 抄出的複本，搬三份、照上面改）：全部五類的輸出跟現在的 repo 逐行相同，只差三份的路徑（現在 6 errors、81 warnings，改後一樣）；在 `iface/iface-check/map.md` 的出處表塞一列「第99條」，報 `map.bad-key … iface-check has no rule 99`；在一個沒有規範的子夾放 `map.md`，報 `map.orphan`。

## .exec／.iface：每個介面這次放不放

| 介面 | 檢查器（`.exec` 或 `.iface`） | 實作 | 這次 |
|---|---|---|---|
| base | 沒有可照的條文：基礎通用規範沒寫「X 合不合它」怎麼量 | 大，在夾外（`proto9/aos/` 的 `aos` 指令） | **不放**。照第 4 題該放 `.exec` 連到夾外；但沒有 `.iface` 時，介面通用規範第4條會把 `.exec` 當檢查器跑（帶著 target 去跑 aos 指令），所以要等有檢查器再一起放 |
| iface | `.exec`＝跑規則 1～5 的程式；`.iface`＝「A 是不是寫對的介面」，條文只散在第5條「介面寫錯，答 error:」那串 | 沒有 | **不放**。程式（`proto9/py` 的 iface-check）是他 12-14 叫刪的（commit debeb17a3，使用者 12-14 第 673、681、685、686 段），重寫是開新工作，由他整理到 iface 時說 |
| iface-check | 它的實作就是上面那支程式 | 沒有 | **不放**，同上 |
| tooldef（範圍外） | 12-14 刪的 `proto9/iface/tooldef` 在 git 歷史；設計的 demo 也能用 | 夾外十三支工具 | 不做：`tooldef.md` 還是單檔，要先變夾，等他整理到那裡 |
| req（範圍外） | 第9條有 `experiments/agent-1207/layout-check`（現在還裝在 `bin/`） | 夾外 | 不做：單檔 |
| kernel、proc、agent、eca、llm、llm-kernel、timer、mail、hook、webchat、wca | 會動的，要的是測試，不是檢查器（第 3 題：晚點再說） | 夾外 | 不做 |

也不放「只會答 `error: concept only` 的兩行 `.exec`」那種保險：現在沒有任何檢查程式會拿這兩夾去量，`aos exec` 一個沒有 `.exec` 的夾本來就答跑不了（暫存區實跑：`aos exec ./proto9/spec/aos/iface …` 答 `is a folder with no exec metatable: nothing to run`，返回碼 126）。

## install

**要改一行。** `proto9/install/install` 第 173 行現在是抄整個 `spec/aos` 到 `doc/spec` 再 `rm -rf doc/spec/map`（裝出去的不帶出處）。搬完以後 `map.md` 會跟著夾被抄進去。改成：

```diff
 cp "$IN/agent.md" "$D/doc/agent.md" && cp -a "$REPO/proto9/spec/aos" "$D/doc/spec" && rm -rf "$D/doc/spec/map" \
+  && find "$D/doc/spec" -name map.md -type f -delete \
   || die "copy doc failed"
```

第 6 行的註解「(proto9/spec/aos without map/)」改成「(proto9/spec/aos without map/ and the map.md files)」。

暫存區實跑：從改過的複本裝到暫存夾，返回 0，`find doc/spec -name 'map*'` 沒東西，`doc/spec/base/`、`doc/spec/iface/` 只有規範檔。

不先改也不會壞：只是裝出去的 `doc/spec` 多三份出處表。所以排在換版＋aos-boot 那條交完 install 之後。

**`$AOS_HOME/iface/` 這次的清單是空的**，install 不新增 `iface/` 夾（它頂端的註解寫著「no iface/ since 12-14」，照舊）。安裝佈局第2、6條還寫著 `iface-check` 與 `$AOS_HOME/iface/`，是條文，這次不動。

等第一個 `.exec`／`.iface` 出現在 `spec/aos` 時再加的（只記，這次不做）：有 `.exec` 或 `.iface` 的介面的夾，整夾抄到 `$AOS_HOME/iface/<短名字>/`（不帶 `map.md`）；`.exec` 是連到夾外實作的連結時，裝好後改成指到 `$AOS_HOME` 裡的那份（設計 [01](../../14/界面結構-1214/01-夾的結構.md)「其他邊」最後一條）。
