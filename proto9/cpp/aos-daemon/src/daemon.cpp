// daemon.cpp：daemon 本體——PID namespace 的 1 號；擺出資訊與工具的目錄、住進只有它的小世界、起 init（有設定的話）、收屍、照工具檔的指令做事。
#include "common.hpp"
#include "entry.hpp"

#include "aos/procfs.hpp"

#include <cerrno>
#include <algorithm>
#include <condition_variable>
#include <csignal>
#include <cstdio>
#include <cstring>
#include <deque>
#include <fcntl.h>
#include <functional>
#include <grp.h>
#include <linux/landlock.h>
#include <map>
#include <memory>
#include <mutex>
#include <poll.h>
#include <sched.h>
#include <sys/eventfd.h>
#include <sys/mount.h>
#include <sys/prctl.h>
#include <sys/signalfd.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>

namespace d2 {

namespace pf = aos::procfs;

namespace {

struct Proc {
    ProcConfig cfg;
    bool init = false;
    Spawned sp;
    bool alive = true;
    int code = -1, sig = 0;
    std::string started_at, ended_at = "-";
    std::weak_ptr<Proc> parent;   // start -in 時的那隻（它的包）；空＝不在別人的包裡
    std::string parent_name;
    // net {"proc"} 的那隻：起的時候網路 proc 的名字與 uid（它的 netns 屬於那個 uid 開的 user namespace）；-1＝不是。
    // 在它的包裡起的都在同一個 netns，uid 不能是這個（審查 F1）
    std::string netproc;
    int netproc_uid = -1;
};

// 表：名字 → 那隻。資訊目錄的 procs/<名>/ 是真的夾，放上表時建、從表上拿掉時連同底下整個拿掉（aos-procfs 的 remove_tree）。
struct State {
    std::mutex mu;
    std::map<std::string, std::shared_ptr<Proc>> procs;
    int init_restarts = 0;
    std::deque<double> deaths;   // init 死的時間（monotonic）
    std::string init_last_exit = "-";
    std::string init_gone;       // 非空＝到了重起上限、on_restart_limit stay：init 不再起（原因）
};

State S;
Options O;
ProcConfig ICFG;         // init 的設定；HAS_INIT false 時沒用
bool HAS_INIT = false;
pf::Fs* FS = nullptr;
pf::Ctl* CTL = nullptr;
pf::Events* EV = nullptr;   // 事件流 events（daemon 目錄裡；mount 之前擺好，之後一直在）
// 放上表／拿掉時「表」與「目錄」一起改：主執行緒（start、init 重起）與做事的線（forget）不會交錯。
// 回答的線（Producer）不拿它，所以拿著它跟核心講話（remove_tree 的通知）不會卡住回答的線。
std::mutex DIR_MU;
long seq = 0;            // cgroup 夾名的流水號，只在主執行緒動
std::string started_at;
int EFD = -1;
bool gone = false;       // FUSE 連線斷了
// 收到結束訊號後、等 init 自己結束的那段（exit_grace）：只在主執行緒動
bool stopping = false;
double stop_deadline = 0;   // monotonic
std::string stop_why;
pid_t last_init_pid = 0;    // 最近一次死掉的 init 在這一層的 PID（它死前送的停止訊號可能在收屍之後才讀到）；只在主執行緒動
std::vector<std::string> cg_later;   // 刪不掉、之後再刪的 cgroup 夾（起不來的那隻卡著沒走）；只在主執行緒動

// 小世界墊在哪組（換根前）
const char* const SMALL = "/proc";
const char* const SMALL_AOS = "/proc/aos";
const char* const SMALL_CG = "/proc/cgroup";

// ctl 的指令（aos/procctl 宣告的 commands 照這張寫；12-01 從 aos/ctl/commands 搬過去【擬】）
const char* const COMMANDS = "start kill mount umount forget restart-init";

// 做事的線把要 fork／收屍的事交給主執行緒（只有主執行緒 fork 與 waitpid）
struct Request {
    std::function<std::string()> fn;
    std::mutex m;
    std::condition_variable cv;
    bool started = false;     // 主執行緒拿去做了
    bool cancelled = false;   // 等太久、寫的人已經拿到失敗：主執行緒之後輪到它也不做
    bool done = false;
    std::string result;
};
std::mutex RQ_MU;
std::deque<std::shared_ptr<Request>> RQ;

void wake() {
    uint64_t one = 1;
    if (write(EFD, &one, sizeof one) < 0) {}
}

std::string on_main(std::function<std::string()> fn) {
    auto r = std::make_shared<Request>();
    r->fn = std::move(fn);
    {
        std::lock_guard<std::mutex> g(RQ_MU);
        RQ.push_back(r);
    }
    wake();
    // 60 秒內主執行緒還沒拿去做（前面排著別的事）：標成取消、回失敗，之後輪到它也不做（不會「回報失敗、proc 卻起來了」）。
    // 已經拿去做了就等它做完（做的事自己都有逾時：起一隻最多約 20 秒、掛卸約 11 秒）
    std::unique_lock<std::mutex> lk(r->m);
    if (!r->cv.wait_for(lk, std::chrono::seconds(60), [&] { return r->done || r->started; })) {
        r->cancelled = true;
        return "Timeout the main thread did not take the command within 60 s (cancelled, not done)";
    }
    r->cv.wait(lk, [&] { return r->done; });
    return r->result;
}

// 事件流 events 推一則：「<時間> <文字>」（庫在前面加序號）。任何執行緒都能叫，只碰記憶體、不阻塞。
// 文字只放名字、ns PID、訊號、退出碼這種短的東西：不放 env、設定內容、設定檔路徑、主機路徑（README「事件流 events」的表）
void event(const std::string& text) {
    if (EV) EV->push(iso_now() + " " + text);
}

std::string exit_text(const Proc& p) {
    if (p.alive) return "-";
    if (p.sig) return "signal " + std::to_string(p.sig) + " " + signal_name(p.sig);
    return "code " + std::to_string(p.code);
}

std::string join(const std::vector<std::string>& v) {
    std::string s;
    for (const auto& x : v) s += x + "\n";
    return s;
}

// procs/<名>/ 的資訊檔（內容在回答的線上產生：只讀記憶體）。每個檔抓著那隻的 shared_ptr，夾拿掉時跟著放
void make_proc_nodes(const std::shared_ptr<Proc>& proc) {
    std::string d = "procs/" + proc->cfg.name;
    FS->add_dir(d);
    auto add = [&](const char* file, std::function<std::string(const Proc&)> f) {
        FS->add_text(d + "/" + file, [proc, f] {
            std::lock_guard<std::mutex> g(S.mu);
            return f(*proc);
        });
    };
    add("name", [](const Proc& p) { return p.cfg.name + "\n"; });
    add("pid", [](const Proc& p) {
        return "ns: " + std::to_string(p.sp.pid) + "\nhost: " + std::to_string(p.sp.host_pid) + "\n";
    });
    add("state", [](const Proc& p) { return std::string(p.alive ? "alive\n" : "dead\n"); });
    add("exit", [](const Proc& p) { return exit_text(p) + "\n"; });
    add("started_at", [](const Proc& p) { return p.started_at + "\n"; });
    add("ended_at", [](const Proc& p) { return p.ended_at + "\n"; });
    add("ns", [](const Proc& p) { return p.sp.ns; });
    add("ns.json", [](const Proc& p) { return p.sp.ns_json; });
    add("ns_check", [](const Proc& p) { return p.sp.ns_check + "\n"; });
    add("uid", [](const Proc& p) {
        long host = p.cfg.uid == 0 ? W.host_uid : W.subuid_start + p.cfg.uid - 1;
        return "ns: " + std::to_string(p.cfg.uid) + "\nhost: " + std::to_string(host) + "\n";
    });
    add("locks", [](const Proc& p) { return join(p.sp.locks); });
    add("config", [](const Proc& p) { return p.cfg.path + "\n"; });
    if (!proc->parent_name.empty()) add("parent", [](const Proc& p) { return p.parent_name + "\n"; });
    // 相對連結：小世界裡是 /aos/procs/<名>/ → /cgroup/…；init 的天空把 cgroup 夾放在 daemon_path 旁邊的 cgroup，所以兩邊都通
    if (!proc->sp.cgroup.empty()) FS->add_symlink(d + "/cgroup", "../../../cgroup/" + proc->sp.cgroup);
    // 介面宣告（aoslua）：這個夾符合 aos/proc；靜態空檔。夾叫 .aos、裡面的名字不加 __（pi沙箱-1127「定了的」第 3 條；舊寫法 __meta/__interfaces 改名了）
    // 12-01 起宣告夾叫 .aos/decl（proto9 spec 第一節）；舊名 .aos/interfaces 這一版還留一個指到 decl 的 symlink（OLD_DECL）
    FS->add_dir(d + "/.aos");
    FS->add_dir(d + "/.aos/decl");
    FS->add_dir(d + "/.aos/decl/aos");
    FS->add_text(d + "/.aos/decl/aos/proc", [] { return std::string(); });
    FS->add_symlink(d + "/" + OLD_DECL, "decl");
    // 入口（T3，11-30【擬】；12-01 搬到 .aos/kernel/exec）：procs/<名>/.aos/kernel/exec CMD＝在它的包裡起 CMD（start -in）；說明
    entry_proc_nodes(*FS, d);
}

// 主執行緒：放進表、擺出 procs/<名>/
void put_proc(const std::shared_ptr<Proc>& p) {
    std::lock_guard<std::mutex> dg(DIR_MU);
    {
        std::lock_guard<std::mutex> g(S.mu);
        S.procs[p->cfg.name] = p;
    }
    try {
        make_proc_nodes(p);
    } catch (const std::exception& e) {
        // 表跟目錄一起改，照理不會撞名；真的撞了就記下來，表上照樣有它（kill、forget 照常）
        log("procs/" + p->cfg.name + "/ not made: " + e.what());
    }
}

// 從表上拿掉（任何執行緒，回答的線除外），連同 procs/<名>/；only 非空時只在表上的還是它才拿。回它的 cgroup 夾名
std::string drop_proc(const std::string& name, const Proc* only = nullptr) {
    std::lock_guard<std::mutex> dg(DIR_MU);
    std::string cg;
    {
        std::lock_guard<std::mutex> g(S.mu);
        auto it = S.procs.find(name);
        if (it == S.procs.end() || (only && it->second.get() != only)) return "";
        cg = it->second->sp.cgroup;
        S.procs.erase(it);
    }
    if (!FS->remove_tree("procs/" + name)) log("procs/" + name + "/ was not there to remove");
    // procs/<名>/ 拿掉之後才推：讀到這行再去看，那個夾已經不在了
    event("forget " + name);
    return cg;
}

std::shared_ptr<Proc> find(const std::string& name) {
    auto it = S.procs.find(name);
    return it == S.procs.end() ? nullptr : it->second;
}

// 表上在 top 包裡起的（孩子、孫子…），深的在前（拿著 S.mu 叫）
std::vector<std::shared_ptr<Proc>> descendants(const Proc* top) {
    std::vector<std::pair<int, std::shared_ptr<Proc>>> v;
    for (const auto& [n, q] : S.procs) {
        int depth = 0;
        for (auto up = q->parent.lock(); up; up = up->parent.lock()) {
            ++depth;
            if (up.get() == top) {
                v.emplace_back(depth, q);
                break;
            }
        }
    }
    std::stable_sort(v.begin(), v.end(), [](const auto& a, const auto& b) { return a.first > b.first; });
    std::vector<std::shared_ptr<Proc>> out;
    for (auto& [d, q] : v) out.push_back(q);
    return out;
}

std::string signal_proc(const Proc& p, int sig);

// 主執行緒。parent 非空＝start -in：在那隻的包裡起（它要活著；收屍也在主執行緒，所以這段裡它的 PID 不會讓給別人）
std::string start_proc(const ProcConfig& cfg0, bool init, const std::string& parent = "",
                       std::shared_ptr<StdioFds> stdio = nullptr) {
    ProcConfig cfg = cfg0;
    std::shared_ptr<Proc> pp;
    Inside in;
    if (init && !cfg.stdio.empty()) return "ConfigBad init cannot use stdio (it is for the entry, .aos/kernel/exec)";
    if (stdio)
        for (int i = 0; i < 3; ++i) in.stdio[i] = stdio->fd[i];
    {
        std::lock_guard<std::mutex> g(S.mu);
        if (find(cfg.name)) return "ProcExists " + cfg.name + " (forget it first if it is dead)";
        // net {"proc": X}：X 要活著、不是 init、uid ≥ 1、跟這隻不同 uid（同 uid＝這隻會是 X 那個 user namespace 的擁有者，
        // 對它拿到的 netns 有全部 caps）。收屍在主執行緒，所以 spawn 那段裡 X 的 PID 不會讓給別人
        if (cfg.net == "proc") {
            if (init) return "ConfigBad init cannot use net {\"proc\": …}";
            auto np = find(cfg.net_proc);
            if (!np) return "ProcUnknown net proc " + shown_word(cfg.net_proc);
            if (!np->alive) return "NetProcDead " + cfg.net_proc + " is not running";
            if (np->init) return "ConfigBad init cannot be a net proc";
            if (np->cfg.uid < 1) return "ConfigBad net proc " + cfg.net_proc + " runs as uid 0; a net proc needs a uid of 1 or more";
            // 審查 F3：只認設定寫了 "role": "net" 的（普通 proc 的 socket 一個字都不送）
            if (np->cfg.role != "net")
                return "ConfigBad " + cfg.net_proc + " has no \"role\": \"net\" in its config, so it cannot be a net proc";
            if (np->cfg.uid == cfg.uid)
                return "ConfigBad uid " + std::to_string(cfg.uid) + " is the uid of net proc " + cfg.net_proc +
                       " (it would own the network namespace it gets); use another uid";
            in.netproc = cfg.net_proc;
            in.netproc_pid = np->sp.pid;
            in.netproc_uid = np->cfg.uid;
        }
        if (!parent.empty()) {
            pp = find(parent);
            if (!pp) return "ProcUnknown " + shown_word(parent);
            if (!pp->alive) return "ProcDead " + shown_word(parent) + " is not running";
            // 審查 F1：包（一層一層往上）裡有拿網路 proc 網路的，這隻會在同一個 netns；uid 跟那個網路 proc 一樣就擁有那個 netns 的
            // user namespace、對它有全部 caps。跟上面「拿網路的那隻自己不能同 uid」同一條規則
            for (auto q = pp; q; q = q->parent.lock())
                if (q->netproc_uid >= 0 && q->netproc_uid == cfg.uid)
                    return "ConfigBad uid " + std::to_string(cfg.uid) + " is the uid of net proc " + q->netproc + " (whose network namespace " +
                           q->cfg.name + " uses, and a proc started inside " + parent + " shares; it would own it); use another uid";
        }
    }
    if (!init && !cfg.daemon_access.empty())
        return "ConfigBad daemon_access is only read from init's config (\"init\" in the daemon config, or --init)";
    if (!init && !cfg.daemon_path.empty())
        return "ConfigBad daemon_path is only read from init's config (\"init\" in the daemon config, or --init)";
    if (pp) {
        // pp 的 cfg、sp.mounts 只在主執行緒換（ctl mount／umount 也經主執行緒），這裡讀不用鎖
        std::string bad = inpack_config(parent, pp->cfg, pp->sp.mounts, cfg0, cfg, in.parent_rows);
        if (!bad.empty()) return bad;
        in.parent = parent;
        in.parent_pid = pp->sp.pid;
        in.parent_uid = pp->cfg.uid;
        in.parent_mntns_dev = pp->sp.mntns_dev;
        in.parent_mntns_ino = pp->sp.mntns_ino;
        in.parent_root_mnt = pp->sp.root_mnt;
        in.parent_netns_dev = pp->sp.netns_dev;
        in.parent_netns_ino = pp->sp.netns_ino;
        in.cgroup = pp->sp.cgroup;
        in.seccomp = pp->sp.seccomp;
        if (pp->cfg.net != "host" &&
            (in.netfd = openat(W.procfd, (std::to_string(pp->sp.pid) + "/ns/net").c_str(), O_RDONLY | O_CLOEXEC)) < 0)
            return "StartFailed open the network namespace of " + parent + ": " + errstr(errno);
    }
    auto p = std::make_shared<Proc>();
    p->cfg = cfg;
    p->init = init;
    p->parent = pp;
    p->parent_name = parent;
    if (!in.netproc.empty()) {
        p->netproc = in.netproc;
        p->netproc_uid = in.netproc_uid;
    }
    std::string err = spawn(cfg, init, ++seq, p->sp, in);
    if (in.netfd >= 0) close(in.netfd);
    if (!err.empty()) {
        log("start " + cfg.name + " failed: " + err);
        return err;
    }
    p->started_at = iso_now();
    put_proc(p);
    // procs/<名>/ 擺好之後才推；收屍也在主執行緒，所以同一隻的 exit 一定在這行之後
    event("start " + cfg.name + " pid " + std::to_string(p->sp.pid) + (init ? " init" : "") + (parent.empty() ? "" : " in " + parent));
    log("started " + cfg.name + " (pid " + std::to_string(p->sp.pid) + ", host pid " + std::to_string(p->sp.host_pid) +
        (init ? ", init" : "") + (parent.empty() ? "" : ", inside " + parent) + ")");
    if (p->sp.ns_check != "ok") log("ns of " + cfg.name + " does not match its config: " + p->sp.ns_check);
    // 審查 L5（11-30【擬】）：入口交 fd 的那條連線開到它結束；連線斷了（入口被 SIGKILL、整個呼叫者沒了）而這隻還活著，就殺掉它
    // （跟 kill NAME KILL 一樣：整個包）。表上那筆照留（dead），要人 forget
    if (stdio && stdio->conn >= 0) {
        std::weak_ptr<Proc> w = p;
        std::string name = cfg.name;
        entry_watch(stdio->conn, [w, name] {
            auto q = w.lock();
            if (!q) return;
            std::lock_guard<std::mutex> g(S.mu);
            if (!q->alive) return;   // 拿著表的鎖：alive 的還沒被收，PID 沒讓給別人
            std::string err = signal_proc(*q, SIGKILL);
            log("the entry that started " + name + " is gone (its .aos/entry/stdio connection closed): " +
                (err.empty() ? "killed it" : "could not kill it: " + err));
            if (err.empty()) event("kill " + name + " signal 9 KILL");
        });
        stdio->conn = -1;
    }
    return "";
}

// 主執行緒：init 重起（自動重起與 restart-init）前，舊 init 的 cgroup 夾裡還有東西（它留下的孩子）就寫 cgroup.kill，
// 等到空（最多 INIT_KILL_WAIT 秒，monotonic），再刪夾（等於自動做一次 forget -k）。等不到空（卡在核心裡的）：記下來、之後再刪，
// 照樣重起。沒有 cgroup 時做不到（留下的孩子照跑，daemon 結束時一起收）
const double INIT_KILL_WAIT = 2;
void kill_old_init_cgroup(const std::string& cg) {
    if (cg.empty() || W.cgfd < 0) return;
    std::string ev = read_fd_at(W.cgfd, cg + "/cgroup.events");
    if (!ev.empty() && ev.find("populated 0") == std::string::npos) {
        int fd = openat(W.cgfd, (cg + "/cgroup.kill").c_str(), O_WRONLY | O_CLOEXEC);
        bool ok = fd >= 0 && write(fd, "1", 1) == 1;
        int e = errno;
        if (fd >= 0) close(fd);
        if (!ok) log("init restart: writing " + cg + "/cgroup.kill failed: " + errstr(e));
        else log("init restart: wrote cgroup.kill of the old init's cgroup " + cg + " (what it left behind)");
        double end = mono_now() + INIT_KILL_WAIT;
        for (;;) {
            ev = read_fd_at(W.cgfd, cg + "/cgroup.events");
            if (ev.empty() || ev.find("populated 0") != std::string::npos || mono_now() > end) break;
            usleep(10000);
        }
    }
    if (cg_rmtree(cg) == 0) return;
    cgroup_remove_later(cg);
}

// 主執行緒：init 重起前，舊 init（與在它包裡起的，那些也被上面的 cgroup.kill 或死時的連帶收掉了）從表上拿掉；回舊 init 的 cgroup 夾
std::string drop_init() {
    std::vector<std::string> sub;
    {
        std::lock_guard<std::mutex> g(S.mu);
        if (auto p = find(ICFG.name))
            for (const auto& q : descendants(p.get())) sub.push_back(q->cfg.name);
    }
    for (const auto& n : sub) drop_proc(n);
    return drop_proc(ICFG.name);
}

void rm_cgroup(const std::string& cg) {
    if (cg.empty() || W.cgfd < 0) return;
    int e = 0;
    for (int k = 0; k < 100; ++k) {
        if ((e = cg_rmtree(cg)) == 0) return;
        if (e != EBUSY) break;
        usleep(10000);
    }
    log("cgroup " + cg + " not removed: " + errstr(e));
}

// 主執行緒：記下來的 cgroup 夾再刪一次（每圈主循環；刪得掉或已經不在就拿掉）
void retry_cgroups() {
    std::erase_if(cg_later, [](const std::string& cg) {
        if (cg_rmtree(cg) == 0) {
            log("removed cgroup " + cg + " (left over from a failed start)");
            return true;
        }
        return false;
    });
}

[[noreturn]] void shutdown(int code, const std::string& why) {
    log("exiting (" + why + "), code " + std::to_string(code));
    // 事件流：最後一行，然後結束（等著的讀拿到這行再 EOF，cat 退 0）。原因不寫進去（可能帶路徑），在 log 裡。
    // 下面收掉的 proc 不再各推一行 exit。之後 _exit：還沒讀的那些下一次讀拿到核心的錯（ENOTCONN）
    event("daemon exiting code " + std::to_string(code));
    if (EV) EV->end();
    // 1 號一走，Linux 也會收掉整片；這裡先收、等完，好把 cgroup 夾清掉
    kill(-1, SIGKILL);
    double end = mono_now() + 5;
    while (mono_now() < end) {
        pid_t r = waitpid(-1, nullptr, WNOHANG);
        if (r < 0 && errno == ECHILD) break;
        if (r <= 0) usleep(5000);
    }
    std::vector<std::string> cgs;
    {
        std::lock_guard<std::mutex> g(S.mu);
        for (const auto& [n, p] : S.procs)
            if (!p->sp.cgroup.empty()) cgs.push_back(p->sp.cgroup);
    }
    cgs.insert(cgs.end(), cg_later.begin(), cg_later.end());
    for (const auto& c : cgs) rm_cgroup(c);
    _exit(code);
}

// init 死了（或起不來）：照起動參數做，判斷不在這裡以外
void init_died(const std::string& how, int as_code) {
    {
        std::lock_guard<std::mutex> g(S.mu);
        S.init_last_exit = how;
    }
    // 結束訊號後的寬限裡 init 結束了：不重起，不再等，收掉其餘的
    if (stopping) shutdown(0, stop_why + "; init " + how + " within the exit grace");
    if (!O.restart)
        shutdown(O.exit_code_own ? EXIT_INIT_EXITED : as_code,
                 "init " + how + ", on_init_exit exit" + (O.exit_code_own ? ", exit_code own" : ", exit_code init"));
    double now = mono_now();
    size_t n;
    {
        std::lock_guard<std::mutex> g(S.mu);
        S.deaths.push_back(now);
        while (!S.deaths.empty() && S.deaths.front() < now - O.restart_window) S.deaths.pop_front();
        n = S.deaths.size();
    }
    if (static_cast<int>(n) > O.restart_limit) {
        std::string why = "init died " + std::to_string(n) + " times within " + std::to_string(static_cast<int>(O.restart_window)) +
                          " s, more than --restart-limit " + std::to_string(O.restart_limit);
        if (!O.restart_limit_stay) shutdown(1, why);
        // on_restart_limit stay：不再起 init，daemon 與其他 proc 照跑；死掉的 init 留在表上（看得到 exit，要拿掉就 forget）
        {
            std::lock_guard<std::mutex> g(S.mu);
            S.init_gone = "restart limit reached: " + why + "; on_restart_limit stay";
        }
        log(why + "; on_restart_limit stay: not restarting it, the daemon keeps running without init");
        event("init-gone " + ICFG.name);
        return;
    }
    event("init-restart " + ICFG.name + " auto");
    kill_old_init_cgroup(drop_init());
    {
        std::lock_guard<std::mutex> g(S.mu);
        ++S.init_restarts;
    }
    log("restarting init " + ICFG.name + " (" + how + ")");
    std::string err = start_proc(ICFG, true);
    if (!err.empty()) init_died("failed to start: " + err, 1);
}

// 收屍：先用 waitid(WNOWAIT) 看是誰、拿表的鎖、才真的收（waitpid）並標成死的。kill 也拿同一把鎖送訊號，所以送的時候
// 表上 alive 的那隻一定還沒被收掉，PID 不會已經被放掉、讓給別人（小事 1）
void reap_all() {
    for (;;) {
        siginfo_t si{};
        if (waitid(P_ALL, 0, &si, WEXITED | WNOHANG | WNOWAIT) != 0 || si.si_pid == 0) break;
        pid_t pid = si.si_pid;
        int st = 0;
        std::shared_ptr<Proc> hit;
        bool reaped;
        {
            std::lock_guard<std::mutex> g(S.mu);
            reaped = waitpid(pid, &st, WNOHANG) == pid;   // 照理一定收得到（剛看到它是殭屍）；收不到就先不轉圈，下次再來
            for (const auto& [n, p] : S.procs)
                if (p->alive && p->sp.pid == pid) hit = p;
            if (reaped && hit) {
                hit->alive = false;
                hit->ended_at = iso_now();
                if (WIFSIGNALED(st)) hit->sig = WTERMSIG(st);
                else hit->code = WEXITSTATUS(st);
                // 拿著表的鎖、標成死的同時推：forget 要先在同一把鎖底下看到它死了，所以 forget 那行一定在 exit 之後；
                // 讀到這行再去讀 procs/<名>/state 也要等這把鎖，一定是 dead。push 只拿事件流自己的鎖、不等 FUSE（kill 也是這樣推）
                event("exit " + hit->cfg.name + " pid " + std::to_string(pid) + " " + exit_text(*hit));
            }
        }
        if (!reaped) break;
        if (!hit) continue;   // 被收養的孫子、幫手（含逾時時沒等它走的那種）
        std::string how = exit_text(*hit);
        log("proc " + hit->cfg.name + " exited: " + how);
        // 在它包裡起的跟著走（使用者 11-29 第 5 題甲）：每隻 SIGKILL（有 cgroup 寫它夾的 cgroup.kill，連它底下的一起）。
        // 它自己留在 self/ 的孩子照舊不動（跟其他 proc 一樣，用 forget -k 收）
        {
            std::lock_guard<std::mutex> g(S.mu);
            std::string names;
            for (const auto& q : descendants(hit.get()))
                if (q->alive) {
                    signal_proc(*q, SIGKILL);
                    names += " " + q->cfg.name;
                }
            if (!names.empty()) log("proc " + hit->cfg.name + " is gone: killed the procs started inside it:" + names);
        }
        if (hit->init) {
            last_init_pid = pid;
            init_died(how, hit->sig ? 128 + hit->sig : hit->code);
        }
    }
}

// 主執行緒：收到 SIGTERM／SIGINT／SIGHUP。先只對 init 送 SIGTERM，最多等 exit_grace 秒（主循環照跑，ctl 照用），
// init 先結束就不再等（init_died），時間到就 shutdown（全部 SIGKILL）。寬限裡再收到的結束訊號不管（照樣等到時間到）。
// 沒有 init（設定沒給、或到了重起上限而 stay）：沒人可等，直接全部 SIGKILL。
void begin_stop(int sig) {
    std::string why = std::string("got ") + signal_name(sig);
    if (stopping) {
        log(why + " while waiting for init to exit; still waiting");
        return;
    }
    pid_t kp = 0;
    if (HAS_INIT) {
        std::lock_guard<std::mutex> g(S.mu);
        auto p = find(ICFG.name);
        if (p && p->init && p->alive) kp = p->sp.pid;
    }
    if (!kp) shutdown(0, why + (HAS_INIT ? ", init is not running" : ", no init"));
    kill(kp, SIGTERM);
    if (!(O.exit_grace > 0)) shutdown(0, why);
    stopping = true;
    stop_why = why;
    stop_deadline = mono_now() + O.exit_grace;
    log(why + ": sent SIGTERM to init " + ICFG.name + ", waiting up to " + seconds_text(O.exit_grace) +
        " s (exit_grace) before killing every proc");
}

// 主執行緒：停止訊號（SIGTERM／SIGINT／SIGHUP）的寄件人收不收。只收兩種（使用者 11-26 定，daemon職責「實作時定的」第 35 條）：
//   - daemon 的 PID namespace 外面送的：ssi_pid 是 0，而且 ssi_code 是 SI_USER（kill()）或 SI_KERNEL（例：終端機的 Ctrl-C）。
//     天空裡的 proc 用 rt_sigqueueinfo 能自己填 si_pid 0，但那種的 si_code 一定是負的，所以不收。
//   - init 送的：ssi_pid 是 init 在這一層的 PID（或剛死掉的那隻 init 的），而且 ssi_code 是 SI_USER 或 SI_TKILL——這兩種的寄件人
//     PID 由核心填，別的 proc 造不了（用 rt_sigqueueinfo 填 init 的 PID，code 一定是負的）【擬】。
// 收就回 true；不收回 false，why 寫原因（記一行 log）。
bool stop_sender_ok(const signalfd_siginfo& si, std::string& why) {
    int code = si.ssi_code;
    pid_t from = static_cast<pid_t>(si.ssi_pid);
    if (from == 0) {
        if (code == SI_USER || code == SI_KERNEL) return true;
        why = "from outside the daemon's PID namespace with si_code " + std::to_string(code) +
              " (only kill() or the kernel may stop the daemon)";
        return false;
    }
    std::string name;
    pid_t ip = 0;
    {
        std::lock_guard<std::mutex> g(S.mu);
        for (const auto& [n, p] : S.procs) {
            if (p->sp.pid == from) name = n;
            if (p->init && p->alive) ip = p->sp.pid;
        }
    }
    bool from_init = HAS_INIT && (from == ip || from == last_init_pid) && from != 0;
    if (from_init && (code == SI_USER || code == SI_TKILL)) return true;
    why = "from pid " + std::to_string(from) + (name.empty() ? "" : " (" + name + ")") + " in the daemon's PID namespace" +
          (from_init ? " with si_code " + std::to_string(code) + " (init's stop signal must come from kill() or tgkill())"
                     : ": stop signals are taken only from outside the namespace or from init");
    return false;
}

// 主執行緒：restart-init（使用者 11-26 定，第 33 條）。init 不在（死了、gone、表上沒有）時照 daemon 設定的 init 起一隻真正的 init：
// 表上舊的那筆先拿掉、重起次數歸零（init_restarts、init_deaths_in_window），起不來就 EIO、照舊沒有 init（不自動再試）【擬】
std::string restart_init() {
    {
        std::lock_guard<std::mutex> g(S.mu);
        auto p = find(ICFG.name);
        if (p && p->init && p->alive) return "InitAlive init " + ICFG.name + " is running";
        if (p && !p->init) return "ProcExists " + ICFG.name + " is a proc that is not init (forget it first)";
    }
    event("init-restart " + ICFG.name + " ctl");
    kill_old_init_cgroup(drop_init());
    {
        std::lock_guard<std::mutex> g(S.mu);
        S.deaths.clear();
        S.init_restarts = 0;
        S.init_gone.clear();
    }
    log("restart-init: starting init " + ICFG.name + " (restart count reset)");
    std::string err = start_proc(ICFG, true);
    if (!err.empty()) {
        {
            std::lock_guard<std::mutex> g(S.mu);
            S.init_gone = "restart-init failed: " + err;
        }
        event("init-gone " + ICFG.name);
    }
    return err;
}

// 做事的線：forget -k。那隻的 cgroup 夾裡還有行程就寫 cgroup.kill，等到空（最多 FORGET_KILL_WAIT 秒，monotonic）
const double FORGET_KILL_WAIT = 5;
std::string clear_cgroup(const std::string& name, const std::string& cg) {
    auto populated = [&] {
        std::string ev = read_fd_at(W.cgfd, cg + "/cgroup.events");
        return !ev.empty() && ev.find("populated 0") == std::string::npos;
    };
    if (!populated()) return "";
    int fd = openat(W.cgfd, (cg + "/cgroup.kill").c_str(), O_WRONLY | O_CLOEXEC);
    bool ok = fd >= 0 && write(fd, "1", 1) == 1;
    int e = errno;
    if (fd >= 0) close(fd);
    if (!ok) return "CgroupKillFailed " + name + ": writing " + cg + "/cgroup.kill: " + errstr(e) + " (cgroup.kill needs Linux 5.14)";
    log("forget -k " + name + ": wrote cgroup.kill of " + cg);
    double end = mono_now() + FORGET_KILL_WAIT;
    while (populated()) {
        if (mono_now() > end)
            return "Timeout " + name + ": its cgroup " + cg + " still has processes " + seconds_text(FORGET_KILL_WAIT) +
                   " s after writing cgroup.kill";
        usleep(10000);
    }
    return "";
}

// ---------- 工具檔 ctl ----------

// cg 夾（與 deep 時底下每個夾）的 cgroup.procs 列的 PID（daemon 這一層的：daemon 自己的 PID namespace）
void cg_pids(const std::string& cg, bool deep, std::vector<pid_t>& out) {
    std::string procs = read_fd_at(W.cgfd, cg + "/cgroup.procs");
    for (size_t at = 0; at < procs.size();) {
        size_t nl = procs.find('\n', at);
        pid_t pid = static_cast<pid_t>(std::atol(procs.c_str() + at));
        if (pid > 0) out.push_back(pid);
        at = nl == std::string::npos ? procs.size() : nl + 1;
    }
    if (deep)
        for (const auto& s : cg_subdirs(cg)) cg_pids(cg + "/" + s, true, out);
}

// kill 的做法（呼叫的人拿著 S.mu、p 是 alive）：有 cgroup 送給它的 cgroup，沒有送給行程組。回 "" 或 "KillFailed …"。
// KILL 與 TERM 送給整個包（它的夾底下全部：它自己的 self/ 與在它包裡起的；沒有 cgroup 時加上表上在它包裡起的那些的行程組），
// 其他訊號只送它自己的（self/）【擬】
std::string signal_proc(const Proc& p, int sig) {
    bool pack = sig == SIGKILL || sig == SIGTERM;
    if (!p.sp.cgroup.empty() && W.cgfd >= 0) {
        if (sig == SIGKILL) {
            int fd = openat(W.cgfd, (p.sp.cgroup + "/cgroup.kill").c_str(), O_WRONLY | O_CLOEXEC);
            bool ok = fd >= 0 && write(fd, "1", 1) == 1;
            int e = errno;
            if (fd >= 0) close(fd);
            if (ok) return "";
            log("kill " + p.cfg.name + ": cgroup.kill: " + errstr(e) + "; sending SIGKILL one by one");
        }
        std::vector<pid_t> pids;
        cg_pids(pack ? p.sp.cgroup : p.sp.cgroup + "/self", pack, pids);
        bool main_hit = false;
        for (pid_t pid : pids) {
            main_hit = main_hit || pid == p.sp.pid;
            kill(pid, sig);   // 剛好走掉的不管
        }
        if (main_hit) return "";
        // 夾裡沒看到它（照理不會）：至少送給它本身
    } else {
        if (pack)
            for (const auto& q : descendants(&p))
                if (q->alive) kill(-q->sp.pid, sig);
        if (kill(-p.sp.pid, sig) == 0) return "";
    }
    if (kill(p.sp.pid, sig) != 0) return "KillFailed " + errstr(errno);
    return "";
}

std::string check_name(const pf::Command& c, size_t argc, const char* usage, int need_alive) {
    if (c.words.size() != argc) return std::string("ArgumentsBad usage: ") + usage;
    std::lock_guard<std::mutex> g(S.mu);
    auto p = find(c.words[1]);
    if (!p) return "ProcUnknown " + shown_word(c.words[1]);   // 名字最多 64、沒有 { [ "：照抄的只會是像名字的字
    if (need_alive == 1 && !p->alive) return "ProcDead " + shown_word(c.words[1]) + " is not running";
    if (need_alive == 0 && p->alive) return "ProcAlive " + shown_word(c.words[1]) + " is still running (kill it first)";
    return "";
}

// init 天空裡的 daemon_path 與旁邊的 cgroup 是 daemon 放的，ctl 的 mount／umount 不准動它們、底下與上層（蓋住或卸掉就斷了；
// 例 daemon_path /run/aos 時 umount /run 或掛東西到 /run 上，/run/aos 也就不見了）
std::string reserved_dst(const std::string& name, const std::string& dst) {
    std::lock_guard<std::mutex> g(S.mu);
    auto p = find(name);
    if (!p || !p->init) return "";
    std::string dp = init_daemon_path(p->cfg), cp = init_cgroup_path(p->cfg);
    for (const std::string& t : {dp, cp}) {
        if (t == cp && W.cgfd < 0) continue;
        std::string what = t == dp ? "directory" : "cgroup directory";
        if (dst == t || dst.rfind(t + "/", 0) == 0)
            return "PathReserved " + t + " in init's ns is where the daemon put its " + what;
        if (t.rfind(dst + "/", 0) == 0)
            return "PathReserved " + dst + " in init's ns is above " + t + ", where the daemon put its " + what;
    }
    return "";
}

bool abs_clean(const std::string& p) { return abs_path_ok(p); }

// ---- start 的兩種寫法（使用者 11-29 18:42「都先按照推薦」，缺口 1 乙【擬】）----
// start [-in PARENT] CONFIG_PATH：設定檔（起 daemon 那一層看到的路徑，daemon 去讀）
// start [-in PARENT] -json {…}：整份設定就在指令裡（一次寫入、一行；最多 128 KiB，aos-procfs 的 Ctl::MAX_LINE）
// 兩種只差設定的字從哪來；之後同一條路（start_config）。切的時候照位置、不照 words：-json 之後整段原樣拿
const char* const START_USAGE = "ArgumentsBad usage: start [-in PARENT] CONFIG_PATH, or start [-in PARENT] -json {CONFIG}";

bool is_ws(char c) { return c == ' ' || c == '\t' || c == '\n' || c == '\v' || c == '\f' || c == '\r'; }   // 跟 ctl 切 words 一樣

// 從 at 起跳過空白、拿一個字到 w；回那個字的開頭
size_t next_word(const std::string& line, size_t& at, std::string& w) {
    while (at < line.size() && is_ws(line[at])) ++at;
    size_t b = at;
    while (at < line.size() && !is_ws(line[at])) ++at;
    w = line.substr(b, at - b);
    return b;
}

// 看起來是設定內容的字：-json 開頭、或 { [ 開頭
bool json_like(const std::string& w) { return w.rfind("-json", 0) == 0 || (!w.empty() && (w[0] == '{' || w[0] == '[')); }

// 回饋的 cmd 從這個字起不寫出來：-json 開頭、或哪裡帶 { [ "（審查 M1：start "{…}"、start x{…}、kill {…} KILL 這種寫錯的行，
// 設定一樣在裡面）
bool hides_rest(const std::string& w) { return w.rfind("-json", 0) == 0 || w.find_first_of("{[\"") != std::string::npos; }

struct StartLine {
    std::string parent;   // 空＝沒有 -in
    bool json = false;
    std::string arg;      // 設定檔路徑，或 -json 之後的整段
    std::string bad;      // 非空＝寫法不對；不帶設定的內容
};

StartLine start_line(const std::string& line) {
    StartLine s;
    size_t at = 0;
    std::string w;
    next_word(line, at, w);   // start
    next_word(line, at, w);
    if (w == "-in") {
        next_word(line, at, s.parent);
        if (s.parent.empty() || json_like(s.parent)) {
            s.bad = std::string(START_USAGE) + " (PARENT is a proc name)";
            return s;
        }
        next_word(line, at, w);
    }
    if (w == "-json") {
        s.json = true;
        while (at < line.size() && is_ws(line[at])) ++at;
        s.arg = line.substr(at);
        if (s.arg.empty()) s.bad = START_USAGE;
        return s;
    }
    if (json_like(w)) {
        s.bad = std::string(START_USAGE) + " (a config in the command goes after -json and a space)";
        return s;
    }
    s.arg = w;
    std::string more;
    next_word(line, at, more);
    if (w.empty() || !more.empty()) s.bad = START_USAGE;
    return s;
}

// ctl 回饋的 cmd（status 的 aos_ctl_cmd）：設定內容不寫出來（env 會在裡面）。從第一個 -json 開頭、或帶 { [ " 的字起，換成長度：
// "start -in pa -json {…}" → "start -in pa -json <N bytes>"。拒掉的（多行、太大、寫法不對）也一樣；沒有那種字的照原樣
// start 這一道更嚴（第二輪審查 L-d）：只照印 start [-in 名字] -json <N bytes> 與 start [-in 名字] /一個路徑（不帶 ' : = 與 shown_word
// 擋的字）；其餘（打錯的旗標、兩個字以上、不是絕對路徑、換行之後的字……）從那裡起一律 <N bytes>：
// start -jsn name:a1 TOKEN=… → start <N bytes>；"start\nTOKEN …"（兩行，ctl 拒）→ start <N bytes>
std::string shown_start(const std::string& line) {
    std::string out = "start", w;
    size_t at = 0;
    next_word(line, at, w);   // start
    size_t b = next_word(line, at, w);
    auto rest = [&](size_t from) { return out + " <" + std::to_string(line.size() - from) + " bytes>"; };
    if (w == "-in") {
        std::string p;
        next_word(line, at, p);
        bool name = !p.empty() && p.size() <= 64 && p[0] != '.';
        for (char ch : p) name = name && (isalnum(static_cast<unsigned char>(ch)) || ch == '_' || ch == '-' || ch == '.');
        if (!name) return rest(b);
        out += " -in " + p;
        b = next_word(line, at, w);
    }
    if (w.empty()) return out;
    if (w == "-json") {
        while (at < line.size() && is_ws(line[at])) ++at;
        return out + " -json <" + std::to_string(line.size() - at) + " bytes>";
    }
    std::string more;
    next_word(line, at, more);
    if (more.empty() && w[0] == '/' && shown_word(w, 256) == w) return out + " " + w;
    return rest(b);
}

std::string shown_line(const std::string& line) {
    std::string out, w;
    size_t at = 0;
    {
        size_t s = 0;
        std::string first;
        next_word(line, s, first);
        if (first == "start") return shown_start(line);
    }
    for (;;) {
        size_t b = next_word(line, at, w);
        if (w.empty()) return line;
        if (hides_rest(w)) {
            if (w == "-json") {
                out += out.empty() ? "-json" : " -json";
                while (at < line.size() && is_ws(line[at])) ++at;
                b = at;
            }
            return out + (out.empty() ? "<" : " <") + std::to_string(line.size() - b) + " bytes>";
        }
        out += (out.empty() ? "" : " ") + w;
    }
}

// -json 的內容：json 的字串裡不能有生的控制字元，字串外面也用不到（json.dumps 寫的一行沒有）；一律拒（換行 ctl 已經拒了）。
// 在回答的線上、解析之前擋：帶 CR、tab 的那種當場 EINVAL，不進做事的線
std::string json_arg_problem(const std::string& a) {
    for (size_t i = 0; i < a.size(); ++i) {
        unsigned char ch = static_cast<unsigned char>(a[i]);
        if (ch < 0x20) {   // json 的規則：0x00～0x1f 在字串裡要跳脫、字串外只准空白（換行、CR、tab 也一律拒）；0x7f 照 json 是合法的
            char hex[8];
            snprintf(hex, sizeof hex, "0x%02x", ch);
            return std::string("ArgumentsBad the -json config has a control character (byte ") + hex + " at " + std::to_string(i) +
                   "); write it as one line of JSON, with control characters in strings escaped";
        }
    }
    return "";
}

// 兩種寫法共用：設定的字 → 解析（parse_config）、seccomp 名單檔（load_seccomp_list）、交給主執行緒起（start_proc：名字、網路 proc、
// -in 的包、第一層規則、可寫來源不能巢狀……全部在這裡面）。where 記在 procs/<名>/config
pf::Result start_config(const std::string& text, const std::string& where, const std::string& parent) {
    ProcConfig cfg;
    try {
        cfg = parse_config(text, where);
    } catch (const std::exception& e) {
        return pf::Result::failed(e.what());
    }
    std::string err = load_seccomp_list(cfg);   // locks.seccomp 是名單檔時：讀檔、名字換號碼（錯了 EIO＋ConfigBad）
    if (!err.empty()) return pf::Result::failed(err);
    // "stdio": token＝入口經 .aos/entry/stdio 交來的 stdin/stdout/stderr；拿走（只能用一次），起不起得來都在這道之後關掉
    std::shared_ptr<StdioFds> fds;
    if (!cfg.stdio.empty() && !(err = entry_take(cfg.stdio, fds)).empty()) return pf::Result::failed(err);
    err = on_main([cfg, parent, fds] { return start_proc(cfg, false, parent, fds); });
    return err.empty() ? pf::Result::done() : pf::Result::failed(err);
}

void setup_ctl(pf::Ctl& ctl) {
    // 做完才回：start 等 exec 成功（或失敗）、mount／umount 等做完、kill 等送出、forget 等拿掉；做的時候失敗＝寫入失敗 EIO
    ctl.reply_when_done();
    // 回饋的 cmd 不寫設定內容（start -json 的 env）
    ctl.show(shown_line);
    // start [-in PARENT] CONFIG_PATH｜-json {…}：-in＝在 PARENT（活著的 proc）的包裡起（使用者 11-29 第 5 題甲）：cgroup 開在它的夾底下、
    // 天空是它的天空重放再加自己的（設定裡的路徑是它天空裡的）、它有自己的 network namespace 就進它那一份、先上它的 seccomp。
    // 設定檔路徑照舊是外面的；-json 不讀檔，其餘一樣
    ctl.on("start",
        [](const pf::Command& c) {
            StartLine s = start_line(c.line);
            if (s.json) return start_config(s.arg, "-json (" + std::to_string(s.arg.size()) + " bytes)", s.parent);
            std::string err;
            std::string text = read_host_file(s.arg, err);
            if (!err.empty()) return pf::Result::failed(err);
            return start_config(text, s.arg, s.parent);
        },
        [](const pf::Command& c) -> std::string {
            StartLine s = start_line(c.line);
            if (!s.bad.empty()) return s.bad;
            if (s.json) {
                std::string e = json_arg_problem(s.arg);
                if (!e.empty()) return e;
            } else if (s.arg[0] != '/') {
                return "PathNotAbsolute " + shown_word(s.arg, 256) + " (a path as seen where the daemon was started)";
            }
            return s.parent.empty() ? "" : check_name(pf::Command{c.line, {"start", s.parent}}, 2, "start", 1);
        });
    // kill NAME SIGNAL：送給它整個 cgroup（SIGKILL 寫 cgroup.kill，其他訊號照 cgroup.procs 逐一送）；沒有 cgroup 時送給它的
    // 行程組（每隻 setsid 過，行程組號＝它的 PID；自己 setsid 出去的孩子收不到）
    ctl.on("kill",
        [](const pf::Command& c) {
            int sig = signal_number(c.words[2]);
            std::lock_guard<std::mutex> g(S.mu);
            auto p = find(c.words[1]);
            if (!p || !p->alive) return pf::Result::failed("ProcDead " + shown_word(c.words[1]) + " is not running");
            // 拿著表的鎖：收屍也要這把鎖，所以 alive 的那隻還沒被收掉，PID（也是行程組號）不會已經讓給別人
            std::string err = signal_proc(*p, sig);
            if (!err.empty()) return pf::Result::failed(err);
            // 還拿著表的鎖：收屍要這把鎖，所以這行一定在它的 exit 之前
            event("kill " + p->cfg.name + " signal " + std::to_string(sig) + " " + signal_name(sig));
            return pf::Result::done();
        },
        [](const pf::Command& c) -> std::string {
            if (c.words.size() == 3 && !signal_number(c.words[2])) return "SignalUnknown " + shown_word(c.words[2]);
            return check_name(c, 3, "kill NAME SIGNAL", 1);
        });
    // forget [-k] NAME：-k＝那隻（一定要已經死了）的 cgroup 夾裡還有它留下的行程，先寫 cgroup.kill、等到空再拿掉；沒有 cgroup 時跟 forget 一樣
    ctl.on("forget",
        [](const pf::Command& c) {
            bool k = c.words[1] == "-k";
            const std::string& name = c.words.back();
            std::string cg;
            std::shared_ptr<Proc> p;
            std::vector<std::shared_ptr<Proc>> sub;   // 在它包裡起的：跟它一起拿掉（它的夾底下就是它們的夾）
            {
                std::lock_guard<std::mutex> g(S.mu);
                p = find(name);
                if (!p) return pf::Result::failed("ProcUnknown " + shown_word(name));
                if (p->alive) return pf::Result::failed("ProcAlive " + shown_word(name));
                cg = p->sp.cgroup;
                sub = descendants(p.get());
                for (const auto& q : sub)
                    if (q->alive) {
                        if (!k)
                            return pf::Result::failed("ProcAlive " + q->cfg.name + " (started inside " + name +
                                                      ") is still running (kill it first, or use forget -k " + name + ")");
                        if (cg.empty()) signal_proc(*q, SIGKILL);   // 有 cgroup 時下面 clear_cgroup 的 cgroup.kill 連它們一起
                    }
            }
            if (k && !cg.empty()) {
                std::string e = clear_cgroup(name, cg);
                if (!e.empty()) return pf::Result::failed(e);
            }
            if (!cg.empty()) {
                // 不帶 -k：cgroup 裡還有它留下的行程就不拿掉（要收由 init 寫 cgroup.kill，或用 forget -k）
                // 帶 -k：已經空了；剛被殺的還沒收屍時 rmdir 可能短暫 EBUSY，等一下
                double end = mono_now() + (k ? FORGET_KILL_WAIT : 0);
                for (;;) {
                    int e = cg_rmtree(cg);
                    if (e == 0) break;
                    if (!k || e != EBUSY || mono_now() > end)
                        return pf::Result::failed("CgroupNotEmpty " + name + ": " + errstr(e) +
                                                  " (processes it left are still in its cgroup; write 1 to its cgroup/cgroup.kill, or use forget -k " +
                                                  name + ")");
                    usleep(10000);
                }
            }
            std::string also;
            for (const auto& q : sub) {
                drop_proc(q->cfg.name, q.get());
                also += " " + q->cfg.name;
            }
            drop_proc(name, p.get());   // 這段時間裡 init 被重起成同名的新一隻，就不拿那隻
            log("forgot " + name + (k ? " (-k)" : "") + (also.empty() ? "" : ", with the procs started inside it:" + also));
            return pf::Result::done();
        },
        [](const pf::Command& c) -> std::string {
            bool k = c.words.size() > 1 && c.words[1] == "-k";
            if (c.words.size() != (k ? 3u : 2u)) return "ArgumentsBad usage: forget [-k] NAME";
            return check_name(pf::Command{c.line, {c.words[0], c.words.back()}}, 2, "forget [-k] NAME", 0);
        });
    // restart-init：init 不在時照 daemon 設定的 init 起一隻（活著 EINVAL、設定沒有 init EINVAL）
    ctl.on("restart-init",
        [](const pf::Command&) {
            std::string err = on_main(restart_init);
            return err.empty() ? pf::Result::done() : pf::Result::failed(err);
        },
        [](const pf::Command& c) -> std::string {
            if (c.words.size() != 1) return "ArgumentsBad usage: restart-init";
            if (!HAS_INIT) return "NoInit the daemon config has no init";
            std::lock_guard<std::mutex> g(S.mu);
            auto p = find(ICFG.name);
            if (p && p->init && p->alive) return "InitAlive init " + ICFG.name + " is running (kill it first, or let the restart rule handle it)";
            if (p && !p->init) return "ProcExists " + ICFG.name + " is a proc that is not init (forget it first)";
            return "";
        });
    ctl.on("mount",
        [](const pf::Command& c) {
            bool rw = c.words[2] == "-w";
            std::string name = c.words[1], src = c.words[rw ? 3 : 2], dst = c.words[rw ? 4 : 3];
            std::string err = on_main([=] {
                std::shared_ptr<Proc> p;
                {
                    std::lock_guard<std::mutex> g(S.mu);
                    p = find(name);
                    if (!p || !p->alive) return "ProcDead " + shown_word(name);
                }
                std::string real;
                long id = -1;
                auto before = mount_points(p->sp.pid);
                std::string e = live_mount(p->sp, p->cfg.uid, src, dst, rw, real, id);
                if (!e.empty()) return "MountFailed " + e;
                // 掛載 id（mountinfo 第一欄）卸了就放出來、之後會給新掛的。記著的 id 已經不在天空裡（卸了；或 start -in 的 child 底下
                // 那塊被 parent 那邊改名蓋掉、跟著消失）、又被這次新掛的拿到時，舊紀錄就會套到新掛載上：mnt_at 的舊位置讓新掛的
                // 卸不掉、scrub_mnt 讓它被當成「蓋在 parent tmpfs 上的」不准卸（第 4 輪審查 L-A）。這次新出現的 id（掛之前不在、掛之後在，
                // 加上新掛載本身的）一定是新的：那些 id 的舊紀錄全部丟掉；掛之後已經不在的也丟掉
                auto now = mount_points(p->sp.pid);
                auto had = [](const std::vector<std::pair<long, std::string>>& v, long i) {
                    return std::any_of(v.begin(), v.end(), [&](const auto& y) { return y.first == i; });
                };
                auto stale = [&](long i) { return i == id || (had(now, i) && !had(before, i)) || !had(now, i); };
                std::vector<std::pair<long, std::string>> at;
                for (const auto& x : p->sp.mnt_at)
                    if (!stale(x.first)) at.push_back(x);
                std::vector<long> scrub;
                for (long i : p->sp.scrub_mnt)
                    if (!stale(i)) scrub.push_back(i);
                std::vector<long> copied;   // 同上（id 放出來給新掛的，不能讓新掛的被當成從 parent 複製來的）
                for (long i : p->sp.copied_mnt)
                    if (!stale(i)) copied.push_back(i);
                // 新掛的記在 DST（第三次審查 M2）；連帶進來的子掛載記在 mountinfo 量到的位置
                for (const auto& [i, point] : now)
                    if (std::none_of(at.begin(), at.end(), [&](const auto& x) { return x.first == i; })) at.emplace_back(i, i == id ? dst : point);
                std::vector<Mount> m = p->sp.mounts;
                Mount nm{"bind", src, dst, rw};
                nm.by = "mount";   // 跑的時候 ctl 掛的
                nm.at = iso_now();
                nm.real = real;
                m.push_back(nm);
                std::string check, nsj, ns = ns_table(p->sp.pid, m, check, nsj);
                std::lock_guard<std::mutex> g(S.mu);
                p->sp.mounts = m;
                p->sp.mnt_at = at;
                p->sp.scrub_mnt = scrub;
                p->sp.copied_mnt = copied;
                p->sp.ns = ns;
                p->sp.ns_json = nsj;
                p->sp.ns_check = check;
                return std::string();
            });
            if (err.empty()) log("mounted " + src + " at " + dst + " in " + name);
            return err.empty() ? pf::Result::done() : pf::Result::failed(err);
        },
        [](const pf::Command& c) -> std::string {
            bool rw = c.words.size() > 2 && c.words[2] == "-w";
            if (c.words.size() != (rw ? 5u : 4u)) return "ArgumentsBad usage: mount NAME [-w] SRC DST";
            const std::string& src = c.words[rw ? 3 : 2];
            const std::string& dst = c.words[rw ? 4 : 3];
            if (!abs_clean(src) || !abs_clean(dst) || dst == "/")
                return "PathBad SRC and DST must be clean absolute paths, DST not /";
            std::string e = check_name(pf::Command{c.line, {c.words[0], c.words[1]}}, 2, "mount NAME [-w] SRC DST", 1);
            return e.empty() ? reserved_dst(c.words[1], dst) : e;
        });
    ctl.on("umount",
        [](const pf::Command& c) {
            std::string name = c.words[1], dst = c.words[2];
            std::string err = on_main([=] {
                std::shared_ptr<Proc> p;
                {
                    std::lock_guard<std::mutex> g(S.mu);
                    p = find(name);
                    if (!p || !p->alive) return "ProcDead " + shown_word(name);
                }
                std::vector<unsigned long long> priv;
                std::string e = live_umount(p->sp, dst, priv);
                {
                    std::lock_guard<std::mutex> g(S.mu);
                    p->sp.priv_tmpfs = priv;   // 卸掉的 daemon 開的 tmpfs 不再算 daemon 的（審查 L1）
                }
                if (!e.empty()) return "UmountFailed " + e;
                std::vector<Mount> m;
                for (const auto& x : p->sp.mounts)
                    if (!(x.dst == dst || x.dst.rfind(dst + "/", 0) == 0)) m.push_back(x);
                std::string check, nsj, ns = ns_table(p->sp.pid, m, check, nsj);
                // 卸掉的（連底下的）從記著的掛載裡拿掉；scrub_mnt 也一樣（第 4 輪審查 L-A：卸掉上面那塊時底下蓋著的 tmpfs 一起走了，
                // 它的 id 之後會給 ctl mount 新掛的，留著就讓新掛的卸不掉）
                auto now = mount_points(p->sp.pid);
                auto had = [&](long i) { return std::any_of(now.begin(), now.end(), [&](const auto& y) { return y.first == i; }); };
                std::vector<std::pair<long, std::string>> at;
                for (const auto& x : p->sp.mnt_at)
                    if (had(x.first)) at.push_back(x);
                std::vector<long> scrub;
                for (long i : p->sp.scrub_mnt)
                    if (had(i)) scrub.push_back(i);
                std::vector<long> copied;
                for (long i : p->sp.copied_mnt)
                    if (had(i)) copied.push_back(i);
                std::lock_guard<std::mutex> g(S.mu);
                p->sp.mounts = m;
                p->sp.mnt_at = at;
                p->sp.scrub_mnt = scrub;
                p->sp.copied_mnt = copied;
                p->sp.ns = ns;
                p->sp.ns_json = nsj;
                p->sp.ns_check = check;
                return std::string();
            });
            if (err.empty()) log("unmounted " + dst + " in " + name);
            return err.empty() ? pf::Result::done() : pf::Result::failed(err);
        },
        [](const pf::Command& c) -> std::string {
            if (c.words.size() == 3 && (!abs_clean(c.words[2]) || c.words[2] == "/"))
                return "PathBad DST must be a clean absolute path, not /";
            std::string e = check_name(c, 3, "umount NAME DST", 1);
            return e.empty() ? reserved_dst(c.words[1], c.words[2]) : e;
        });
}

// Landlock ABI 小於 6（Linux 6.12 以前）時 status 多的那一行（使用者 11-26 定：舊版照跑、風險講明）
std::string old_linux_warning() {
    return "Landlock ABI " + std::to_string(W.landlock_abi) +
           " is older than 6 (Linux 6.12), which aos-daemon requires; it runs anyway, at these risks: procs with the same uid "
           "in the sky can signal each other (uid-0 procs can kill init), abstract unix sockets are not blocked (for procs with "
           "\"net\": \"host\"), and a daemon cannot run inside a proc";
}

std::string status_text() {
    std::string s;
    std::lock_guard<std::mutex> g(S.mu);
    s += pf::kv_line("pid_ns", "1");
    s += pf::kv_line("pid_host", std::to_string(W.host_pid));
    s += pf::kv_line("started_at", started_at);
    s += pf::kv_line("config", O.config_path.empty() ? "-" : O.config_path);
    s += pf::kv_line("init", HAS_INIT ? ICFG.name : "-");
    std::string state = "none (no init in the daemon config)";
    if (HAS_INIT && !S.init_gone.empty()) {
        state = "gone (" + S.init_gone + ")";
    } else if (HAS_INIT) {
        auto p = find(ICFG.name);
        state = p && p->init ? (p->alive ? "alive" : "dead") : "starting";
    }
    s += pf::kv_line("init_state", state);
    s += pf::kv_line("on_init_exit", O.restart ? "restart" : "exit");
    s += pf::kv_line("restart_limit", std::to_string(O.restart_limit) + " deaths within " +
                                          std::to_string(static_cast<int>(O.restart_window)) + " s");
    s += pf::kv_line("on_restart_limit", O.restart_limit_stay ? "stay" : "exit");
    s += pf::kv_line("exit_code", O.exit_code_own ? "own" : "init");
    s += pf::kv_line("exit_grace", seconds_text(O.exit_grace) + " s");
    s += pf::kv_line("on_parent_death", O.parent_death_exit ? "exit" : "stay");
    s += pf::kv_line("init_restarts", std::to_string(S.init_restarts));
    s += pf::kv_line("init_deaths_in_window", std::to_string(S.deaths.size()));
    s += pf::kv_line("init_last_exit", S.init_last_exit);
    s += pf::kv_line("landlock_abi", std::to_string(W.landlock_abi));
    if (W.landlock_abi < 6) s += pf::kv_line("landlock_warning", old_linux_warning());
    s += pf::kv_line("cgroup", W.cgfd >= 0 ? W.cg_host : "off (" + W.cg_note + ")");
    s += pf::kv_line("subuid", W.subuid_count ? std::to_string(W.subuid_start) + " " + std::to_string(W.subuid_count) : "none");
    s += pf::kv_line("init_access", !HAS_INIT ? "-" : "mount " + init_daemon_path(ICFG));
    s += pf::kv_line("procs", std::to_string(S.procs.size()));
    if (EV) {
        pf::EventStats e = EV->stats();
        s += pf::kv_line("events", "last_seq " + std::to_string(e.last_seq) + ", first_kept " + std::to_string(e.first_kept) +
                                       ", kept " + std::to_string(e.kept) + ", bytes " + std::to_string(e.bytes) + ", readers " +
                                       std::to_string(e.readers) + ", waiting " + std::to_string(e.waiting) + ", dropped " +
                                       std::to_string(e.dropped));
    }
    s += CTL->feedback();
    return s;
}

[[noreturn]] void fatal(const std::string& m) {
    log("error: " + m);
    _exit(2);
}

void must(int r, const std::string& what) {
    if (r != 0) fatal(what + ": " + errstr(errno));
}

}  // namespace

void cgroup_remove_later(const std::string& cg) {
    if (cg.empty() || W.cgfd < 0) return;
    log("cgroup " + cg + " not removed yet (its process has not gone); will retry");
    cg_later.push_back(cg);
}

[[noreturn]] void daemon_main(const Options& o, int sync_fd) {
    O = o;
    // on_parent_death exit（預設）：起動那一層死了就跟著走；先設再等 pipe，起動那一層在中間死了也不會漏
    // stay：不設；起動那一層死了 daemon 照跑（被外面那層的 init／subreaper 收養），結束由對 daemon 送 SIGTERM
    if (O.parent_death_exit) prctl(PR_SET_PDEATHSIG, SIGKILL);
    long info[6] = {0};   // 外面的 PID、setgroups_ok、subuid 起點、數量、外面的 uid、gid
    if (read(sync_fd, info, sizeof info) != static_cast<ssize_t>(sizeof info)) _exit(2);
    close(sync_fd);
    W.host_pid = info[0];
    W.setgroups_ok = info[1] != 0;
    W.subuid_start = info[2];
    W.subuid_count = info[3];
    W.host_uid = info[4];
    W.host_gid = info[5];
    if (W.setgroups_ok) must(setgroups(0, nullptr), "setgroups");
    started_at = iso_now();

    // 原本那一層（自己的 mount namespace 裡那份）：握住要的 fd。傳播設成 slave：收外面（起 daemon 那一層）之後的掛、卸，
    // 自己這邊的不往外傳（使用者 11-26 定，原本是 private＝起動那一刻的快照）。複製進天空的那份另外設成 private（spawn.cpp）
    must(mount(nullptr, "/", nullptr, MS_REC | MS_SLAVE, nullptr), "make mounts slave");
    W.hostprocfd = open("/proc", O_PATH | O_DIRECTORY | O_CLOEXEC);
    W.rootfd = open("/", O_PATH | O_DIRECTORY | O_CLOEXEC);
    // 印完 export 那行要換上 fd 1 的 /dev/null：換根之後小世界裡沒有 /dev，先在這裡開好
    // 不阻塞地開、查它真的是 (1,3)；不是或沒有就拿 / 的 O_PATH fd（審查 11-30 低 1、低 2，同 main.cpp 的 quiet_fd）
    int devnull = open("/dev/null", O_WRONLY | O_CLOEXEC | O_NONBLOCK | O_NOCTTY);
    if (devnull >= 0) {
        struct stat nst;
        if (fstat(devnull, &nst) != 0 || !S_ISCHR(nst.st_mode) || nst.st_rdev != makedev(1, 3)) {
            close(devnull);
            devnull = -1;
        }
    }
    if (devnull < 0) devnull = open("/", O_PATH | O_CLOEXEC);
    const char* cg = getenv("AOS_DAEMON_CGROUP");
    W.cg_note = getenv("AOS_DAEMON_CGROUP_NOTE") ? getenv("AOS_DAEMON_CGROUP_NOTE") : "";
    if (cg && *cg) {
        W.cg_host = cg;
        W.cgfd = open(cg, O_PATH | O_DIRECTORY | O_CLOEXEC);
        if (W.cgfd < 0) fatal("open cgroup " + W.cg_host + ": " + errstr(errno));
    }
    unsetenv("AOS_DAEMON_CGROUP");
    unsetenv("AOS_DAEMON_CGROUP_NOTE");
    unsetenv("AOS_DAEMON_IN_SCOPE");
    long abi = syscall(SYS_landlock_create_ruleset, nullptr, 0, LANDLOCK_CREATE_RULESET_VERSION);
    W.landlock_abi = abi > 0 ? static_cast<int>(abi) : 0;
    HAS_INIT = has_init(O);
    if (HAS_INIT) {
        std::string err, text = O.init_text;   // daemon 設定檔裡內嵌的就不用讀檔
        if (text.empty()) text = read_host_file(O.init_path, err);
        if (!err.empty()) fatal(err);
        try {
            ICFG = parse_config(text, O.init_path);
        } catch (const std::exception& e) {
            fatal(std::string(e.what()) + " in " + O.init_path);
        }
        // init 的 locks.seccomp 名單檔只在起動時讀一次（重起時用同一份）
        if (std::string se = load_seccomp_list(ICFG); !se.empty()) fatal(se + " in " + O.init_path);
        if (ICFG.uid != 0)
            fatal("ConfigBad init must run as uid 0 in its ns (its \"uid\" is " + std::to_string(ICFG.uid) +
                  "): ctl is 0200 and only the daemon's uid may use the mounted directory, in " + O.init_path);
        if (!ICFG.stdio.empty()) fatal("ConfigBad init cannot use stdio (it is for the entry, .aos/kernel/exec), in " + O.init_path);
        if (ICFG.net == "proc")
            fatal("ConfigBad init cannot use net {\"proc\": …} (a net proc is started by init, after it), in " + O.init_path);
        if (ICFG.landlock && W.landlock_abi < 1)
            fatal("ConfigBad init asks for Landlock (locks.landlock true) but this Linux has none, in " + O.init_path);
        // cgroup 夾這時已經握住了（有沒有 cgroup 定了）
        std::string bad = init_ns_conflict(ICFG, W.cgfd >= 0);
        if (!bad.empty()) fatal(bad + " in " + O.init_path);
    }
    must(mount("proc", "/proc", "proc", MS_NOSUID | MS_NODEV | MS_NOEXEC, nullptr), "mount proc");
    W.procfd = open("/proc", O_PATH | O_DIRECTORY | O_CLOEXEC);
    W.orignsfd = open("/proc/self/ns/mnt", O_RDONLY | O_CLOEXEC);
    if (W.hostprocfd < 0 || W.rootfd < 0 || W.procfd < 0 || W.orignsfd < 0) fatal("open the fds kept for later");

    // 小世界：另一個 mount namespace，根是一塊小 tmpfs，裡面只有 aos/（資訊與工具）與 cgroup/（開關）。
    // 墊在 /proc 上組（daemon 本來就要 /proc 在；以前墊在 /tmp，天空裡沒有 /tmp 就起不來）：這份 mount namespace 裡蓋住
    // /proc 不影響別人，要的 procfs 上面已經握住了
    must(unshare(CLONE_NEWNS), "unshare mount namespace");
    must(mount("tmpfs", SMALL, "tmpfs", MS_NOSUID | MS_NODEV | MS_NOEXEC, "mode=0755,size=64k"), "mount small world");
    must(mkdir(SMALL_AOS, 0755), "mkdir aos");
    if (W.cgfd >= 0) {
        must(mkdir(SMALL_CG, 0755), "mkdir cgroup");
        must(mount(W.cg_host.c_str(), SMALL_CG, nullptr, MS_BIND, nullptr), "bind cgroup");
    }

    sigset_t sigs;
    sigemptyset(&sigs);
    for (int s : {SIGCHLD, SIGTERM, SIGINT, SIGHUP}) sigaddset(&sigs, s);
    pthread_sigmask(SIG_BLOCK, &sigs, nullptr);
    signal(SIGPIPE, SIG_IGN);
    int sfd = signalfd(-1, &sigs, SFD_CLOEXEC | SFD_NONBLOCK);
    EFD = eventfd(0, EFD_CLOEXEC | EFD_NONBLOCK);

    pf::Options opt;
    opt.fsname = "aosdaemon";
    opt.on_gone = [] {
        gone = true;
        wake();
    };
    static pf::Fs fs(opt);   // 不解構：結束時直接 _exit，掛載跟著 namespace 消失
    FS = &fs;
    try {
        CTL = &fs.add_ctl("ctl", "aos_ctl_");
        setup_ctl(*CTL);
        fs.add_text("status", status_text);
        // 事件流（使用者 11-29 18:42「都先按照推薦」，缺口 2 乙【擬】）：讀的時候沒有新的就等；新開的從現在讀；留最近 1024 則
        // （合計最多 256 KiB）、同時最多 16 個開著——都是庫的預設，一則最多 1024 byte（daemon 的行都很短）
        pf::EventLimits el;
        el.max_line = 1024;
        EV = &fs.add_events("events", el);
        event("daemon started pid " + std::to_string(W.host_pid));
        fs.add_dir("procs");
        // 介面宣告（aoslua，使用者 11-26 定）：靜態、唯讀。aos/jsonpath 是空檔。
        // 夾叫 .aos、裡面的名字不加 __（使用者 11-27 定，pi沙箱-1127「定了的」第 3 條；舊寫法 __meta/__interfaces 改名了）
        // 12-01【擬】（決策審查第 3 題，使用者「都先按照推薦做」）：aos/ctl 只講怎麼送一行，一種講法一個子夾、沒有 kind 檔；
        // daemon 只有寫檔這種（aos/ctl/file/：path、busy、error）。收哪些指令另叫 aos/procctl（commands）。
        // 12-01 起宣告夾叫 .aos/decl（proto9 spec 第一節）；舊名 .aos/interfaces 這一版還留一個指到 decl 的 symlink（OLD_DECL）
        fs.add_dir(".aos");
        fs.add_dir(".aos/decl");
        fs.add_dir(".aos/decl/aos");
        fs.add_dir(".aos/decl/aos/ctl");
        fs.add_dir(".aos/decl/aos/ctl/file");
        fs.add_text(".aos/decl/aos/ctl/file/path", [] { return std::string("ctl\n"); });
        fs.add_text(".aos/decl/aos/ctl/file/busy", [] { return std::string("EBUSY\n"); });
        fs.add_text(".aos/decl/aos/ctl/file/error", [] { return std::string("status aos_ctl_error\n"); });
        fs.add_dir(".aos/decl/aos/procctl");
        fs.add_text(".aos/decl/aos/procctl/commands", [] { return std::string(COMMANDS) + "\n"; });
        fs.add_text(".aos/decl/aos/jsonpath", [] { return std::string(); });
        fs.add_symlink(OLD_DECL, "decl");
        // 入口（T3，11-30【擬】；12-01 搬到 .aos/kernel/exec）：.aos/kernel/exec CMD＝起最上層的 CMD；說明、範本、交 stdin/stdout/stderr 的夾
        entry_nodes(fs, O);
        fs.mount(SMALL_AOS);
    } catch (const std::exception& e) {
        fatal(std::string("mount info directory: ") + e.what());
    }
    must(mount(nullptr, SMALL, nullptr, MS_REMOUNT | MS_BIND | MS_RDONLY | MS_NOSUID | MS_NODEV | MS_NOEXEC, nullptr),
         "make small world read-only");
    must(chdir(SMALL), "chdir small world");
    must(static_cast<int>(syscall(SYS_pivot_root, ".", ".")), "pivot_root");
    must(umount2(".", MNT_DETACH), "detach old root");
    must(chdir("/aos"), "chdir aos");
    entry_listen(".aos/entry/stdio", W.cgfd);

    std::string line = "export AOS_ROOT=/proc/" + std::to_string(W.host_pid) + "/cwd\n";
    if (write(1, line.data(), line.size()) < 0) {}
    // 放開 stdout（使用者 11-30「都按照推薦」甲【擬】）：stdout 只印這一行；印完把 fd 1 換成 /dev/null（不 close：之後誤寫 fd 1
    // 不會落到別的開檔裡），起動那一層也早就換了，讀的人讀完這行就到 EOF。之後起的 init、proc 本來就不拿 daemon 的 fd 1
    if (devnull >= 0) {
        dup2(devnull, 1);
        close(devnull);
    }
    log("ready: pid " + std::to_string(W.host_pid) + ", landlock ABI " + std::to_string(W.landlock_abi) +
        ", cgroup " + (W.cgfd >= 0 ? W.cg_host : "off (" + W.cg_note + ")"));
    if (W.landlock_abi < 6) log("warning: " + old_linux_warning());

    if (HAS_INIT) {
        std::string err = start_proc(ICFG, true);
        if (!err.empty()) init_died("failed to start: " + err, 1);
    } else {
        log("no init (the daemon config has no \"init\"): only the outside reaches the directory, through /proc/" +
            std::to_string(W.host_pid) + "/cwd");
    }

    for (;;) {
        pollfd p[2] = {{sfd, POLLIN, 0}, {EFD, POLLIN, 0}};
        int timeout = cg_later.empty() ? -1 : 1000;   // 有等著再刪的 cgroup 夾：每秒再試一次
        if (stopping) {
            double left = stop_deadline - mono_now();
            int t = left <= 0 ? 0 : left > 3600 ? 3600000 : static_cast<int>(left * 1000) + 1;
            timeout = timeout < 0 ? t : std::min(timeout, t);
        }
        if (poll(p, 2, timeout) < 0 && errno != EINTR) fatal("poll: " + errstr(errno));
        signalfd_siginfo si;
        while (read(sfd, &si, sizeof si) == static_cast<ssize_t>(sizeof si)) {
            if (si.ssi_signo == SIGCHLD) continue;
            std::string why;
            if (!stop_sender_ok(si, why)) {
                log("ignored " + signal_name(static_cast<int>(si.ssi_signo)) + " " + why);
                continue;
            }
            begin_stop(static_cast<int>(si.ssi_signo));
        }
        reap_all();
        uint64_t n;
        if (read(EFD, &n, sizeof n) < 0) {}
        if (gone) shutdown(1, "the info directory was disconnected");
        for (;;) {
            std::shared_ptr<Request> r;
            {
                std::lock_guard<std::mutex> g(RQ_MU);
                if (RQ.empty()) break;
                r = RQ.front();
                RQ.pop_front();
            }
            {
                std::lock_guard<std::mutex> g(r->m);
                if (r->cancelled) continue;   // 寫的人已經拿到逾時的失敗，不做
                r->started = true;
                r->cv.notify_all();
            }
            std::string res = r->fn();
            std::lock_guard<std::mutex> g(r->m);
            r->result = res;
            r->done = true;
            r->cv.notify_all();
        }
        reap_all();
        if (!cg_later.empty()) retry_cgroups();
        if (stopping && mono_now() >= stop_deadline)
            shutdown(0, stop_why + "; init was still running after exit_grace " + seconds_text(O.exit_grace) + " s");
    }
}

}  // namespace d2
