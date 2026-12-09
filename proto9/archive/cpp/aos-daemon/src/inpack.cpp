// inpack.cpp：start -in（在另一隻 proc 的包裡起）的設定檢查——uid、net、proc／dev、child 設定裡的路徑（parent 天空裡的）要在 parent 的 bind 上；天空表該有的 parent 那幾行。
#include "common.hpp"

#include <algorithm>

namespace d2 {

namespace {

bool under(const std::string& p, const std::string& top) {
    return top == "/" || p == top || (p.size() > top.size() && p.compare(0, top.size(), top) == 0 && p[top.size()] == '/');
}

// parent 天空裡的路徑 p → 外面的路徑（只給人看、與先擋掉明顯不行的；真正開來源是 spawn 進 parent 的 mount namespace 照它的樹開）：
// 看蓋在 p 上最上面的那個掛載——表照掛上的先後排，蓋住 p 的裡面「最後掛的」那個在最上面（後掛的 dst 比較短也一樣蓋住先掛的）。
// 是 bind 才換得過去：外面的路徑＝那個 bind 的 real 接上 p 剩下的部分。回 "" 或原因
std::string to_outer(const std::string& parent, const std::vector<Mount>& pm, const std::string& p, bool rw, std::string& outer) {
    int hit = -1;
    for (size_t i = 0; i < pm.size(); ++i)
        if (under(p, pm[i].dst)) hit = static_cast<int>(i);
    if (hit < 0) return p + " is nowhere in " + parent + "'s ns";
    const Mount& m = pm[hit];
    if (m.kind != "bind")
        return p + " is on " + parent + "'s " + (hit == 0 ? std::string("root tmpfs") : m.kind + " at " + m.dst) +
               " (only paths under its binds can be given to a proc started inside it)";
    if (m.real.empty()) return p + ": the bind at " + m.dst + " in " + parent + "'s ns has no recorded real path";
    if (rw && !m.rw) return p + " is read-only in " + parent + "'s ns (its bind at " + m.dst + "), so it cannot be rw inside it";
    std::string rest = p.substr(m.dst == "/" ? 0 : m.dst.size());
    outer = m.real == "/" ? (rest.empty() ? "/" : rest) : m.real + rest;
    return "";
}

}  // namespace

std::string inpack_config(const std::string& parent, const ProcConfig& pcfg, const std::vector<Mount>& pm,
                          const ProcConfig& child, ProcConfig& out, std::vector<Mount>& prows) {
    const std::string B = "ConfigBad ";
    if (child.uid != pcfg.uid && pcfg.uid != 0)
        return B + "uid " + std::to_string(child.uid) + ": a proc started inside " + parent + " (uid " + std::to_string(pcfg.uid) +
               ") must have the same uid (only a uid-0 parent may hold other uids)";
    if (child.net == "host" && pcfg.net != "host")
        return B + "net host: " + parent + " has its own network namespace (net none), so a proc inside it cannot have the host's";
    // 網路 proc 那一套不進包裡（【擬】）：放寬的 Landlock、tun、向網路 proc 要 netns 都只給頂層的；包裡的照舊跟 parent 的網路走
    if (child.net == "proc") return B + "net {\"proc\": …}: a proc started inside " + parent + " uses " + parent + "'s network; leave net out";
    // 審查 F3：網路 proc（"role": "net"）不在包裡起、也不當 parent（有沒有 scoped 都一樣）
    if (child.role == "net" || child.landlock_scoped) return B + "a net proc (\"role\": \"net\") cannot be started inside another";
    if (pcfg.role == "net" || pcfg.landlock_scoped) return B + parent + " is a net proc (\"role\": \"net\"); procs cannot be started inside it";
    // proc、dev 只在 parent 也有時給（新開的 proc 看得到整個 daemon 的 PID namespace、dev 給五個裝置檔：parent 沒有就是多給）。
    // tmpfs 照給：一塊新的空 tmpfs 碰不到誰的檔，頁算在 child 的 cgroup（在 parent 的底下）
    for (const auto& e : child.ns)
        if (e.kind == "proc" || e.kind == "dev") {
            bool has = false;
            for (const auto& m : pm) has = has || m.kind == e.kind;
            if (!has) return B + e.kind + " at " + e.dst + ": " + parent + " has no " + e.kind + " in its ns, so a proc started inside it cannot have one";
        }
    // stdout、stderr 也是 parent 天空裡的路徑，要落在它可寫的 bind 或它的 tmpfs 上（spawn 在 parent 的 mount namespace 裡、用它的
    // uid 開，parent 寫不了的地方就開不了）
    for (const std::string* o : {&child.stdout_path, &child.stderr_path}) {
        if (o->empty()) continue;
        int top = -1;
        for (size_t i = 1; i < pm.size(); ++i)
            if (under(*o, pm[i].dst)) top = static_cast<int>(i);
        std::string ignored;
        if (top >= 0 && pm[top].kind == "tmpfs") continue;
        if (std::string err = to_outer(parent, pm, *o, true, ignored); !err.empty())
            return B + (o == &child.stdout_path ? "stdout " : "stderr ") + err;
    }
    out = child;
    out.ns.clear();
    // 1. parent 的天空：spawn 把 parent 整棵掛載樹複製過來（遮罩、子掛載在它們真的在的地方）；這裡只排天空表該有的行
    prows.clear();
    std::vector<std::string> tmpfs_at;
    for (size_t i = 1; i < pm.size(); ++i) {
        const Mount& m = pm[i];
        if (m.by == "daemon" || m.kind == "aos" || m.kind == "cgroup") continue;   // init 的 daemon 目錄、cgroup 夾：spawn 卸掉
        Mount r = m;
        r.by = "parent";
        r.from_parent = true;
        prows.push_back(r);
        if (m.kind == "tmpfs" && std::find(tmpfs_at.begin(), tmpfs_at.end(), m.dst) == tmpfs_at.end()) tmpfs_at.push_back(m.dst);
    }
    for (const auto& d : tmpfs_at) {   // parent 的 tmpfs 上面各蓋一塊新的空 tmpfs（內容不分給 child）
        Mount r{"tmpfs", "-", d, true};
        r.by = "parent";
        r.from_parent = true;
        prows.push_back(r);
    }
    // 2. child 自己的：bind 的 src、overlay 的 lower 是 parent 天空裡的路徑（spawn 在 parent 的 mount namespace 裡開）
    for (const auto& e : child.ns) {
        NsEntry n = e;
        if (e.kind == "bind") {
            if (std::string err = to_outer(parent, pm, e.src, e.rw, n.src); !err.empty()) return B + "bind src " + err;
            n.in_src = e.src;
            n.real = n.src;
            if (!e.beneath.empty()) {
                std::string ob;
                if (std::string err = to_outer(parent, pm, e.beneath, false, ob); !err.empty()) return B + "bind beneath " + err;
                n.beneath = ob;
            }
        } else if (e.kind == "overlay") {
            n.lower.clear();
            for (const auto& l : e.lower) {
                std::string o;
                if (std::string err = to_outer(parent, pm, l, false, o); !err.empty()) return B + "overlay lower " + err;
                n.lower.push_back(o);
            }
            n.in_lower = e.lower;
            n.real_lower = n.lower;
        }
        out.ns.push_back(n);
    }
    return "";
}

}  // namespace d2
