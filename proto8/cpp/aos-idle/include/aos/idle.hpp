// aos/idle.hpp：【aos-idle】閘的判斷——這一拍要不要起 Python（idle-polling 第 2 刀，11-25）。
//
// 使用者 11-24「閒置輪詢這塊就是乖乖用C++重寫，並且考慮各種優化方向」、答題「1.a 2.收 3.60秒…」＝C++ 閘＋小程式、行為差異收、保底拍 60 秒。
// 規劃 proto8/thinking/2026-11/24/閒置輪詢C++重寫-1124/（01 每拍 Python 做什麼的「最小集合」、02 aos-idle 與記號）。
//
// 原則：只擋確定沒事的。讀不懂、不在、沒想到的一律放行（回 0），Python 說了算。
//   decide  回 Verdict：run＝這拍要跑（呼叫的人寫下記號 idle_gate.json 再回 0）、skip＝確定沒事（回 10），why＝為什麼（給 --explain、dry 記錄）
// 判斷順序（eca；fsm 少冷卻與 retry、多 stage.txt 與 compact.json）：
//   1 這次 loop（STACK/state.json 的 boot_id、pid、started_at_ticks）還沒放行過 → run
//   2 fsm：stage.txt 不是 idle 那格 → run
//   3 queue/{tmp,new,cur} 少一個 → run
//   4 on_clock：STACK/on_clock_next.json 不在、讀不懂、不是這次 loop 寫的、哪個時鐘到了 due、哪份 hook 清單（或定義的 interfaces.json）變了 → run
//   5 eca：cooldown.json 照 Python 的讀法是好的、而且還沒到 until → skip（信也不收，同 Python）
//   6 queue/new 或 queue/cur 有信（. 開頭的不算）、eca 的 retry.json 在 → run
//   7 離上次放行超過 max_skip_ms（0＝不保底）→ run
//   8 記號（eca：冷卻三態、goal.json、history.jsonl、retry.json；fsm：goal.json、history.jsonl、compact.json）跟上次放行時記的一樣 → skip；不一樣 → run
// 記號取在放行之前（寫進 idle_gate.json 再回 0）：取完到 Python 讀之間寄來的信 Python 看得到；Python 讀完之後寄來的，下一拍記號就不同。
#pragma once

#include "aos/util/io.hpp"

#include <string>

namespace aos::idle {

enum class Kind { eca, fsm };

struct Options {
    Kind kind = Kind::eca;
    std::string stack;                 // $AOS_STACK（絕對）
    long long max_skip_ms = 60000;     // 保底拍；0＝不保底
    std::string idle_stage = "idle";   // fsm：idle 那格在 fsm.json 的名字
    long long now_ms = 0;              // 牆上時鐘（epoch 毫秒；測試可給）
};

struct Verdict {
    bool skip = false;
    std::string why;                   // 一句英文：first run / stage think / letters waiting / clock due / ...
    Json memo;                         // 放行時要寫進 idle_gate.json 的（loop、passed_at_ms、sig）；skip 也帶（AOS_IDLE_DRY 時照放行寫）
};

inline constexpr const char* memo_name = "idle_gate.json";
inline constexpr const char* next_name = "on_clock_next.json";

Verdict decide(const Options& o);
// 放行時寫 idle_gate.json（先寫 .idle_gate.json.<pid>.tmp 再改名）；寫不成回原因（呼叫的人印 warning、照樣放行）
std::string write_memo(const Options& o, const Json& memo);

}  // namespace aos::idle
