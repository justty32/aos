// find.hpp：【find】一跳（hop）——XXX → 走進去、讀 .env、挑入口、判種類（10-21 ideas § 4～§ 7；N-59、N-61、N-62）。內部標頭。
//
//   find.cpp      hop：定工作區 → 認出 XXX（locate：資料夾、檔、檔#/指標、補 .json）→ export AOS_WS（proto9 沒有 AOS_STACK）→
//                 走進資料夾（或檔所在的資料夾）：設 AOS_CF／AOS_CD／AOS_CO、cd、讀那裡的 .env、旗標蓋回 →
//                 資料夾：照「當下的」$AOS_ENTRY 一段段走、沿路的資料夾都走進去，挑到資料夾就再走進去、一路往下，
//                 挑到檔（或補 .json）為止（走回走過的資料夾＝EntryBad）→ 交給 classify 判種類 → 重設 AOS_CF／AOS_CD／AOS_CO
//                 （最後讀的那一份 .env 自己設了就不蓋）。entry_name 也在這
//   classify.cpp  classify：實際的檔＋指標 → 種類。is_program（+x 且開頭 #!／ELF、或 +x 又不是 JSON）＝可執行檔；
//                 其餘當 JSON 讀（跳過第一行 #!、照 #/ 取值）：
//                 沒 argv 的物件＝當資料夾（套它的 .env key、旗標蓋回、取 [$AOS_ENTRY]，一路往下）；
//                 陣列＝argv、字串＝轉向（交給下一跳）、有 argv 的物件＝EntryBad（proto9 不收 inst 單子）。字串轉向繞圈＝EntryBad（跨跳記在 Chain）
#pragma once

#include "common/common.hpp"

#include <set>
#include <string>
#include <vector>

namespace aos::exec {

// 字串轉向走過的位置，撞到同一個＝繞圈（跨跳都用同一條）。11-30 審過一輪後：比「在哪個資料夾拿到（dir）＋哪個檔（file）
// ＋指標」三樣的身分（st_dev＋st_ino），不比字面——同一個檔經硬連結放在兩個資料夾，相對路徑的意思不一樣，不算繞圈（審查 L2）。
// 身分在走到時記下來，之後不再 stat（審查 L3）。shown＝照給的路徑，只拿來印。轉向最多 MAX_REDIRECTS 次（【擬】64）。
struct Chain {
    struct Key {
        aos::Id dir;
        aos::Id file;
        std::string pointer;
        std::string shown;
    };
    std::vector<Key> keys;
};
inline constexpr int MAX_REDIRECTS = 64;

// 這一跳的旗標。apply＝每讀完一份 .env（檔或 JSON 的 .env key）就把旗標給的值蓋回去（旗標 ＞ .env，N-58）：--ws（proto9 沒有 --stack）。
// dotenv_override＝--dotenv-override（10-22）：這一跳讀的每份 .env 都蓋掉已有的；不往下傳。
struct Layer {
    bool flag_ws = false;
    std::string ws;
    bool dotenv_override = false;
    void apply() const;
};

// 一跳。spec 的相對路徑從 base（資料夾 fd，11-30 審過一輪後不再是字串）算；ws_flag＝這一跳的 --ws（沒給＝"-"）、dotenv_override＝這一跳的
// --dotenv-override（轉向後的跳一律 "-"、false）。cwd_ws＝從呼叫者的目前目錄定出來的工作區字串（還沒有＝空；
// 第一跳定了就記在這，之後的跳碰到同一個字串不再照字串檢查，見 check_ws）。
Found hop(const std::string& spec, const aos::Dir& base, const std::string& ws_flag, bool dotenv_override, Chain& chain,
          std::string& cwd_ws);

// classify 的結果：種類＋值、入口在檔裡的指標（AOS_CO）、最後讀的那份 JSON .env key 設過的名字（一份都沒讀＝沒有）。
struct Classified {
    Kind kind = Kind::Executable;
    Json doc;
    std::string at;
    bool read_env = false;
    std::set<std::string> names;
};

// 這個檔要當程式 exec 嗎（11-10 two-machines：看內容、不只看 +x）：要 +x，且開頭 `#!` 或 ELF（\x7fELF），
// 或整份不是 JSON（沒 #! 的腳本，照舊交 execvp 退回 sh）。+x 的 JSON＝不是程式（/mnt/c 每個檔都 0777）。classify 與 argv0 共用。
// 相對的 file 從 dirfd 算。
bool is_program(int dirfd, const std::string& file);

// 入口檔＝dir 裡的 name（已經 cd 進 dir）；shown＝它照給的路徑（只拿來印）；pointer＝`#` 後面（沒寫＝空；寫了一定是 / 開頭）。
Classified classify(const aos::Dir& dir, const std::string& name, const std::string& shown, const std::string& pointer,
                    Chain& chain, const Layer& layer);

}  // namespace aos::exec
