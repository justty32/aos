// common.hpp：aos-daemon 各檔共用的型別與小工具（設定、天空、proc 表、起動時握住的 fd）。
#pragma once

#include <linux/filter.h>
#include <string>
#include <sys/types.h>
#include <utility>
#include <vector>

namespace d2 {

// 天空設定的一條（json 物件寫法見 README）：bind（src、dst、rw、beneath）、tmpfs（dst、size）、proc／dev（dst）、
// symlink（target、dst）、overlay（lower、dst；唯讀）。
struct NsEntry {
    std::string kind;   // bind tmpfs proc dev symlink overlay
    std::string src;    // bind：外面（daemon 起動前那一層）的絕對路徑；symlink：連結的目標
    std::string dst;    // 天空裡的絕對路徑
    bool rw = false;    // 只有 bind 用
    std::string beneath;   // bind：非空＝從這個外面的夾往下開 src（openat2 RESOLVE_BENEATH；出界或 symlink 帶出去就失敗）
    std::string size;      // tmpfs：非空＝大小上限（tmpfs 的 size=，例 64m）；空＝不給（Linux 的預設）
    std::vector<std::string> lower;   // overlay：外面的夾，第一個在最上面（跟 overlayfs 的 lowerdir 同序），至少兩個
    // 下面幾個只有 start -in（在另一隻的包裡起）時 daemon 自己填，設定檔裡寫不了
    std::string in_src;                      // bind：非空＝來源是 parent 天空裡的這個路徑（daemon 進 parent 的 mount namespace 開、
                                             // 一段 symlink 都不准經過、連底下的掛載一起複製）；src 那時是照 parent 的表換出來的外面路徑（只給人看）
    std::vector<std::string> in_lower;       // overlay：同上，每一層是 parent 天空裡的路徑
    std::string real;                        // in_src 時：照 parent 的表換出來的外面路徑（ns.json 的 real）
    std::vector<std::string> real_lower;
    std::string by;                          // ns.json 的 by；空＝start
    bool tun = false;   // dev：多一個 /dev/net/tun（只給 locks.landlock "scoped" 的，給網路 proc 開 pasta 這類用）
};

// 一個預定的掛載（設定展開後的樣子；symlink 不是掛載，不在這裡）。根 tmpfs 是第一個。
struct Mount {
    Mount() = default;
    Mount(std::string k, std::string s, std::string d, bool w) : kind(std::move(k)), src(std::move(s)), dst(std::move(d)), rw(w) {}
    std::string kind;   // tmpfs bind proc dev overlay aos cgroup（dev＝/dev 那塊 tmpfs；裡面的裝置檔是 bind）
    std::string src;    // bind 的來源（外面的路徑）；overlay 是 lower 用 : 接起來（只給文字的天空表看）；其他寫 "-"
    std::string dst;
    bool rw = false;
    std::vector<std::string> lower;   // overlay 的 lower（ns.json 照陣列寫）
    std::string beneath;              // bind 的 beneath（設定有寫才有）
    std::string size;                 // tmpfs 的 size（設定有寫才有）
    std::string real;                 // ns.json 的 real：daemon 實際開到的位置（daemon 握著的那一層看到的路徑）；空＝不寫
    std::vector<std::string> real_lower;   // overlay 每一層的 real
    std::string by = "start";         // ns.json 的 by：start（起動時照設定）、mount（跑的時候 ctl 掛的）、daemon（daemon 自己加的）
    std::string at;                   // ns.json 的 at：放上天空的時間（UTC）
    std::string in_src;               // 同 NsEntry（start -in：來源在 parent 的 mount namespace 裡開）
    std::vector<std::string> in_lower;
    bool from_parent = false;         // start -in：parent 的樹整個複製過來的那些（只為天空表對得上；不另外掛）
};

// start 收的設定檔（json）讀出來的樣子。
struct ProcConfig {
    std::string name;
    std::vector<std::string> argv;
    std::vector<std::string> env;      // "K=V"
    std::string cwd = "/";
    std::vector<NsEntry> ns;
    std::string root_size;             // 天空的根那塊 tmpfs 的大小上限；空＝不給
    int uid = 0;                       // 0＝天空裡的 0 號（外面的使用者本人）；N＞0＝subuid 範圍裡第 N 個
    std::vector<std::pair<std::string, std::string>> cgroup;   // cgroup 檔名 → 值（起動前寫進那隻的 cgroup）
    std::string stdout_path, stderr_path;   // 外面的路徑；空＝/dev/null
    std::string stdio;                 // 非空＝stdin/stdout/stderr 用 .aos/entry/stdio 交來、這個 token 底下的三個 fd（入口用；不能跟
                                       // stdout、stderr 一起寫；init 不收）【擬】
    std::string path;                  // 從哪個檔讀來的；start -json 的是 "-json (N bytes)"
    bool landlock = false;             // 設定寫了 locks.landlock: true（其他 proc 不管寫不寫都進；init 寫了才進）
    bool landlock_scoped = false;      // locks.landlock: "scoped"（網路 proc 用）：domain 不管檔案系統、只管訊號與 abstract socket，
                                       // 所以能在自己的 namespace 裡 mount；要 ABI 6、uid ≥ 1、不是 init、role "net"
    std::string role;                  // ""（一般）或 "net"（網路 proc：才准 scoped、dev tun，別人的 net {"proc"} 才能指它；
                                       // uid ≥ 1、不是 init、不在包裡起、不當 parent）——審查 F3：普通設定多寫一個鍵拿不到放寬
    std::string seccomp;               // locks.seccomp：""＝內建的擋單（預設）、"builtin"（同）、"off"、或外面的名單檔絕對路徑
    bool sc_default_allow = true;      // 名單檔的 "default"：allow（名單是擋的）或 deny（名單是放的）
    std::vector<int> sc_list;          // 名單檔解出來的號碼（load_seccomp_list 填）
    std::string net = "none";          // "none"（預設：自己一個 network namespace，只有 lo）、"host"（跟 daemon 同一個）或
                                       // "proc"（設定寫 {"proc": 名字}：網路 proc 開一個給它、經 unix socket 把 fd 交給 daemon）
    std::string net_proc;              // net proc：網路 proc 的名字
    std::string net_socket;            // net proc：網路 proc 天空裡的 socket 路徑（預設 /run/aos-net/ctl）
    // 下面兩個只有 init 的設定收；其他 proc 寫了就拒
    std::string daemon_access;         // 只收 "mount"（不寫也一樣）；"ptrace" 11-26 收掉了，寫了就拒
    std::string daemon_path;           // daemon 的目錄在 init 天空裡的位置；空＝/aos
};

// init（daemon 起的第一隻）碰 daemon 的目錄只有一種做法：目錄掛在它天空裡的 daemon_path（預設 /aos），有 cgroup 時
// cgroup 夾在 dirname(daemon_path)/cgroup，一個 cap 都不給，AOS_ROOT=daemon_path（ptrace 做法 11-26 收掉）
extern const char* const DEFAULT_DAEMON_PATH;   // "/aos"
std::string init_daemon_path(const ProcConfig& c);   // daemon_path 或 /aos
std::string init_cgroup_path(const ProcConfig& c);   // dirname(daemon_path)/cgroup

ProcConfig parse_config(const std::string& text, const std::string& path);   // 錯了丟 std::runtime_error("ConfigBad …")
// json 文字的括號最多疊幾層（字串裡的不算）；daemon（1 號）解外面給的 json 前先看，太深的不解（nlohmann 的 dump 是遞迴的）
const int JSON_MAX_DEPTH = 64;
bool json_depth_ok(const std::string& text);
// 設定與 seccomp 名單共用的 json 檢查：太深（json_depth_ok）、語法錯（錯誤字不帶原文）、同一個物件裡重複的鍵。回 "" 或原因（不帶 ConfigBad）
std::string json_problem(const std::string& text);
bool abs_path_ok(const std::string& p);   // 絕對、乾淨（沒有 . .. 空段、尾巴 /）的路徑
std::vector<Mount> plan_mounts(const ProcConfig& c);
// init 的天空不能自己用 daemon_path 與 cgroup 夾的位置：用了回 "ConfigBad …"，沒有回 ""
std::string init_ns_conflict(const ProcConfig& c, bool cgroup_on);
// start -in：查 child 的設定能不能在 parent 的包裡起（uid、net、proc／dev、路徑要在 parent 的 bind 上、rw 要那裡可寫），child 自己的
// 條目記下 parent 天空裡的路徑（in_src／in_lower）；prows＝parent 的樹複製過來後天空表該有的那幾行（不含 daemon 給 init 的 aos、cgroup，
// parent 的每個 tmpfs 位置多一行：上面蓋一塊新的空 tmpfs）。回 "" 或 "ConfigBad …"（out 是 daemon 實際拿去起的設定）
std::string inpack_config(const std::string& parent, const ProcConfig& pcfg, const std::vector<Mount>& pmounts,
                          const ProcConfig& child, ProcConfig& out, std::vector<Mount>& prows);
extern const char* const DEV_NODES[5];

// daemon 起動時握住的東西（之後換根進小世界，外面的檔案只能經這些 fd 碰）。
struct World {
    int rootfd = -1;       // 原本那一層的根（O_PATH）；讀設定檔用 openat2 RESOLVE_IN_ROOT
    int procfd = -1;       // 自己 PID namespace 的 procfs
    int hostprocfd = -1;   // 起動那一層的 procfs（查外面的 PID）
    int orignsfd = -1;     // 原本那一層的 mount namespace（組天空、跑的時候掛都先進這裡拿來源）
    int cgfd = -1;         // 交給 daemon 的 cgroup 夾；-1＝沒有
    std::string cg_host;   // 那個 cgroup 夾在外面的路徑
    std::string cg_note;   // 沒有 cgroup 時的原因
    bool setgroups_ok = true;   // 用了 newgidmap（false＝setgroups 被設成 deny）
    long subuid_start = 0, subuid_count = 0;   // 0＝沒有 subuid
    long host_uid = 0, host_gid = 0;
    int landlock_abi = 0;
    long host_pid = 0;     // daemon 自己在起動那一層的 PID
};
extern World W;

// 起動參數（main.cpp 讀，起動那一層與 daemon 都用）：預設值 ← daemon 設定檔（有給的話）← 命令列參數（後蓋前）
struct Options {
    std::string config_path;          // daemon 設定檔（外面的絕對路徑）；空＝只用命令列參數起
    std::string init_path;            // init 的設定檔（外面的路徑）；內嵌時是 "<config_path>#/init"；init_path 與 init_text 都空＝沒有 init
    std::string init_text;            // daemon 設定檔裡內嵌的 init 設定（json 文字）；空＝讀 init_path
    bool restart = true;              // init 死了：true＝restart、false＝exit
    int restart_limit = 5;            // window 秒內死超過這麼多次就不再起
    double restart_window = 60;
    bool restart_limit_stay = false;  // 到重起上限：false＝daemon 結束（exit，預設）、true＝留著、沒有 init（stay）
    bool exit_code_own = false;       // on_init_exit exit 時 daemon 的退出碼：false＝init 的（預設）、true＝自己的 EXIT_INIT_EXITED
    double exit_grace = 0;            // 收到結束訊號：先只對 init 送 SIGTERM，最多等這麼多秒，再全部 SIGKILL
    bool parent_death_exit = true;    // 起動那一層死了 daemon 跟著走（parent-death signal）；false＝stay
    bool cgroup_auto = true;
    std::string cgroup_path;          // --cgroup PATH／"cgroup": "PATH"：用這個已經交給自己的 cgroup 夾（起動那一層看到的絕對路徑）；空＝auto／off
    std::string cgroup_off_note = "--cgroup off";   // cgroup 關掉時 status 寫的原因（命令列或設定檔）
    bool subuid_auto = true;
    std::string exec_template;        // daemon 設定的 exec_template（一行的 json 物件）；空＝沒有（.aos/kernel/exec 起最上層的要 AOS_EXEC_CONFIG）
    std::string entry_path;           // aos-daemon-entry（入口）的路徑：跟 aos-daemon 同一個夾；讀不到就不擺入口
};
std::string seconds_text(double s);   // 2 → "2"、0.5 → "0.5"
inline bool has_init(const Options& o) { return !o.init_path.empty() || !o.init_text.empty(); }
const int EXIT_INIT_EXITED = 3;       // exit_code own：init 結束了、on_init_exit exit 時 daemon 的退出碼

// daemon.cpp：PID namespace 的 1 號。sync_fd 等起動那一層寫好 uid/gid 對照表再讀到自己在外面的 PID。
[[noreturn]] void daemon_main(const Options& o, int sync_fd);

// spawn.cpp：在主執行緒上叫（只有主執行緒 fork 與收屍）。
struct Spawned {
    pid_t pid = 0;                 // daemon 那一層的 PID
    long host_pid = 0;             // 起動那一層的 PID
    std::vector<Mount> mounts;
    std::string ns;               // 天空表（從 mountinfo 量的），一行一個掛載的文字
    std::string ns_json;          // 同一張表的 JSON 陣列（一行一個物件），跟 ns 一起量、一起換
    std::string ns_check;         // "ok" 或哪裡對不上
    std::vector<std::string> locks;
    std::string cgroup;            // cgroup 夾（W.cgfd 底下的相對路徑；在包裡起的是 parent 的夾/p-…），空＝沒有。行程在它的 self/
    std::vector<std::vector<sock_filter>> seccomp;   // 上了的 seccomp 過濾器，先上的在前（parent 的在前、自己的在最後）
    // daemon 替它開的 mount namespace（exec 之前量的）：ctl mount／umount、start -in 只進這一份；主行程後來自己 unshare 出去的不跟（審查 F2）
    dev_t mntns_dev = 0;
    ino_t mntns_ino = 0;
    // 同時量的：它的根那塊 tmpfs 的掛載 id（mnt_key）、它的 network namespace。進它的天空時先對（第二次審查 N1、N5）
    unsigned long long root_mnt = 0;
    dev_t netns_dev = 0;
    ino_t netns_ino = 0;
    // daemon 放進它天空的每個掛載：（掛載 id、放的位置）。起動時從 exec 前的 mountinfo 量；ctl mount 加、ctl umount 後拿掉不在的。
    // ctl umount 只卸「daemon 放在 DST 的那個」：proc 改名搬走的、經它放的 symlink 走到的別的掛載都不卸（第三次審查 M2）
    std::vector<std::pair<long, std::string>> mnt_at;
    // daemon 起它時替它開的 tmpfs 的 dev（根、設定的 tmpfs、/dev、start -in 蓋在 parent 那塊上的）：ctl mount 時不算可寫掛載
    std::vector<unsigned long long> priv_tmpfs;
    // start -in 時 daemon 蓋在 parent 的 tmpfs 上的那幾塊新 tmpfs 的掛載 id：ctl umount 不准卸（第 3 輪審查 L-3）。
    // 跟 mnt_at 一樣：ctl umount 後拿掉不在的，ctl mount 時丟掉新出現的 id 的舊紀錄（id 放出來會給新掛的，第 4 輪審查 L-A）
    std::vector<long> scrub_mnt;
    // start -in 時從 parent 複製來的掛載的 id（parent 根上的每個掛載連底下的、child 自己的 bind 從 parent 帶進來的子掛載）：ctl umount
    // 不准卸（README「要使用者定的」第 11 條甲，使用者 11-30「都先按推薦」【擬】）。跟 scrub_mnt 一樣跟著 ctl mount／umount 整理
    std::vector<long> copied_mnt;
};
// 在另一隻的包裡起（start -in）時 spawn 要的：parent 的 cgroup 夾、network namespace 的 fd、它上過的 seccomp 過濾器
struct Inside {
    std::string parent;            // 空＝不是在包裡起
    std::string cgroup;            // parent 的 cgroup 夾（空＝沒有 cgroup）
    int netfd = -1;                // parent 的 network namespace；-1＝自己開（net none）或用 daemon 的（net host）
    std::vector<std::vector<sock_filter>> seccomp;
    // net proc：網路 proc（主執行緒查過：活著、不是 init、uid ≥ 1、跟這隻的 uid 不同）；pid 0＝不用
    std::string netproc;
    pid_t netproc_pid = 0;
    int netproc_uid = 0;
    // parent 的天空：起的時候進它的 mount namespace 把整棵樹複製過來（pid 0＝不是在包裡起）；開路徑時用 parent 的 uid 的權限
    pid_t parent_pid = 0;
    int parent_uid = 0;
    dev_t parent_mntns_dev = 0;       // parent 的 Spawned 記的那份 mount namespace（審查 F2）
    ino_t parent_mntns_ino = 0;
    unsigned long long parent_root_mnt = 0;   // parent 的 Spawned 記的根那塊 tmpfs（第二次審查 N1）
    dev_t parent_netns_dev = 0;               // parent 的 Spawned 記的 network namespace（N5：netfd 要是它）
    ino_t parent_netns_ino = 0;
    std::vector<Mount> parent_rows;   // inpack_config 的 prows：插在根的後面
    int stdio[3] = {-1, -1, -1};      // 設定寫了 stdio：入口交來的 stdin/stdout/stderr（daemon 這邊的 fd）；-1＝照設定（/dev/null 或 stdout、stderr）
};
std::string spawn(const ProcConfig& cfg, bool init, long seq, Spawned& out, const Inside& in = Inside{});   // ""＝成功，否則 "代號 原因"
// real：開到的真實位置；id：新掛載的掛載 id。uid：那隻的 uid（建掛載點用它的權限，第三次審查 M3）
std::string live_mount(const Spawned& sp, int uid, const std::string& src, const std::string& dst, bool rw, std::string& real, long& id);
std::string live_umount(const Spawned& sp, const std::string& dst, std::vector<unsigned long long>& priv);   // priv：卸完還在的 priv_tmpfs
// fd 所在掛載的 id：有 STATX_MNT_ID_UNIQUE（Linux 6.8 起，不會重用）就用它，沒有就用舊的 id（最高位元記一下是哪種）；0＝量不到
unsigned long long mnt_key(int fd);
// 起不來的那隻（或卡住被 SIGKILL 的幫手）沒走掉時，它的 cgroup 夾刪不掉：記下來，主循環之後再刪（daemon.cpp；只在主執行緒叫）
void cgroup_remove_later(const std::string& cg);

// seccomp.cpp：x86_64 的手寫 BPF；擋的回 EPERM，別的架構與 x32 的呼叫殺掉整個行程
std::string load_seccomp_list(ProcConfig& c);              // locks.seccomp 是路徑時讀名單檔、名字換號碼；回 "" 或 "ConfigBad …"
std::vector<sock_filter> seccomp_filter(const ProcConfig& c);   // 空＝off（不上）
std::string seccomp_lock_line(const ProcConfig& c);        // locks 檔的那一行
size_t seccomp_builtin_count();
int syscall_number(const std::string& name);               // 不認得回 -1

// ns.cpp
std::string ns_table(pid_t pid, const std::vector<Mount>& planned, std::string& check, std::string& json);
std::vector<std::pair<long, std::string>> mount_points(pid_t pid);   // 它的 mountinfo：（掛載 id、位置）
std::string esc(const std::string& s);     // 空白、tab、換行、反斜線寫成 \040 這種八進位（跟 mountinfo 一樣）
std::string unesc(const std::string& s);   // 反過來

// util.cpp
std::string read_host_file(const std::string& path, std::string& err);   // 經 W.rootfd；err 空＝成功
std::string read_fd_at(int dirfd, const std::string& rel);              // 讀不到回空字串
std::vector<std::string> cg_subdirs(const std::string& cg);             // W.cgfd 底下 cg 夾裡的子夾名
int cg_rmtree(const std::string& cg);                                   // 由深到淺刪 cg 與底下的夾（試一次）；回 0 或 errno（不在＝0）
std::string iso_now();
double mono_now();
void log(const std::string& msg);   // "aos-daemon: msg" 寫到 stderr
int signal_number(const std::string& s);   // 認 9、KILL、SIGKILL；不認得回 0
std::string signal_name(int sig);
std::string errstr(int e);
// 錯誤字裡照抄外面給的字（名字、路徑、鍵）之前先過這關（審查 M1、L2，11-29）：超過 max 位元組、或帶 { [ " ' : = 或控制字元的
// 不照抄，換成 "<N bytes>"（設定整份放在 ctl 指令裡時，寫錯的行會把設定送進錯誤字，env 就在裡面；' : = 是第二輪審查 L-d：
// start 'name':'a1','TOKEN':'…'、TOKEN=… 這種沒有大括號的寫法）。StartFailed 帶的路徑（exec、open、chdir、bind source…）
// 用 max 256（第二輪審查 L-a）
std::string shown_word(const std::string& w, size_t max = 64);
// 設定裡的鍵、type 這種「字」：1～32 個英文字母、數字、_ . 才照抄，其餘 "<N bytes>"
std::string shown_key(const std::string& k);

}  // namespace d2
