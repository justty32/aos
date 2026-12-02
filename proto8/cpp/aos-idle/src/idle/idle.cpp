// idle.cpp：【aos-idle】這一拍要不要跑（說明與判斷順序見 aos/idle.hpp）。只讀 stat、資料夾名字與幾個小 JSON，不改任何檔（記號由 main 寫）。
#include "aos/idle.hpp"
#include "aos/util/files.hpp"

#include <cerrno>
#include <cstdio>
#include <ctime>
#include <sys/stat.h>
#include <unistd.h>

namespace aos::idle {

namespace {

std::string at(const Options& o, const std::string& rel) {
    return join(o.stack, rel);
}

// 檔的記號：[ino, size, mtime_ns, ctime_ns]；不在＝null（同 Python hook_clock._stamp）
Json stamp(const std::string& path) {
    struct stat st;
    if (::stat(path.c_str(), &st) != 0) {
        return Json();
    }
    Json a = Json::array();
    a.push_back(static_cast<long long>(st.st_ino));
    a.push_back(static_cast<long long>(st.st_size));
    a.push_back(static_cast<long long>(st.st_mtim.tv_sec) * 1000000000LL + st.st_mtim.tv_nsec);
    a.push_back(static_cast<long long>(st.st_ctim.tv_sec) * 1000000000LL + st.st_ctim.tv_nsec);
    return a;
}

// 信箱一格裡的信（. 開頭的不算）；資料夾不在＝-1
int letters(const std::string& dir) {
    if (!is_dir(dir)) {
        return -1;
    }
    int n = 0;
    for (const auto& name : names_in(dir)) {
        if (!name.empty() && name[0] != '.') {
            ++n;
        }
    }
    return n;
}

// 這次 loop 是誰：state.json 的 [boot_id, pid, started_at_ticks]（同 hook_clock._loop_run）；讀不懂＝null
Json loop_run(const Options& o) {
    auto doc = read_json(at(o, "state.json"));
    if (!doc || !doc->is_object()) {
        return Json();
    }
    Json a = Json::array();
    for (const char* k : {"boot_id", "pid", "started_at_ticks"}) {
        a.push_back(doc->contains(k) ? (*doc)[k] : Json());
    }
    return a;
}

// 時鐘檔的數字（同 hook_clock._read_cycle：去前後空白、空＝0、十進位）；讀不懂＝-1
long long read_cycle(const std::string& path) {
    int err = 0;
    auto text = read_file(path, err);
    if (!text) {
        return -1;
    }
    std::string t = *text;
    size_t b = t.find_first_not_of(" \t\r\n"), e = t.find_last_not_of(" \t\r\n");
    if (b == std::string::npos) {
        return 0;
    }
    t = t.substr(b, e - b + 1);
    if (t.size() > 18) {
        return -1;
    }
    long long n = 0;
    for (char c : t) {
        if (c < '0' || c > '9') {
            return -1;
        }
        n = n * 10 + (c - '0');
    }
    return n;
}

// on_clock 到了沒、hook 清單變了沒（讀 Python 寫的摘要）；回空字串＝都沒有
std::string clock_reason(const Options& o, const Json& loop) {
    auto doc = read_json(at(o, next_name));
    if (!doc || !doc->is_object()) {
        return "no on_clock summary";
    }
    if (!doc->contains("loop") || (*doc)["loop"] != loop) {
        return "on_clock summary from another loop run";
    }
    const Json& clocks = (*doc)["clocks"];
    if (!clocks.is_array()) {
        return "on_clock summary unreadable";
    }
    for (const auto& c : clocks) {
        if (!c.is_object() || !c.contains("clock") || !c["clock"].is_string() || !c.contains("due") || !c["due"].is_number_integer()) {
            return "on_clock summary unreadable";
        }
        long long cycle = read_cycle(c["clock"].get<std::string>());
        if (cycle < 0) {
            return "clock unreadable";
        }
        if (cycle >= c["due"].get<long long>()) {
            return "on_clock hook due";
        }
    }
    const Json& lists = (*doc)["lists"];
    if (!lists.is_object()) {
        return "on_clock summary unreadable";
    }
    for (auto it = lists.begin(); it != lists.end(); ++it) {
        if (stamp(it.key()) != it.value()) {
            return "hook list changed";
        }
    }
    return "";
}

// 同 cooldown.parse：只認 %Y-%m-%dT%H:%M:%SZ；回 epoch 秒，不是＝-1
long long parse_until(const std::string& s) {
    struct tm tm = {};
    const char* end = strptime(s.c_str(), "%Y-%m-%dT%H:%M:%SZ", &tm);
    if (end == nullptr || *end != '\0') {
        return -1;
    }
    return static_cast<long long>(timegm(&tm));
}

bool count_ok(const Json& rec, const char* key) {
    if (!rec.contains(key)) {
        return true;   // 沒寫＝0
    }
    const Json& v = rec[key];
    return v.is_number_integer() && !v.is_boolean() && v.get<long long>() >= 0;
}

// 冷卻三態（同 cooldown.read／state 的認法：壞了＝沒有）："none"、"cooling"、"due"
std::string cooldown_state(const Options& o) {
    auto rec = read_json(at(o, "cooldown.json"));
    if (!rec || !rec->is_object() || !rec->contains("until") || !(*rec)["until"].is_string()) {
        return "none";
    }
    long long until = parse_until((*rec)["until"].get<std::string>());
    if (until < 0 || !count_ok(*rec, "failures") || !count_ok(*rec, "dropped")) {
        return "none";
    }
    return o.now_ms < until * 1000 ? "cooling" : "due";
}

std::string trimmed_first_line(const std::string& path, bool& found) {
    int err = 0;
    auto text = read_file(path, err);
    found = text.has_value();
    if (!text) {
        return "";
    }
    std::string t = text->substr(0, text->find('\n'));
    size_t b = t.find_first_not_of(" \t\r"), e = t.find_last_not_of(" \t\r");
    return b == std::string::npos ? "" : t.substr(b, e - b + 1);
}

Verdict run(const std::string& why, const Json& memo) {
    Verdict v;
    v.skip = false;
    v.why = why;
    v.memo = memo;
    return v;
}

}  // namespace

Verdict decide(const Options& o) {
    Json loop = loop_run(o);
    Json sig = Json::object();
    std::string cool = o.kind == Kind::eca ? cooldown_state(o) : "";
    if (o.kind == Kind::eca) {
        sig["cooldown"] = cool == "cooling" ? Json("none") : Json(cool);   // 冷卻中的拍不放行、不記；到了（due）跟沒有（none）不同＝放行一次
        sig["retry.json"] = stamp(at(o, "retry.json"));
    } else {
        sig["compact.json"] = stamp(at(o, "compact.json"));
    }
    sig["goal.json"] = stamp(at(o, "goal.json"));
    sig["history.jsonl"] = stamp(at(o, "history.jsonl"));
    Json memo = Json::object();
    memo["loop"] = loop;
    memo["passed_at_ms"] = o.now_ms;
    memo["sig"] = sig;

    auto old = read_json(at(o, memo_name));
    if (loop.is_null()) {
        return run("no state.json to tell the loop run", memo);
    }
    if (!old || !old->is_object() || !old->contains("loop") || (*old)["loop"] != loop) {
        return run("first round of this loop run", memo);
    }
    if (o.kind == Kind::fsm) {
        bool found = false;
        std::string stage = trimmed_first_line(at(o, "stage.txt"), found);
        if (!found || stage != o.idle_stage) {
            return run("stage is " + (found ? (stage.empty() ? std::string("empty") : stage) : std::string("unknown")), memo);
        }
    }
    for (const char* box : {"queue/tmp", "queue/new", "queue/cur"}) {
        if (!is_dir(at(o, box))) {
            return run(std::string(box) + " missing", memo);
        }
    }
    std::string clk = clock_reason(o, loop);
    if (!clk.empty()) {
        return run(clk, memo);
    }
    if (cool == "cooling") {
        Verdict v = run("cooling down", memo);
        v.skip = true;
        return v;
    }
    if (letters(at(o, "queue/new")) > 0 || letters(at(o, "queue/cur")) > 0) {
        return run("letters waiting", memo);
    }
    if (o.kind == Kind::eca && !sig["retry.json"].is_null()) {
        return run("retry.json waiting", memo);
    }
    const Json& passed = (*old).contains("passed_at_ms") ? (*old)["passed_at_ms"] : Json();
    if (o.max_skip_ms > 0 && (!passed.is_number_integer() || o.now_ms - passed.get<long long>() >= o.max_skip_ms)) {
        return run("max skip time reached", memo);
    }
    if (!old->contains("sig") || (*old)["sig"] != sig) {
        return run("files changed since the last run", memo);
    }
    Verdict v = run("nothing new", memo);
    v.skip = true;
    return v;
}

std::string write_memo(const Options& o, const Json& memo) {
    std::string path = at(o, memo_name);
    std::string tmp = at(o, std::string(".") + memo_name + "." + std::to_string(getpid()) + ".tmp");
    auto bad = write_text(path, dumps(memo) + "\n", tmp);
    if (bad) {
        return "cannot write " + path;
    }
    return "";
}

}  // namespace aos::idle
