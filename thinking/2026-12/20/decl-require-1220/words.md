他 12-20 早（家機）要重新想 .decl 的原話，逐字，是 decl-require-1220 這條調查的起點。

# 原話（12-20 早，家機，窗口畫面上）

> 幫我派一個正規調查流程，去重新想想decl這塊。就是說你知道C++的require嗎，他那個就是寫敘述式，然後不管你背後是啥，只要滿足這些，那你就是這個concept。我覺得decl那塊也不需要這麼麻煩。直接就說，這些是一堆shell指令，只要滿足這些，那你就是這個。然後有些固定的保留字，也就是AOS_OBJ之類。我覺得就...一個敘述式就是一個aos inst obj格式，或者是一個array直接寫argv。然後所有的字串部分可以是array，會自動串起來。能夠用directive。保留字這塊...spec是用來描述某個物件的，所以AOS_OBJ一定要有，還有spec本身所在，也就是AOS_SPEC。所以decl.json格式應該是{envs:{}, requires:[]}，envs沒寫，那就是只有AOS_OBJ/SPEC，但他們也可以被覆蓋，requires內就是一個個obj，啊，基本上是不建議在這邊寫stdin/out/err內的具體輸入輸出格式，不然每個敘述式就很龐大。...應該也只需要這個。可以隨意添加不認得的key，比如_note。然後字串這塊建議都用[]string拆好，不然一整段文字就一行，很不方便看。

# 補充（12-20 早，家機，派給 fable、astra 之前；原話第 728 段）

> 等等，給fable和astra前，這邊再補一點東西：{envs,requires,use}，這個use是一個字串，就是用來跑requires的東西，不寫的話就是aos-exec(還是aos-inst？)。跑起來的時候，就是把requires內的一個元素，丟進這個user的stdin，只要退出碼非0，那就代表不符合，必須所有requires都符合才算spec符合。envs內設置的東西，因爲requires內的元素是aos inst格式，所以也可以做覆蓋。然後X/decl.json, X/.decl.json, X/decl/, X/.decl/都可以，順序是無.的優先，資料夾優先，並且這四個都可以共存，按順序去比對。資料夾的話，就是其中的每個.json都要是這個格式，不是的話就是直接不符合，然後每個.json都要比對。
