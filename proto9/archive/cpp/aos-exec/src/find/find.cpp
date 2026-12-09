// find.cpp：【find】一跳（hop）——說明見 find.hpp（10-21 ideas § 4～§ 7）。
// 這裡會 chdir、setenv（.env 要在挑入口之前讀，挑入口又要看讀完之後的 $AOS_ENTRY，拆不成純計算）。
#include "find/find.hpp"

#include "env/env.hpp"
#include "util/files.hpp"

#include <cerrno>
#include <cstdlib>
#include <cstring>

#include <sys/stat.h>
#include <unistd.h>

namespace aos::exec {

std::string entry_name() {
    const char* v = std::getenv("AOS_ENTRY");
    if (v == nullptr || v[0] == '\0') {
        return "_entry";
    }
    return v;
}

void Layer::apply() const {
    if (flag_ws) {
        setenv("AOS_WS", ws.c_str(), 1);
    }
}

namespace {

// 11-30 審過一輪後：找檔一律從資料夾 fd 算（openat／fstatat），不再照印出來的路徑字串再走一次。
bool is_file_at(int dirfd, const std::string& name) {
    struct stat st;
    return fstatat(dirfd, name.c_str(), &st, 0) == 0 && S_ISREG(st.st_mode);
}

bool is_dir_at(int dirfd, const std::string& name) {
    struct stat st;
    return fstatat(dirfd, name.c_str(), &st, 0) == 0 && S_ISDIR(st.st_mode);
}

bool lexists_at(int dirfd, const std::string& name) {
    struct stat st;
    return fstatat(dirfd, name.c_str(), &st, AT_SYMLINK_NOFOLLOW) == 0;
}

// 開／查不了的原因：ENOENT、ENOTDIR（＝不在）照舊只說找不到；fd 用完這類（EMFILE、ENFILE、ENOMEM）＝Internal；
// 其他（EACCES、ELOOP、ENAMETOOLONG…）照舊是 otherwise 的代號，後面補 (原因)（第二輪審查 L-a）。
Error open_failed(int err, const std::string& what, Error otherwise) {
    if (err == EMFILE || err == ENFILE || err == ENOMEM) {
        return Error{code::Internal, "cannot open " + what + ": " + std::strerror(err)};
    }
    if (err != 0 && err != ENOENT && err != ENOTDIR) {
        otherwise.msg += " (" + std::string(std::strerror(err)) + ")";
    }
    return otherwise;
}

// 最後一段（basename）裡有沒有 `.`
bool has_extension(const std::string& path) {
    size_t slash = path.rfind('/');
    std::string base = path;
    if (slash != std::string::npos) {
        base = path.substr(slash + 1);
    }
    return base.find('.') != std::string::npos;
}

// XXX → 資料夾（is_dir：dir 就是它）或 檔（dir＝它所在的資料夾、name＝它在那裡的名字、pointer）。資料夾裡的入口檔這時還不挑（讀完 .env 才挑）。
// shown＝照給的路徑（印、AOS_CF 用）。
struct Located {
    bool is_dir = false;
    aos::Dir dir;
    std::string name;
    std::string shown;
    std::string pointer;
};

Located locate(const std::string& spec, const aos::Dir& base) {
    if (spec.empty()) {   // 字串轉向寫 ""：不當成「寫著它的那個資料夾」
        throw Error{code::EntryBad, "bad entry: redirect path is an empty string"};
    }
    Spec s;
    try {
        s = split_hash(spec);
    } catch (const Error&) {
        throw Error{code::EntryBad, "bad entry: " + spec + ": # must be followed by /"};
    }
    // 照給的路徑、不 realpath（11-30）；找檔交給核心從 base 的 fd 照原字走（審查 M1、M2、L4：/proc/self/cwd 不會因為 cd 變意思、
    // 相對的從真正的目前目錄算、`a.json/` 與進不去的 `priv/..` 照核心的規矩失敗）。
    aos::Shown shown = aos::shown_walk(base.shown, base.fd, s.path);
    auto missing = [&](const std::string& p) {
        if (s.path.starts_with("/")) {
            return Error{code::EntryMissing, "entry not found: " + spec};
        }   // 11-10 晚 two-machines B08：相對的多印從哪算、解成什麼（$ref 進來的檔、轉向寫的相對路徑常算錯基準點）
        return Error{code::EntryMissing, "entry not found: " + spec + " (relative paths count from " + base.shown.str() + ": " + p + ")"};
    };
    // 拆成「所在的資料夾」＋「最後一段」：檔要留著它所在資料夾的 fd（之後 cd、讀 .env、exec 都從那裡）
    std::string dirpart = ".";
    std::string name = s.path;
    size_t slash = s.path.rfind('/');
    if (slash != std::string::npos) {
        dirpart = slash == 0 ? "/" : s.path.substr(0, slash);
        name = s.path.substr(slash + 1);
        if (name.empty()) {   // 尾巴是 /：一定要是資料夾（核心的規矩；`a.json/` 不是）
            name = ".";
        }
    }
    std::optional<aos::Dir> where = aos::open_dir(base, dirpart);
    if (!where) {
        throw open_failed(errno, shown.str(), missing(shown.str()));
    }
    Located out;
    struct stat st;
    int err = 0;
    if (fstatat(where->fd, name.c_str(), &st, 0) != 0) {
        err = errno;
    }
    if (err == 0 && S_ISDIR(st.st_mode)) {
        if (!s.pointer.empty()) {
            throw Error{code::EntryBad, "bad entry: a directory cannot take #/: " + spec};
        }
        std::optional<aos::Dir> d = aos::open_dir(*where, name);
        if (!d) {
            throw open_failed(errno, shown.str(), missing(shown.str()));
        }
        d->shown = shown;
        out.is_dir = true;
        out.dir = *d;
        return out;
    }
    if (err == 0 && S_ISREG(st.st_mode)) {
    } else if (!lexists_at(where->fd, name) && !has_extension(s.path) && is_file_at(where->fd, name + ".json")) {
        name += ".json";
        shown.parts.back() += ".json";
    } else {
        throw open_failed(err, shown.str(), missing(shown.str()));
    }
    where->shown = shown.parent();
    out.dir = *where;
    out.name = name;
    out.shown = shown.str();
    out.pointer = s.pointer;
    return out;
}

// 走進一層：設 AOS_CF／AOS_CD／AOS_CO、cd（fchdir 到那個 fd）、讀 .env（什麼都能設、含 AOS_*；已經 cd 過，改 AOS_CD 不會再 cd）、旗標蓋回。
// 走進那一刻 $AOS_ENTRY 是 `.env`＝那份 .env 是入口、不讀成環境。回 .env 設過的名字。
std::set<std::string> enter(const aos::Dir& dir, const std::string& cf, const Layer& layer) {
    std::string shown = dir.shown.str();
    setenv("AOS_CF", cf.c_str(), 1);
    setenv("AOS_CD", shown.c_str(), 1);
    setenv("AOS_CO", "", 1);
    if (fchdir(dir.fd) != 0) {
        throw Error{code::Internal, "cannot cd into " + shown + ": " + std::strerror(errno)};
    }
    std::set<std::string> names;
    if (entry_name() != ".env") {
        names = load_env(shown, layer.dotenv_override);
    }
    layer.apply();
    return names;
}

// 走過的資料夾：比身分（st_dev＋st_ino，走到時記下、不再 stat），不比字面（捷徑、`..` 留著）。
void mark(std::vector<aos::Id>& visited, const aos::Dir& dir) {
    for (const aos::Id& seen : visited) {
        if (seen == dir.id) {
            throw Error{code::EntryBad, "bad entry: directory loop: " + dir.shown.str()};
        }
    }
    visited.push_back(dir.id);
}

}  // namespace

Found hop(const std::string& spec, const aos::Dir& base, const std::string& ws_flag, bool dotenv_override, Chain& chain,
          std::string& cwd_ws) {
    Layer layer;
    layer.dotenv_override = dotenv_override;
    layer.flag_ws = !(ws_flag == "-" || ws_flag.empty());
    bool from_cwd = false;
    std::string ws = check_ws(ws_flag, cwd_ws, from_cwd);
    if (from_cwd) {
        cwd_ws = ws;
    }
    layer.ws = ws;
    Located loc = locate(spec, base);
    setenv("AOS_WS", ws.c_str(), 1);   // proto8 在 setup_stack 裡 export；proto9 沒有 stack，同一個時間點在這裡做

    aos::Dir d = loc.dir;
    std::string name = loc.name;
    std::string f = loc.shown;
    std::set<std::string> names;
    if (loc.is_dir) {
        names = enter(d, d.shown.str(), layer);
        std::vector<aos::Id> visited{d.id};
        while (name.empty()) {
            std::string want = entry_name();
            std::vector<std::string> parts;   // 空的段不算（尾巴的 /、//）；全是 /＝.
            size_t i = 0;
            while (i <= want.size()) {
                size_t j = want.find('/', i);
                if (j == std::string::npos) {
                    j = want.size();
                }
                if (j > i) {
                    parts.push_back(want.substr(i, j - i));
                }
                i = j + 1;
            }
            if (parts.empty()) {
                parts.push_back(".");
            }
            for (size_t k = 0; k + 1 < parts.size(); ++k) {   // 多段的 $AOS_ENTRY（例 sub/run）：沿路的資料夾都走進去（由外到內）
                std::optional<aos::Dir> nxt = aos::open_dir(d, parts[k]);
                if (!nxt) {
                    int e = errno;
                    if (e == EMFILE || e == ENFILE || e == ENOMEM) {
                        throw open_failed(e, join(d.shown.str(), parts[k]), Error{});
                    }
                    throw Error{code::EntryMissing, "entry not found: " + join(d.shown.str(), want) + " (" + join(d.shown.str(), parts[k]) + " is not a directory)"};
                }
                if (!(nxt->id == d.id)) {   // . 不算走進新資料夾；走回走過的（例 sub/../sub/run）＝繞圈
                    mark(visited, *nxt);
                    d = *nxt;
                    names = enter(d, d.shown.str(), layer);
                }
            }
            const std::string& last = parts.back();
            if (is_dir_at(d.fd, last)) {   // 挑到資料夾＝走進去，照當下的 $AOS_ENTRY 再挑
                std::optional<aos::Dir> nxt = aos::open_dir(d, last);
                if (!nxt) {
                    int e = errno;
                    if (e == EMFILE || e == ENFILE || e == ENOMEM) {
                        throw open_failed(e, join(d.shown.str(), last), Error{});
                    }
                    throw Error{code::EntryMissing, "entry not found: " + join(d.shown.str(), last) + " (" + std::strerror(e) + ")"};
                }
                mark(visited, *nxt);
                d = *nxt;
                names = enter(d, d.shown.str(), layer);
                continue;
            }
            std::string pick = last;
            if (!lexists_at(d.fd, pick)) {
                pick += ".json";
            }
            if (!is_file_at(d.fd, pick)) {
                throw Error{code::EntryMissing,
                            "entry not found: " + join(d.shown.str(), last) + " (no " + last + ".json either)"};
            }
            name = pick;   // 一段、不是 . 也不是 ..（那兩個是資料夾）：就在 d 裡
            f = join(d.shown.str(), pick);
        }
        if (names.count("AOS_CF") == 0) {
            setenv("AOS_CF", f.c_str(), 1);
        }
        // 11-30：入口檔是捷徑也不再 cd 到它指到的資料夾；照給的路徑，留在入口所在的資料夾（d）
    } else {
        names = enter(d, f, layer);
    }

    Classified c = classify(d, name, f, loc.pointer, chain, layer);
    const std::set<std::string>& last = c.read_env ? c.names : names;   // 只看最後讀的那一份自己設了沒（10-21 ideas § 7）
    if (last.count("AOS_CF") == 0) {
        setenv("AOS_CF", f.c_str(), 1);
    }
    if (last.count("AOS_CD") == 0) {
        setenv("AOS_CD", d.shown.str().c_str(), 1);
    }
    if (last.count("AOS_CO") == 0) {
        setenv("AOS_CO", c.at.c_str(), 1);
    }
    Found out;
    out.kind = c.kind;
    out.dir = d;
    out.name = name;
    out.file = f;
    out.doc = c.doc;
    return out;
}

}  // namespace aos::exec
