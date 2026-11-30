// util/files.hpp: path helpers, whole-file read and FILE#/POINTER splitting (trimmed copy of proto8 aos-util aos/util/files.hpp).
//
//   abspath / dirname / join   路徑（照 Python 的 os.path.abspath、dirname、join）
//   Id / id_at                 檔的身分（st_dev＋st_ino）；繞圈偵測用（11-30）
//   Shown / shown_cwd / shown_walk   印給人看、放進 AOS_CF／AOS_CD 的「照給的路徑」（11-30；只拿來看，不再拿來找檔）
//   Dir                        一個資料夾＝O_PATH 的 fd（找檔一律從它算）＋印出來的路徑＋身分（11-30 審過一輪後）
//   read_file                  讀整個檔
//   split_hash                 入口路徑的 JSON 尋址：`檔#/指標` 拆成路徑與指標兩半
// proto9: atomic writes, read_json, read_window, keep_bad, make_dir, names_in, move, remove_tree are not brought in.
#pragma once

#include "util/io.hpp"

#include <memory>
#include <optional>
#include <string>
#include <vector>

#include <fcntl.h>
#include <sys/types.h>

namespace aos {

// 絕對路徑，順便整理掉 `.`、`..`、重複的 `/`（Python 的 os.path.abspath）。
std::string abspath(const std::string& path);

// 檔的身分（stat 的 st_dev＋st_ino，跟著捷徑）。ok 假＝stat 不了；兩個都 ok 又一樣才算同一個檔。
struct Id {
    dev_t dev = 0;
    ino_t ino = 0;
    bool ok = false;
    bool operator==(const Id& o) const { return ok && o.ok && dev == o.dev && ino == o.ino; }
};

// 從資料夾 fd（或 AT_FDCWD）算的 path 的身分；path 空＝fd 自己。
Id id_at(int dirfd, const std::string& path);

// 照給的路徑（11-30）：一段段的名字，加每段「是不是真的、進得去的資料夾」（lstat 看不是捷徑、而且有 x 權限）。
// `x/..` 只在 x 是真的資料夾時才消掉，x 是捷徑（含 /proc/<PID>/cwd）、不在、進不去就把 `..` 留著；`/..`＝`/`。
// 只拿來印、放進 AOS_CF／AOS_CD：找檔一律走 fd（Dir），不再照這個字串走一次（審查 M1：/proc/self/cwd 在 cd 之後意思會變）。
struct Shown {
    std::vector<std::string> parts;
    std::vector<bool> real;
    std::string str() const;   // "/a/b"；沒有段＝"/"
    Shown parent() const;      // 去掉最後一段
};

// 目前目錄（getcwd，本身沒有捷徑，每段都當真的資料夾）。getcwd 給的是別的 mount namespace 裡的路徑時（審查 M2：cd 到
// /proc/<PID>/cwd 之後）照樣用它：只是印出來的字，找檔走 fd。getcwd 失敗丟 Error{Internal}。
Shown shown_cwd();

// 從 base（它的 fd 是 basefd）照字面走 rel：絕對的從 / 重來；每段的 lstat 從 basefd 照 rel 的原字（到那一段為止）問核心，
// 不照 base 的字串走（所以 base 是 /proc/self/cwd 這種也不會在 cd 之後變意思）。
Shown shown_walk(const Shown& base, int basefd, const std::string& rel);

// 一個資料夾：fd＝O_PATH|O_DIRECTORY|O_CLOEXEC（AT_FDCWD 也可以），shown＝照給的路徑，id＝身分。
// 第二輪審查（L-a）：fd 由 own 共用持有，最後一份 Dir 不用了就關，往下走、轉向時舊的資料夾 fd 不留到 exec（ulimit -n 低也走得深）。
struct Dir {
    int fd = -1;
    Shown shown;
    Id id;
    std::shared_ptr<const int> own;
};

// 從 base 開 rel（要是資料夾）；開不了回 nullopt、errno 留著（ENOENT、ENOTDIR、EACCES…）。
std::optional<Dir> open_dir(const Dir& base, const std::string& rel);

// 目前目錄當 Dir（open(".")＋shown_cwd）。
Dir cwd_dir();

// 上一層資料夾（Python 的 os.path.dirname）。
std::string dirname(const std::string& path);

// b 是絕對路徑就用 b，不然接在 a 後面（Python 的 os.path.join）。
std::string join(const std::string& a, const std::string& b);

// 讀整個檔（相對的 path 從 dirfd 算，預設目前目錄）。讀不了回 nullopt，errno_out＝原因（ENOENT＝不存在）。
std::optional<std::string> read_file(const std::string& path, int& errno_out, int dirfd = AT_FDCWD);

// `檔#/指標` 拆成兩半（ideas 10-19 § 19：入口路徑的 JSON 尋址，指標照 RFC 6901 JSON pointer）。
// 第一個 `#` 就切（不支援檔名含 `#`）；沒有 `#`＝pointer 空。有 `#` 但後面不是 `/` 開頭（`檔#`、`檔#key`）
// 丟 Error{CfgBad}（呼叫者要自己的代號就接住換掉）。
struct Spec {
    std::string path;
    std::string pointer;
};
Spec split_hash(const std::string& spec);

}  // namespace aos
