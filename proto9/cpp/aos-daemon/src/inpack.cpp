// inpack.cpp：start -in（在另一隻 proc 的包裡起）的設定——parent 的天空照它量到的掛載表重放，child 設定裡的路徑（parent 天空裡的）換成外面的路徑。
#include "common.hpp"

namespace d2 {

namespace {

bool under(const std::string& p, const std::string& top) {
    return top == "/" || p == top || (p.size() > top.size() && p.compare(0, top.size(), top) == 0 && p[top.size()] == '/');
}

// parent 天空裡的路徑 p → 外面的路徑：看蓋在 p 上最上面的那個掛載（dst 最長的；同一個位置取後掛的）。是 bind 才換得過去：
// 外面的路徑＝那個 bind 的 real 接上 p 剩下的部分，beneath＝那個 real（從它往下開，symlink 帶不出去）。回 "" 或原因
std::string to_outer(const std::string& parent, const std::vector<Mount>& pm, const std::string& p, bool rw,
                     std::string& outer, std::string& beneath) {
    int hit = -1;
    for (size_t i = 0; i < pm.size(); ++i)
        if (under(p, pm[i].dst) && (hit < 0 || pm[i].dst.size() >= pm[hit].dst.size())) hit = static_cast<int>(i);
    if (hit < 0) return p + " is nowhere in " + parent + "'s ns";
    const Mount& m = pm[hit];
    if (m.kind != "bind")
        return p + " is on " + parent + "'s " + (hit == 0 ? std::string("root tmpfs") : m.kind + " at " + m.dst) +
               " (only paths under its binds can be given to a proc started inside it)";
    if (m.real.empty()) return p + ": the bind at " + m.dst + " in " + parent + "'s ns has no recorded real path";
    if (rw && !m.rw) return p + " is read-only in " + parent + "'s ns (its bind at " + m.dst + "), so it cannot be rw inside it";
    std::string rest = p.substr(m.dst == "/" ? 0 : m.dst.size());
    outer = m.real == "/" ? (rest.empty() ? "/" : rest) : m.real + rest;
    beneath = m.real;
    return "";
}

}  // namespace

std::string inpack_config(const std::string& parent, const ProcConfig& pcfg, const std::vector<Mount>& pm,
                          const ProcConfig& child, ProcConfig& out) {
    const std::string B = "ConfigBad ";
    if (child.uid != pcfg.uid && pcfg.uid != 0)
        return B + "uid " + std::to_string(child.uid) + ": a proc started inside " + parent + " (uid " + std::to_string(pcfg.uid) +
               ") must have the same uid (only a uid-0 parent may hold other uids)";
    if (child.net == "host" && pcfg.net != "host")
        return B + "net host: " + parent + " has its own network namespace (net none), so a proc inside it cannot have the host's";
    // 網路 proc 那一套不進包裡（【擬】）：放寬的 Landlock、tun、向網路 proc 要 netns 都只給頂層的；包裡的照舊跟 parent 的網路走
    if (child.net == "proc") return B + "net {\"proc\": …}: a proc started inside " + parent + " uses " + parent + "'s network; leave net out";
    if (child.landlock_scoped) return B + "locks.landlock \"scoped\" is not for a proc started inside another";
    if (pcfg.landlock_scoped) return B + parent + " has locks.landlock \"scoped\" (a net proc); procs cannot be started inside it";
    out = child;
    out.ns.clear();
    // 1. parent 的天空：照它的設定順序（symlink 要在對的位置），掛載用量到的那張表（跑的時候卸掉的就不在；bind、overlay 用 real）
    std::vector<bool> used(pm.size(), false);
    if (!used.empty()) used[0] = true;   // 根：child 自己開一塊新的
    auto take = [&](const std::string& kind, const std::string& dst) {
        for (size_t i = 1; i < pm.size(); ++i)
            if (!used[i] && pm[i].kind == kind && pm[i].dst == dst && pm[i].by != "mount" && pm[i].by != "daemon") {
                used[i] = true;
                return static_cast<int>(i);
            }
        return -1;
    };
    auto bind_of = [&](const Mount& m) -> std::string {
        if (m.real.empty()) return B + "the bind at " + m.dst + " in " + parent + "'s ns has no recorded real path";
        NsEntry n;
        n.kind = "bind";
        n.src = n.beneath = m.real;
        n.dst = m.dst;
        n.rw = m.rw;
        n.pinned = true;
        n.by = "parent";
        out.ns.push_back(n);
        return "";
    };
    for (const auto& e : pcfg.ns) {
        NsEntry n = e;
        n.by = "parent";
        if (e.kind == "symlink") {
            out.ns.push_back(n);
            continue;
        }
        int i = take(e.kind, e.dst);
        if (i < 0) continue;   // 跑的時候卸掉了
        const Mount& m = pm[i];
        if (e.kind == "bind") {
            if (std::string err = bind_of(m); !err.empty()) return err;
        } else if (e.kind == "overlay") {
            if (m.real_lower.size() != m.lower.size())
                return B + "the overlay at " + m.dst + " in " + parent + "'s ns has no recorded real paths";
            n.lower = n.lower_beneath = m.real_lower;
            out.ns.push_back(n);
        } else {
            // tmpfs（重開一塊空的：內容分不過來）、proc、dev（裡面的裝置檔 plan_mounts 再加）
            if (e.kind == "dev")
                for (const char* d : DEV_NODES) take("bind", e.dst + "/" + d);
            n.tun = false;
            out.ns.push_back(n);
        }
    }
    for (size_t i = 1; i < pm.size(); ++i)   // 跑的時候 ctl mount 掛上的
        if (!used[i] && pm[i].by == "mount" && pm[i].kind == "bind")
            if (std::string err = bind_of(pm[i]); !err.empty()) return err;
    // 2. child 自己的：bind 的 src（與 beneath）、overlay 的 lower 是 parent 天空裡的路徑
    for (const auto& e : child.ns) {
        NsEntry n = e;
        if (e.kind == "bind") {
            std::string b;
            if (std::string err = to_outer(parent, pm, e.src, e.rw, n.src, b); !err.empty()) return B + "bind src " + err;
            n.beneath = b;
            n.pinned = true;
            if (!e.beneath.empty()) {
                std::string ob, obb;
                if (std::string err = to_outer(parent, pm, e.beneath, false, ob, obb); !err.empty()) return B + "bind beneath " + err;
                if (obb != b) return B + "bind beneath " + e.beneath + " is not on the same bind of " + parent + "'s ns as src " + e.src;
                n.beneath = ob;
            }
        } else if (e.kind == "overlay") {
            n.lower.clear();
            for (const auto& l : e.lower) {
                std::string o, b;
                if (std::string err = to_outer(parent, pm, l, false, o, b); !err.empty()) return B + "overlay lower " + err;
                n.lower.push_back(o);
                n.lower_beneath.push_back(b);
            }
        }
        out.ns.push_back(n);
    }
    return "";
}

}  // namespace d2
