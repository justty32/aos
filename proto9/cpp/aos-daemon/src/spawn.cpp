// spawn.cpp：起一隻 proc（fork 出來的子行程進原本那一層拿來源、根從零組天空、換根、上鎖、exec）與跑的時候掛、卸。
#include "common.hpp"

#include <algorithm>
#include <cerrno>
#include <dirent.h>
#include <sys/sysmacros.h>
#include <csignal>
#include <cstring>
#include <fcntl.h>
#include <grp.h>
#include <linux/capability.h>
#include <linux/landlock.h>
#include <linux/magic.h>
#include <linux/nsfs.h>
#include <linux/seccomp.h>
#include <linux/openat2.h>
#include <net/if.h>
#include <poll.h>
#include <sstream>
#include <sched.h>
#include <sys/mount.h>
#include <sys/fsuid.h>
#include <sys/ioctl.h>
#include <sys/prctl.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/statfs.h>
#include <sys/statvfs.h>
#include <sys/syscall.h>
#include <sys/un.h>
#include <sys/wait.h>
#include <unistd.h>

namespace d2 {

unsigned long long mnt_key(int fd) {
    struct statx sx{};
    if (statx(fd, "", AT_EMPTY_PATH | AT_SYMLINK_NOFOLLOW, STATX_MNT_ID_UNIQUE, &sx) == 0 && (sx.stx_mask & STATX_MNT_ID_UNIQUE))
        return sx.stx_mnt_id;
    if (statx(fd, "", AT_EMPTY_PATH | AT_SYMLINK_NOFOLLOW, STATX_MNT_ID, &sx) == 0 && (sx.stx_mask & STATX_MNT_ID))
        return sx.stx_mnt_id | (1ull << 63);
    return 0;
}

namespace {

// securebits：noroot、no_setuid_fixup、keep_caps_locked、no_cap_ambient_raise，全部鎖住
const unsigned long SECBITS = 0x01 | 0x02 | 0x04 | 0x08 | 0x20 | 0x40 | 0x80;

int report_fd = -1;

[[noreturn]] void die(const std::string& step, int e) {
    std::string m = "E" + step + ": " + errstr(e) + "\n";
    if (write(report_fd, m.data(), m.size()) < 0) {}
    _exit(127);
}

void say(int fd, const std::string& m) {
    if (write(fd, m.data(), m.size()) < 0) {}
}

int openat2_in(int root, const std::string& rel, int flags) {
    open_how how{};
    how.flags = static_cast<unsigned long long>(flags | O_CLOEXEC);
    how.resolve = RESOLVE_IN_ROOT | RESOLVE_NO_MAGICLINKS;
    return static_cast<int>(syscall(SYS_openat2, root, rel.empty() ? "." : rel.c_str(), &how, sizeof how));
}

// 審查 F2：要進 pid 那隻的天空時（ctl mount／umount、start -in），nsfd（它的 /proc/<PID>/ns/mnt）要是 daemon 替它開的那份（dev、ino），
// 而且它還在 daemon 的 user namespace 裡。主行程自己 unshare 了 user＋mount namespace 的話，那份屬於它的 user namespace，daemon 掛進去的
// 東西沒鎖住、它有 CAP_SYS_ADMIN（mount_setattr 清得掉唯讀，Landlock 不管 mount_setattr）；只開 user namespace 的話它能 chroot，
// /proc/<PID>/root 就不是 daemon 給的根。user namespace 一旦離開就回不來，所以先開好 root、ns 的 fd 再查：查過就表示 fd 是在那之前拿的。
// 回 ""＝可以進；否則是原因
std::string ns_not_ours(pid_t pid, int nsfd, dev_t dev, ino_t ino) {
    struct stat a, b, c;
    if (fstat(nsfd, &a) != 0) return "stat its mount namespace: " + errstr(errno);
    if (dev == 0 && ino == 0) return "no mount namespace was recorded for it";
    if (a.st_dev != dev || a.st_ino != ino)
        return "its main process is in a mount namespace that is not the one the daemon made for it (it unshared its own); not followed";
    if (fstatat(W.procfd, (std::to_string(pid) + "/ns/user").c_str(), &b, 0) != 0) return "stat its user namespace: " + errstr(errno);
    if (fstatat(W.procfd, "self/ns/user", &c, 0) != 0) return "stat the daemon's user namespace: " + errstr(errno);
    if (b.st_dev != c.st_dev || b.st_ino != c.st_ino)
        return "its main process is in a user namespace that is not the daemon's (it unshared its own), so its root is not the one the daemon made; not followed";
    return "";
}

// 天空裡的路徑 → 相對於根的相對路徑（"/a/b" → "a/b"）
std::string rel_of(const std::string& p) { return p.size() > 1 ? p.substr(1) : ""; }

void fs_as(int uid, bool on);
long mnt_id(int fd);

// start -in 時 child 的掛載點怎麼建（第二次審查 N4）。in＝true：路上一段 symlink 都不准經過（parent 在它可寫的地方放的 symlink
// 帶不走掛載點）；要建夾或空檔時，上一層在 daemon 這次新開的掛載上（child 的根、tmpfs、proc、dev、蓋在 parent tmpfs 上的那塊，
// fresh 記它們的掛載 id）用 daemon 的權限，在從 parent 拿來的掛載上用 parent 的 uid（fs_as）：parent 自己建不了的地方，daemon 不替它建
// ctl mount（第三次審查 M3）照同一條規則：in＝true、uid＝那隻的 uid、fresh 只有它的根（daemon 做的唯讀 tmpfs）。
// 根是唯讀的，所以在根裡建掛載點要經 rw_root（第三次審查 M1）：根那塊掛載的私有複製（open_tree 不帶 AT_RECURSIVE、還沒掛上），只把這份
// 改成可寫、經它建，proc 自己看的那塊從頭到尾都是唯讀的。root＝proc 的根（-1＝不是 ctl mount），rw_root＝做好的那份（-1＝還沒做）
struct PointRule {
    bool in = false;
    int uid = 0;
    std::vector<long> fresh;
    int root = -1;
    int rw_root = -1;
};
PointRule PR;
// daemon 替這隻新開的 tmpfs（根、設定的 tmpfs、/dev、start -in 蓋在 parent 那塊上的）的 dev：每次起都是新的、主機與別隻看不到，
// 不算可寫掛載（README「可寫掛載裡的掛載只能在第一層」；審查 6b0b00618 第 1 條）。ctl mount 時從 Spawned::priv_tmpfs 拿
std::vector<dev_t> PRIV;
bool priv_dev(dev_t d) { return std::find(PRIV.begin(), PRIV.end(), d) != PRIV.end(); }
void note_priv(int fd) {
    struct stat st;
    if (fstat(fd, &st) == 0) PRIV.push_back(st.st_dev);
}
// start -in 時 scrub_copied 蓋在 parent 的 tmpfs 上的那幾塊新 tmpfs 的掛載 id：ctl umount 不准卸（卸了 parent 那塊就露給 child，
// 第 3 輪審查 L-3）。起動回報的 B 行帶出去（" S<id>,..."），存在 Spawned::scrub_mnt
std::vector<long> SCRUB;
// start -in 時從 parent 複製來的掛載的 id（根上每個掛載連底下的、child 自己的 bind 從 parent 帶進來的子掛載；SCRUB 那幾塊不算）：
// ctl umount 不准卸（卸了 parent 的遮罩或唯讀 bind，child 就看得到、寫得到 parent 擋給自己的；README「要使用者定的」第 11 條甲，
// 使用者 11-30「都先按推薦」【擬】）。起動回報的 B 行帶出去（" C<id>,..."），存在 Spawned::copied_mnt
std::vector<long> COPIED;

int open_point(int root, const std::string& rel, int flags) {
    if (!PR.in) return openat2_in(root, rel, flags);
    open_how how{};
    how.flags = static_cast<unsigned long long>(flags | O_CLOEXEC);
    how.resolve = RESOLVE_IN_ROOT | RESOLVE_NO_SYMLINKS | RESOLVE_NO_MAGICLINKS;
    return static_cast<int>(syscall(SYS_openat2, root, rel.empty() ? "." : rel.c_str(), &how, sizeof how));
}

int set_attr(int dfd, const char* path, unsigned flags, uint64_t set, uint64_t clr = 0, uint64_t propagation = 0);

// ctl mount：pfd（proc 的根那塊掛載上的夾，從根算是 prel）在 PR.rw_root 裡的同一個夾；還沒做 rw_root 就先做。回 O_PATH fd 或 -1（errno）。
// 做不出來（例如哪天這種掛載不給複製）就失敗，不退回去改 proc 的根
int in_rw_root(int pfd, const std::string& prel) {
    if (PR.rw_root < 0) {
        int c = open_tree(PR.root, "", OPEN_TREE_CLONE | OPEN_TREE_CLOEXEC | AT_EMPTY_PATH);
        if (c < 0) return -1;
        if (set_attr(c, "", AT_EMPTY_PATH, 0, MOUNT_ATTR_RDONLY) != 0) {
            int e = errno;
            close(c);
            errno = e;
            return -1;
        }
        PR.rw_root = c;
    }
    open_how how{};
    how.flags = O_PATH | O_DIRECTORY | O_CLOEXEC;
    how.resolve = RESOLVE_BENEATH | RESOLVE_NO_SYMLINKS | RESOLVE_NO_MAGICLINKS | RESOLVE_NO_XDEV;
    int q = static_cast<int>(syscall(SYS_openat2, PR.rw_root, prel.empty() ? "." : prel.c_str(), &how, sizeof how));
    if (q < 0) return -1;
    struct stat a, b;
    if (fstat(q, &a) != 0 || fstat(pfd, &b) != 0 || a.st_dev != b.st_dev || a.st_ino != b.st_ino) {
        close(q);
        errno = EXDEV;
        return -1;
    }
    return q;
}

// 在 pfd 底下建 name（夾；或空檔：O_EXCL，已經在的不打開；link 非空＝指到 link 的 symlink）；回 0 或 -1（errno 照留）。
// prel：pfd 從根算的相對路徑（ctl mount 在唯讀的根裡建時要）
int make_at(int pfd, const std::string& name, bool dir, const std::string& link = "", const std::string& prel = "") {
    bool as_parent = PR.in && std::find(PR.fresh.begin(), PR.fresh.end(), mnt_id(pfd)) == PR.fresh.end();
    if (as_parent) fs_as(PR.uid, false);
    auto mk = [&](int at) {
        return !link.empty() ? symlinkat(link.c_str(), at, name.c_str())
               : dir         ? mkdirat(at, name.c_str(), 0755)
                             : openat(at, name.c_str(), O_CREAT | O_EXCL | O_WRONLY | O_CLOEXEC | O_NOFOLLOW, 0644);
    };
    int r = mk(pfd);
    // ctl mount：proc 的根是唯讀的，經那份私有、可寫的複製建（根以外唯讀的地方照舊 EROFS）
    if (r < 0 && errno == EROFS && PR.root >= 0 && !as_parent && link.empty() && mnt_id(pfd) == mnt_id(PR.root)) {
        int q = in_rw_root(pfd, prel);
        if (q < 0) die("make the mount point " + name + " through a private writable copy of the read-only root", errno);
        r = mk(q);
        int e = errno;
        close(q);
        errno = e;
    }
    int e = errno;
    if (link.empty() && !dir && r >= 0) {
        close(r);
        r = 0;
    }
    if (as_parent) fs_as(PR.uid, true);
    errno = e;
    return r;
}

// 在 root（天空的根）底下 mkdir -p 到 path 的上一層，回上一層的 fd；last 是最後一段。
// 每一段都用 RESOLVE_IN_ROOT 從根開：天空裡的 symlink（含絕對路徑的）都只在天空裡解，不會碰到外面（start -in 時一段都不准經過）。
int parent_dir(int root, const std::string& path, std::string& last) {
    std::string rel = rel_of(path);
    size_t slash = rel.rfind('/');
    last = slash == std::string::npos ? rel : rel.substr(slash + 1);
    std::string up = slash == std::string::npos ? "" : rel.substr(0, slash);
    for (size_t i = 0; i <= up.size(); ++i) {
        if (i != up.size() && up[i] != '/') continue;
        std::string pre = up.substr(0, i);
        size_t s2 = pre.rfind('/');
        std::string pp = s2 == std::string::npos ? "" : pre.substr(0, s2);
        std::string name = s2 == std::string::npos ? pre : pre.substr(s2 + 1);
        if (name.empty()) continue;
        int pfd = open_point(root, pp, O_PATH | O_DIRECTORY);
        if (pfd < 0) return -1;
        int r = make_at(pfd, name, true, "", pp);
        int e = errno;
        close(pfd);
        if (r != 0 && e != EEXIST) {
            errno = e;
            return -1;
        }
    }
    return open_point(root, up, O_PATH | O_DIRECTORY);
}

// 建掛載點（夾或空檔），回它的 O_PATH fd；已經在就直接用（唯讀的地方也行）
int mkpoint(int root, const std::string& path, bool dir) {
    int have = open_point(root, rel_of(path), O_PATH | (dir ? O_DIRECTORY : 0));
    if (have >= 0) return have;
    if (PR.in && errno == ELOOP) return -1;
    std::string last;
    int pfd = parent_dir(root, path, last);
    if (pfd < 0) return -1;
    std::string rel = rel_of(path);
    int r = make_at(pfd, last, dir, "", rel.size() > last.size() ? rel.substr(0, rel.size() - last.size() - 1) : "");
    int e = errno;
    close(pfd);
    if (r < 0 && e != EEXIST) {
        errno = e;
        return -1;
    }
    return open_point(root, rel_of(path), O_PATH | (dir ? O_DIRECTORY : 0));
}

// 建不了掛載點：說原因（start -in 時是 symlink 擋下的就說）
[[noreturn]] void point_die(const std::string& dst, int e) {
    die("mount point " + dst + (PR.in && e == ELOOP ? " (a symlink is on the way; give the real path)" : ""), e);
}

int set_attr(int dfd, const char* path, unsigned flags, uint64_t set, uint64_t clr, uint64_t propagation) {
    mount_attr a{};
    a.attr_set = set;
    a.attr_clr = clr;
    a.propagation = propagation;
    return mount_setattr(dfd, path, flags, &a, sizeof a);
}

// fd 指到的真實位置（照這個行程的根看：子行程進了 daemon 握著的那一層之後，就是那一層看到的路徑）；讀不到回空
std::string fd_path(int fd) {
    char buf[4096];
    ssize_t n = readlinkat(W.procfd, ("self/fd/" + std::to_string(fd)).c_str(), buf, sizeof buf - 1);
    return n > 0 ? std::string(buf, static_cast<size_t>(n)) : std::string();
}

// 外面的一個路徑先 O_PATH 開（beneath 非空：從那個夾往下開，openat2 的 RESOLVE_BENEATH＋RESOLVE_NO_MAGICLINKS，.. 或 symlink
// 帶出那個夾就失敗），讀出真實位置（real），再從這個 fd 複製成一個還沒掛上的掛載；底下有鎖住的子掛載時只能連它們一起帶
// （sky-1125 坑 5）。失敗回 -1、errno 是那一步的，step 說是哪一步
int open_src(const std::string& src, const std::string& beneath, int flags, const std::string& what, std::string& step) {
    int fd;
    if (beneath.empty()) {
        fd = open(src.c_str(), O_PATH | O_CLOEXEC | flags);
        int e = errno;
        if (fd < 0) step = what + " " + shown_word(src, 256);
        errno = e;
        return fd;
    }
    int b = open(beneath.c_str(), O_PATH | O_CLOEXEC | O_DIRECTORY);
    if (b < 0) {
        int e = errno;
        step = what.substr(0, what.find(' ')) + " beneath " + shown_word(beneath, 256);
        errno = e;
        return -1;
    }
    std::string rel = src == beneath ? "." : src.substr(beneath == "/" ? 1 : beneath.size() + 1);
    open_how how{};
    how.flags = static_cast<unsigned long long>(O_PATH | O_CLOEXEC | flags);
    how.resolve = RESOLVE_BENEATH | RESOLVE_NO_MAGICLINKS;
    fd = static_cast<int>(syscall(SYS_openat2, b, rel.c_str(), &how, sizeof how));
    int e = errno;
    close(b);
    errno = e;
    if (fd < 0)
        step = what + " " + shown_word(src, 256) + " beneath " + shown_word(beneath, 256) +
               (e == EXDEV ? " (a .. or a symlink leads out of " + shown_word(beneath, 256) + ")"
                           : e == ELOOP ? " (a /proc magic link or too many symlinks)" : "");
    errno = e;
    return fd;
}

// 可寫 bind 的來源是哪個檔案系統的哪個夾（src_id 量；nest_problem 用）。README「可寫來源不能巢狀」【擬，main 加；可以單獨撤】
struct SrcId {
    bool ok = false;
    dev_t dev = 0;        // mountinfo 的 major:minor（同一塊檔案系統的每個 bind 都一樣）
    std::string path;     // 在那塊檔案系統裡的路徑（mountinfo 的 root 欄＋掛載點以下那段）
    std::string real;     // 開到的位置（給訊息看）
    dev_t sdev = 0;       // stat 的 dev、ino（「同一個夾」用）
    ino_t sino = 0;
};
SrcId src_id(int fd);
std::string nest_problem(int root, const std::string& dst, const SrcId& s, int clone, bool* pin = nullptr);

int clone_src(const std::string& src, const std::string& beneath, std::string& real, std::string& step, SrcId* sid = nullptr) {
    int fd = open_src(src, beneath, 0, "bind source", step);
    if (fd < 0) return -1;
    real = fd_path(fd);
    if (sid) *sid = src_id(fd);
    int c = open_tree(fd, "", OPEN_TREE_CLONE | OPEN_TREE_CLOEXEC | AT_EMPTY_PATH);
    if (c < 0 && errno == EINVAL) c = open_tree(fd, "", OPEN_TREE_CLONE | OPEN_TREE_CLOEXEC | AT_EMPTY_PATH | AT_RECURSIVE);
    int e = errno;
    close(fd);
    errno = e;
    if (c < 0) step = "bind source " + shown_word(src, 256);
    return c;
}

// 新開一塊檔案系統（tmpfs、proc）成還沒掛上的掛載：fsopen／fsconfig／fsmount（不經路徑）。失敗回 -1，step 說是哪一步
int new_fs(const char* type, uint64_t attrs, const std::vector<std::pair<std::string, std::string>>& opts, std::string& step) {
    int fs = fsopen(type, FSOPEN_CLOEXEC);
    if (fs < 0) {
        step = std::string("fsopen ") + type;
        return -1;
    }
    int m = -1;
    for (const auto& [k, v] : opts)
        if (fsconfig(fs, FSCONFIG_SET_STRING, k.c_str(), v.c_str(), 0) != 0) {
            step = std::string(type) + " option " + k + "=" + v;
            break;
        }
    if (step.empty()) {
        if (fsconfig(fs, FSCONFIG_CMD_CREATE, nullptr, nullptr, 0) != 0) step = std::string("create ") + type;
        else if ((m = fsmount(fs, FSMOUNT_CLOEXEC, attrs)) < 0) step = std::string("fsmount ") + type;
    }
    int e = errno;
    close(fs);
    errno = e;
    return m;
}

// overlay（唯讀，沒有 upper）：用 fsopen／fsconfig／fsmount 疊成一個還沒掛上的掛載（跟 bind 的 clone 一樣之後再 attach）。
// lower 是量 real 時開的那些 fd（上層在前），交給 overlay，不照外面的路徑再解一次；前兩種一次給一層，沒有一整串 255 字的上限。依 Linux 新舊三種給法
// （版本照 Linux 原始碼；12-01 審查 M2 更正【擬】）：
//   0. 6.15 起：SET_FD "lowerdir+"，直接給 fd（overlay 的 lowerdir+ 6.13 起收 fd，但 fsconfig 的 SET_FD 到 6.15 才改用 fget_raw、
//      收 O_PATH 的 fd）；
//   1. 6.7 起：SET_STRING "lowerdir+" "/proc/self/fd/N"（overlay 跟著這個連結走到同一個夾）；
//   2. 更舊：一個 "lowerdir"，值是 "/proc/self/fd/N:…" 整串，整串超過 255 字就放不下（約 14 層）。
// 失敗、而且是「這版 Linux 不認這種給法」的那幾種，才換下一種：
//   第 0 種第一層 EBADF（6.14 以前 fsconfig 自己用 fget 拿 fd，O_PATH 的 fd 拿不到，overlay 還沒看到就回；公司 WSL 6.6 實測）
//     或 EINVAL（lowerdir+ 只收字串、不收 fd：照主線原始碼碰不到，6.15 以前 fsconfig 先回 EBADF；留給 backport 的組合）；
//   第 1 種第一層 EINVAL（6.5～6.6 主線：overlay 已經走新的掛載介面，不認得 lowerdir+ 這個鍵）；
//   第 1 種 create overlay 回 EINVAL（6.4 以前：overlay 還走舊的掛載介面，fsconfig 對任何字串鍵都只先存起來、回 0
//     （legacy_parse_param），每層 lowerdir+ 都「成功」，到 FSCONFIG_CMD_CREATE 交給 overlay 自己解析才因為不認得 lowerdir+ 回
//     EINVAL；以前只看 "overlay lower 1"，這種 Linux 上永遠起不來。12-01 審查 M1【擬】；這台 6.6 驗不到，照原始碼推的）。
// 其他 errno、或第一層以後才失敗，當真的錯，不換。上面這幾種 EINVAL 也可能是真的錯（例：第一層的檔案系統 overlay 不收），那就換了
// 也照樣失敗；所以都失敗時報第一個失敗的 step 與 errno（第 0 種的 EBADF 只說「這版 fsconfig 不收 O_PATH 的 fd」，後面還有試的就
// 跳過它），其他幾種的原因附在 step 後面的 [...] 裡，不讓後面的（例：層數多時第 2 種的「do not fit」＋E2BIG）蓋掉真原因（審查 L1【擬】）。
// 失敗回 -1、errno 是那一步的，step 說是哪一步
int overlay_mount(const std::vector<int>& lower, std::string& step) {
    static const char* const FORM[3] = {"lowerdir+ fd", "lowerdir+ /proc/self/fd/N", "one lowerdir string"};
    struct Fail {
        int tier;
        std::string step;
        int e;
    };
    std::vector<Fail> fails;
    for (int tier = 0; tier < 3; ++tier) {
        int m = -1;
        std::string s;
        int fs = fsopen("overlay", FSOPEN_CLOEXEC);
        if (fs < 0) {
            fails.push_back({tier, "fsopen overlay", errno});
            break;
        }
        std::string joined;
        for (size_t k = 0; k < lower.size() && s.empty(); ++k) {
            std::string p = "/proc/self/fd/" + std::to_string(lower[k]);
            int r = tier == 0 ? fsconfig(fs, FSCONFIG_SET_FD, "lowerdir+", nullptr, lower[k])
                    : tier == 1 ? fsconfig(fs, FSCONFIG_SET_STRING, "lowerdir+", p.c_str(), 0)
                                : (joined += (k ? ":" : "") + p, 0);
            if (r != 0) s = "overlay lower " + std::to_string(k + 1);
        }
        if (s.empty() && tier == 2 && joined.size() > 255) {
            // 「6.7+ 一層一層收」的提示只在第 1 種是因為不認得 lowerdir+ 才換過來時給；第 1 種是在 create 才敗（這版認得 lowerdir+、
            // 敗的是層本身）時不給，免得像在說這版 Linux 太舊（12-01 第二輪審查 L-1【擬】）
            bool plus_unknown = !fails.empty() && fails.back().tier == 1 && fails.back().step == "overlay lower 1" &&
                                fails.back().e == EINVAL;
            s = "overlay: " + std::to_string(lower.size()) + " layers do not fit this Linux's 255-byte lowerdir option" +
                (plus_unknown ? " (Linux 6.7+ takes them one by one)" : "");
            errno = E2BIG;
        } else if (s.empty() && tier == 2 && fsconfig(fs, FSCONFIG_SET_STRING, "lowerdir", joined.c_str(), 0) != 0) {
            s = "overlay lowerdir";
        }
        if (!s.empty()) {
            // 上面已經失敗
        } else if (fsconfig(fs, FSCONFIG_SET_FLAG, "ro", nullptr, 0) != 0) s = "overlay ro";
        else if (fsconfig(fs, FSCONFIG_CMD_CREATE, nullptr, nullptr, 0) != 0) s = "create overlay";
        else if ((m = fsmount(fs, FSMOUNT_CLOEXEC, MOUNT_ATTR_RDONLY | MOUNT_ATTR_NOSUID | MOUNT_ATTR_NODEV)) < 0) s = "fsmount overlay";
        int e = errno;
        close(fs);
        if (m >= 0) return m;
        fails.push_back({tier, s, e});
        bool next = (s == "overlay lower 1" && (e == EINVAL || (tier == 0 && e == EBADF))) ||
                    (tier == 1 && s == "create overlay" && e == EINVAL);
        if (!next) break;
    }
    size_t p = fails.size() > 1 && fails[0].tier == 0 && fails[0].e == EBADF ? 1 : 0;
    step = fails[p].step;
    if (fails.size() > 1) {
        step += std::string(" [as ") + FORM[fails[p].tier] + "; the other forms failed too:";
        for (size_t i = 0; i < fails.size(); ++i)
            if (i != p) step += std::string(" ") + FORM[fails[i].tier] + ": " + fails[i].step + ": " + errstr(fails[i].e) + ";";
        step.back() = ']';
    }
    errno = fails[p].e;
    return -1;
}

bool is_dir_fd(int fd) {
    struct stat st;
    return fstat(fd, &st) == 0 && S_ISDIR(st.st_mode);
}

std::string layout_problem(int root, const std::string& dst, bool rw_new, std::string* where_out = nullptr);
[[noreturn]] void layout_die(const std::string& msg);
std::string landed_problem(int root, int t, int m, const std::string& dst, const SrcId* pin, const std::string& where);
[[noreturn]] void take_back(int m, const std::string& dst, const std::string& bad);

// 複製來的掛載掛進天空：nosuid、（nodev）、唯讀與否；傳播設成 private（daemon 握著的那一層是 slave、會收外面的掛卸，
// 複製出來的那份要是不改，天空會在背後跟著外面變）。唯讀時 AT_RECURSIVE 把來源底下帶進來的掛載也一起改唯讀（審查 L2：所以
// sub_problem 只要看可寫的 bind）
void attach(int clone, int root, const std::string& dst, bool rw, bool nodev, const std::string& what, const SrcId* sid = nullptr) {
    std::string where;
    if (std::string bad = layout_problem(root, dst, false, &where); !bad.empty()) layout_die(bad);
    bool pin = false;
    if (rw && sid)
        if (std::string bad = nest_problem(root, dst, *sid, clone, &pin); !bad.empty()) layout_die(bad);
    int t = mkpoint(root, dst, is_dir_fd(clone));
    if (t < 0) point_die(dst, errno);
    uint64_t set = MOUNT_ATTR_NOSUID | (nodev ? MOUNT_ATTR_NODEV : 0) | (rw ? 0 : MOUNT_ATTR_RDONLY);
    if (set_attr(clone, "", AT_EMPTY_PATH | AT_RECURSIVE, set, 0, MS_PRIVATE) != 0) die("set flags on " + what, errno);
    if (move_mount(clone, "", t, "", MOVE_MOUNT_F_EMPTY_PATH | MOVE_MOUNT_T_EMPTY_PATH) != 0) die("attach " + what, errno);
    if (std::string bad = landed_problem(root, t, clone, dst, pin ? sid : nullptr, where); !bad.empty()) take_back(clone, dst, bad);
    close(t);
    close(clone);
}

// 新開一塊檔案系統掛到天空的 dst（掛載點用 fd，不經 /proc/self/fd 的路徑）
void mount_fs(int root, const std::string& dst, const char* type, uint64_t attrs,
              const std::vector<std::pair<std::string, std::string>>& opts) {
    std::string where;
    if (std::string bad = layout_problem(root, dst, false, &where); !bad.empty()) layout_die(bad);
    int t = mkpoint(root, dst, true);
    if (t < 0) point_die(dst, errno);
    std::string step;
    int m = new_fs(type, attrs, opts, step);
    if (m < 0) die(step + " at " + dst, errno);
    if (move_mount(m, "", t, "", MOVE_MOUNT_F_EMPTY_PATH | MOVE_MOUNT_T_EMPTY_PATH) != 0)
        die(std::string("mount ") + type + " at " + dst, errno);
    if (std::string bad = landed_problem(root, t, m, dst, nullptr, where); !bad.empty()) take_back(m, dst, bad);
    PR.fresh.push_back(mnt_id(m));   // daemon 新開的：上面的掛載點用 daemon 的權限建（start -in，N4）
    if (std::string(type) == "tmpfs") note_priv(m);
    close(m);
    close(t);
}

std::vector<std::pair<std::string, std::string>> tmpfs_opts(const char* mode, const std::string& size) {
    std::vector<std::pair<std::string, std::string>> o{{"mode", mode}};
    if (!size.empty()) o.emplace_back("size", size);
    return o;
}

void set_caps(uint64_t caps) {
    __user_cap_header_struct h{_LINUX_CAPABILITY_VERSION_3, 0};
    __user_cap_data_struct d[2]{};
    d[0].effective = d[0].permitted = d[0].inheritable = static_cast<uint32_t>(caps);
    d[1].effective = d[1].permitted = d[1].inheritable = static_cast<uint32_t>(caps >> 32);
    if (syscall(SYS_capset, &h, d) != 0) die("capset", errno);
}

struct LandlockAttr {
    uint64_t fs, net, scoped;
};

// net none：剛開的 network namespace 裡只有 lo、而且是關的；打開它（127.0.0.1、::1 由核心自己加上）。要 CAP_NET_ADMIN，所以在丟 caps 之前做
void loopback_up() {
    int s = socket(AF_INET, SOCK_DGRAM | SOCK_CLOEXEC, 0);
    if (s < 0) die("socket for lo", errno);
    ifreq r{};
    strncpy(r.ifr_name, "lo", IFNAMSIZ - 1);
    if (ioctl(s, SIOCGIFFLAGS, &r) != 0) die("get lo flags", errno);
    r.ifr_flags = static_cast<short>(r.ifr_flags | IFF_UP | IFF_RUNNING);
    if (ioctl(s, SIOCSIFFLAGS, &r) != 0) die("bring lo up", errno);
    close(s);
}

// net {"proc": X}：向網路 proc 要一個 network namespace（子行程裡、丟 caps 之前叫）。經 X 的 /proc/<PID>/root 找它天空裡的
// socket（RESOLVE_IN_ROOT，symlink 帶不出去），送 "attach <名字> <PID>\n"，收 "ok\n"＋一個 fd（SCM_RIGHTS）或 "err <原因>\n"。
// fd 要是 network namespace、屬於 X 開的 user namespace（上一層是 daemon 的、擁有者是 X 的 uid）、不是 X 自己那份；查過才 setns。
// 收發各最多 NET_WAIT 秒（整個起動另有 10 秒）
const int NET_WAIT = 5;
void join_net_proc(const ProcConfig& cfg, const Inside& in) {
    const std::string who = "net proc " + in.netproc;
    std::string base = std::to_string(in.netproc_pid);
    int rootfd = openat(W.procfd, (base + "/root").c_str(), O_PATH | O_DIRECTORY | O_CLOEXEC);
    if (rootfd < 0) die("open the root of " + who, errno);
    // socket 本身先 O_PATH｜O_NOFOLLOW 開（中間的 symlink 只在它天空裡解）、要真的是 socket；connect 經 /proc/self/fd/N 連那個 inode
    // （名字是 symlink 時直接 connect 會照這個子行程的根解、連到外面的 socket 去）
    const std::string& sp = cfg.net_socket;
    int sfd = openat2_in(rootfd, rel_of(sp), O_PATH | O_NOFOLLOW);
    if (sfd < 0) die(who + ": open " + sp + " in its ns", errno);
    close(rootfd);
    struct stat sst;
    if (fstat(sfd, &sst) != 0) die(who + ": stat " + sp, errno);
    if (!S_ISSOCK(sst.st_mode)) die(who + ": " + sp + " in its ns is not a unix socket", ENOTSOCK);
    int s = socket(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0);
    if (s < 0) die("socket", errno);
    timeval tv{NET_WAIT, 0};
    setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof tv);
    setsockopt(s, SOL_SOCKET, SO_SNDTIMEO, &tv, sizeof tv);
    sockaddr_un a{};
    a.sun_family = AF_UNIX;
    std::string via = "self/fd/" + std::to_string(sfd);
    strncpy(a.sun_path, via.c_str(), sizeof a.sun_path - 1);
    // 相對的名字照 cwd 解：cwd 換到 daemon 那一層的 procfs（之後組天空時會再 fchdir 到根）
    if (fchdir(W.procfd) != 0) die("chdir to the daemon's procfs", errno);
    if (connect(s, reinterpret_cast<sockaddr*>(&a), sizeof a) != 0) die(who + ": connect " + sp, errno);
    close(sfd);
    // 審查 F4：連到的要是網路 proc 自己開的 socket——聽的那邊的 uid（照 daemon 這層算）要是它的 uid；不是就什麼都不送
    //（它天空裡看得到的別的 socket，例如使用者 bind 進去的，不會收到 attach）
    ucred pc{};
    socklen_t pcl = sizeof pc;
    if (getsockopt(s, SOL_SOCKET, SO_PEERCRED, &pc, &pcl) != 0) die(who + ": SO_PEERCRED on " + sp, errno);
    if (static_cast<int>(pc.uid) != in.netproc_uid)
        die(who + ": " + sp + " in its ns is held by uid " + std::to_string(static_cast<int>(pc.uid)) + ", not the net proc's uid (" +
            std::to_string(in.netproc_uid) + "); nothing sent", EPERM);
    std::string req = "attach " + cfg.name + " " + std::to_string(getpid()) + "\n";
    if (send(s, req.data(), req.size(), MSG_NOSIGNAL) != static_cast<ssize_t>(req.size())) die(who + ": send", errno);
    char buf[512];
    alignas(cmsghdr) char cbuf[CMSG_SPACE(sizeof(int) * 4)];
    iovec iov{buf, sizeof buf - 1};
    msghdr mh{};
    mh.msg_iov = &iov;
    mh.msg_iovlen = 1;
    mh.msg_control = cbuf;
    mh.msg_controllen = sizeof cbuf;
    ssize_t n = recvmsg(s, &mh, MSG_CMSG_CLOEXEC);
    if (n < 0) die(who + (errno == EAGAIN ? " did not answer within " + std::to_string(NET_WAIT) + " s" : ": receive"),
                   errno == EAGAIN ? ETIMEDOUT : errno);
    close(s);
    std::vector<int> fds;
    for (cmsghdr* c = CMSG_FIRSTHDR(&mh); c; c = CMSG_NXTHDR(&mh, c))
        if (c->cmsg_level == SOL_SOCKET && c->cmsg_type == SCM_RIGHTS)
            for (size_t k = 0; k < (c->cmsg_len - CMSG_LEN(0)) / sizeof(int); ++k) {
                int fd;
                memcpy(&fd, CMSG_DATA(c) + k * sizeof(int), sizeof fd);
                fds.push_back(fd);
            }
    std::string text(buf, static_cast<size_t>(n));
    std::string line = text.substr(0, text.find('\n'));
    for (char& ch : line)   // 審查 F7：只留可印的 ASCII（這段會進 status 的 aos_ctl_error）
        if (static_cast<unsigned char>(ch) < 0x20 || static_cast<unsigned char>(ch) >= 0x7f) ch = '?';
    if (line.rfind("err ", 0) == 0) die(who + " refused: " + line.substr(4, 200), ECONNREFUSED);
    if (line != "ok" || (mh.msg_flags & MSG_CTRUNC) || fds.size() != 1)
        die(who + " answered " + (n == 0 ? std::string("nothing") : "\"" + line.substr(0, 200) + "\"") + " with " +
            std::to_string(fds.size()) + " fd(s) (want \"ok\" and one fd)", EPROTO);
    int fd = fds[0];
    // 查 fd：是 network namespace；屬於的 user namespace 的上一層是 daemon 的、擁有者是網路 proc 的 uid；不是網路 proc 自己那份
    // 審查 F7：先確認是 nsfs 的檔，才對它下 ioctl（別種檔的同號 ioctl 不知道會做什麼）
    struct statfs sfs;
    if (fstatfs(fd, &sfs) != 0 || sfs.f_type != NSFS_MAGIC || ioctl(fd, NS_GET_NSTYPE) != CLONE_NEWNET)
        die(who + " sent an fd that is not a network namespace", EPROTO);
    int u = ioctl(fd, NS_GET_USERNS);
    if (u < 0) die(who + " sent a network namespace not owned by a user namespace inside the daemon's", errno);
    int up = ioctl(u, NS_GET_PARENT);
    struct stat mine, st;
    bool ok = up >= 0 && fstatat(W.procfd, "self/ns/user", &mine, 0) == 0 && fstat(up, &st) == 0 &&
              st.st_dev == mine.st_dev && st.st_ino == mine.st_ino;
    if (up >= 0) close(up);
    if (!ok) die(who + " sent a network namespace whose user namespace is not one made by a proc of this daemon", EPERM);
    uid_t owner = static_cast<uid_t>(-1);
    if (ioctl(u, NS_GET_OWNER_UID, &owner) != 0 || owner != static_cast<uid_t>(in.netproc_uid))
        die(who + " sent a network namespace whose user namespace is owned by uid " + std::to_string(static_cast<int>(owner)) +
            ", not by the net proc (uid " + std::to_string(in.netproc_uid) + ")", EPERM);
    close(u);
    struct stat ns_fd, ns_its;
    if (fstat(fd, &ns_fd) != 0) die(who + ": stat the fd", errno);
    // 審查 F6：讀不到它自己那份就不算過
    if (fstatat(W.procfd, (base + "/ns/net").c_str(), &ns_its, 0) != 0) die(who + ": cannot check its own network namespace", errno);
    if (ns_its.st_dev == ns_fd.st_dev && ns_its.st_ino == ns_fd.st_ino)
        die(who + " sent its own network namespace (each proc gets one of its own)", EPERM);
    if (setns(fd, CLONE_NEWNET) != 0) die("join the network namespace from " + who, errno);
    close(fd);
}

// ---- start -in：parent 的掛載樹（審查 11-29 的 1～5：照它真的樹複製，不照路徑字串重放）

// fd 所在的掛載的 id（跟 mountinfo 第一欄同一種號碼）
long mnt_id(int fd) {
    struct statx sx{};
    if (statx(fd, "", AT_EMPTY_PATH | AT_SYMLINK_NOFOLLOW, STATX_MNT_ID, &sx) != 0 || !(sx.stx_mask & STATX_MNT_ID)) return -1;
    return static_cast<long>(sx.stx_mnt_id);
}

struct MiRow {
    long id = -1, parent = -1;
    dev_t dev = 0;
    std::string point, fstype, root;   // root：這個掛載的根在它那塊檔案系統裡的路徑（mountinfo 第 4 欄）
    bool ro = false;
};

// 這個行程自己的 mountinfo（路徑照它現在的根看）
std::vector<MiRow> my_mountinfo() {
    std::vector<MiRow> out;
    std::istringstream in(read_fd_at(W.procfd, "self/mountinfo"));
    for (std::string line; std::getline(in, line);) {
        std::istringstream ls(line);
        MiRow r;
        std::string dev, root, point, opts, f;
        ls >> r.id >> r.parent >> dev >> root >> point >> opts;
        while (ls >> f && f != "-") {}
        ls >> r.fstype;
        unsigned ma = 0, mi = 0;
        if (sscanf(dev.c_str(), "%u:%u", &ma, &mi) == 2) r.dev = makedev(ma, mi);
        r.point = unesc(point);
        r.root = unesc(root);
        r.ro = opts.rfind("ro", 0) == 0 && (opts.size() == 2 || opts[2] == ',');
        out.push_back(std::move(r));
    }
    return out;
}

// ---- 可寫掛載裡的掛載要在它的第一層（舊的中風險 M-1，使用者 11-29 第 1 題乙【擬】，README「可寫掛載裡的掛載只能在第一層」）
// 一個掛載要是落在可寫掛載（rw bind，連主機上的 tmpfs 的夾；daemon 自己替這隻開的 tmpfs 不算，見 PRIV）裡、離那個掛載的根兩層以上，proc 改中間那層夾的名字就把它整個帶走，原本的路徑
// 空出來給 proc 寫（外面的人在那個路徑看到的是 proc 寫的）。起動（照設定掛的每一個、start -in 的 child 自己的）與 ctl mount 時，
// 掛之前先查、不對就拒（掛載點還沒建）；ctl mount -w 還要查會不會蓋住底下已經有的掛載（蓋住＝那個遮罩沒了）。

// 組天空時還可寫、組好才改唯讀的掛載（根那塊、/dev 那塊）：不算可寫掛載
std::vector<long> NOT_W;

[[noreturn]] void layout_die(const std::string& msg) {
    std::string m = "C" + msg + "\n";   // daemon 收到 C 開頭的回 ConfigBad（ctl mount 的幫手照樣是 MountFailed）
    if (write(report_fd, m.data(), m.size()) < 0) {}
    _exit(127);
}

// 在天空的 dst 放一個新掛載前查（路徑照 daemon 實際會走的解：設定裡的 symlink、bind 來源裡的 symlink 都照跟；start -in 與
// ctl mount 一段 symlink 都不准經過，那種交給 mkpoint 說原因）。回 "" 或拒的原因（英文，說怎麼改）
// where_out：算到的落點（照真的路徑；landed_problem 掛上之後拿來對，審查 a3cc85330 第 3 輪 L-1）
std::string layout_problem(int root, const std::string& dst, bool rw_new, std::string* where_out) {
    std::string have = rel_of(dst), rest;   // have：已經在的最深那段；rest：還沒有、mkpoint 會建的幾段
    int fd;
    for (;;) {
        fd = open_point(root, have, O_PATH);
        if (fd >= 0) break;
        if (errno != ENOENT || have.empty()) return "";
        size_t s = have.rfind('/');
        std::string last = s == std::string::npos ? have : have.substr(s + 1);
        rest = rest.empty() ? last : last + "/" + rest;
        have = s == std::string::npos ? "" : have.substr(0, s);
    }
    long id = mnt_id(fd);
    std::string at = fd_path(fd);
    struct statvfs sv;
    struct statfs sf;
    bool st_ok = fstatvfs(fd, &sv) == 0 && fstatfs(fd, &sf) == 0;
    close(fd);
    auto under = [](const std::string& p, const std::string& top) {
        return top == "/" ? !p.empty() && p[0] == '/' : p == top || (p.size() > top.size() && p.compare(0, top.size(), top) == 0 && p[top.size()] == '/');
    };
    const std::string where = rest.empty() ? at : (at == "/" ? "/" + rest : at + "/" + rest);
    if (where_out) *where_out = where;
    auto mi = my_mountinfo();
    const MiRow* p = nullptr;
    for (const auto& m : mi)
        if (m.id == id) p = &m;
    if (!p || !st_ok || id < 0 || !under(where, p->point))
        return "mount at " + dst + ": cannot tell which mount it lands on (" + (at.empty() ? std::string("?") : at) + "); refused";
    // daemon 自己替這隻開的 tmpfs（PRIV）不算：沒有主機那邊的夾，每次起都是新的，在裡面改名誰也看不到（跟根、/dev 那塊一樣）；
    // 遮罩底下要是有主機的 bind，改名時連那個 bind 一起搬（掛在同一個 dentry 上），露不出來。主機上的 tmpfs 綁進來的照算可寫
    bool writable = !(sv.f_flag & ST_RDONLY) && sf.f_type != PROC_SUPER_MAGIC && sf.f_type != SYSFS_MAGIC &&
                    sf.f_type != CGROUP2_SUPER_MAGIC && sf.f_type != CGROUP_SUPER_MAGIC &&
                    std::find(NOT_W.begin(), NOT_W.end(), id) == NOT_W.end() && !(sf.f_type == TMPFS_MAGIC && priv_dev(p->dev));
    if (writable) {
        std::string inner = where.substr(p->point == "/" ? 1 : std::min(where.size(), p->point.size() + 1));
        std::vector<std::string> folders;   // 從可寫掛載的根往下、到新掛載上一層為止的每個夾
        std::string cur = p->point == "/" ? "" : p->point;
        size_t n = 0;
        for (size_t i = 0; !inner.empty() && i <= inner.size(); ++i)
            if (i == inner.size() || inner[i] == '/') {
                ++n;
                if (i != inner.size()) folders.push_back(cur + "/" + inner.substr(0, i));
            }
        if (n >= 2) {
            std::string list;
            for (size_t i = 0; i < folders.size(); ++i) list += (i == 0 ? "" : i + 1 == folders.size() ? " and " : ", ") + folders[i];
            return "mount at " + where + (where != dst ? " (given as " + dst + ")" : "") + " is " + std::to_string(n) + " levels below " +
                   p->point + ", the root of the writable mount it is in: the proc could rename " + folders[0] +
                   " and take the mount along (M-1). Put it at the first level of a writable mount: make the writable mount deeper "
                   "(writable mounts at " + list +
                   ": bind the folders that are already there onto themselves, rw, each right where it shows (writable sources may "
                   "not be nested otherwise), so each folder on the way is its own mount), or cover the whole first-level folder " + folders[0] + " instead";
        }
    }
    // 反方向（新的可寫掛載會蓋住底下已經有的掛載）只在 ctl mount -w 查。起動時 attach／mount_fs 都傳 rw_new＝false：設定裡後列的
    // 可寫 bind（或 tmpfs）疊在先掛的遮罩上面時，那個遮罩就被它蓋住、proc 看不到也碰不到（不是被搬走、空出原路徑），proc 看到的就是
    // 設定最後寫的那樣——等於設定自己決定不要那個遮罩，proc 沒有多拿到什麼，所以不是能利用的洞（審查 6b0b00618 第 3 條）。
    // ctl mount 不一樣：起動時立的遮罩是 daemon 答應過的，事後被一個可寫掛載蓋掉就沒了，所以拒
    if (rw_new)
        for (const auto& m : mi)
            if (m.point != where && under(m.point, where))
                return "mount at " + where + " would hide the mount at " + m.point + " under it (a writable mount over a cover takes "
                       "the cover away); mount it elsewhere, or unmount " + m.point + " first";
    return "";
}

// ---- 可寫來源不能巢狀【擬，main 加；可以單獨撤】（README 同名一節；RESULT.md 的 A5）
// 一隻 proc 裡的可寫掛載 A 的夾（在它那塊檔案系統裡）是新的可寫 bind B 的來源的上層夾時，proc 經 A 改 B 的來源（或中間哪一層）的
// 名字，B 連同裡面的遮罩整個被帶走，原本的路徑空出來給它寫；不改名也能經 A 直接走到 B 裡面、繞過 B 的遮罩。只准一種：B 正好掛在
// 它的來源在 A 裡出現的位置（掛之前那裡的夾就是 B 的來源：同一個夾看兩次），掛上去後那個夾是掛載點、經哪條路都改不了名（EBUSY），
// 經 A 走過去也進的是 B。反過來（B 的來源是已經在天空裡的可寫掛載的上層夾）拒：外面那條要先掛；只准 B 自己帶進來的那份裡，
// A 的夾那個位置（與中間每一層）本來就是掛載的根、而且是同一個夾（start -in 的 child 綁 PARENT 的夾，連底下的掛載一起複製）。
// 同一個夾兩次不算巢狀。
// 比的是檔案系統（mountinfo 的 dev）與裡面的路徑（root 欄），跟 daemon 開到的那個 fd 量：symlink、bind 換過的名字都照真的算。

SrcId src_id(int fd) {
    SrcId s;
    long id = mnt_id(fd);
    std::string at = fd_path(fd);
    struct stat st;
    if (id < 0 || at.empty() || at[0] != '/' || fstat(fd, &st) != 0) return s;
    for (const auto& m : my_mountinfo()) {
        if (m.id != id) continue;
        std::string tail;
        if (m.point == "/") tail = at == "/" ? "" : at;
        else if (at == m.point) tail = "";
        else if (at.size() > m.point.size() && at.compare(0, m.point.size(), m.point) == 0 && at[m.point.size()] == '/')
            tail = at.substr(m.point.size());
        else return s;
        s.path = (m.root == "/" ? "" : m.root) + tail;
        if (s.path.empty()) s.path = "/";
        s.dev = m.dev;
        s.real = at;
        s.sdev = st.st_dev;
        s.sino = st.st_ino;
        s.ok = !m.root.empty() && m.root[0] == '/';
        return s;
    }
    return s;
}

// 在天空的 dst 放可寫 bind（來源 s，clone 是它還沒掛上的那份）之前查。回 "" 或拒的原因（英文，說怎麼改）
std::string nest_problem(int root, const std::string& dst, const SrcId& s, int clone, bool* pin) {
    if (pin) *pin = false;
    if (!s.ok) return "writable bind at " + dst + ": cannot tell which folder its source is (writable sources may not be nested); refused";
    auto below = [](const std::string& p, const std::string& top) {   // p 在 top 底下（不含相等）
        return top == "/" ? p != "/" : p.size() > top.size() && p.compare(0, top.size(), top) == 0 && p[top.size()] == '/';
    };
    long rid = mnt_id(root);
    auto mi = my_mountinfo();
    std::vector<long> sky{rid};   // 天空裡的掛載（根那塊與它底下的；組天空時舊的根還墊在下面，不算）
    for (bool grew = true; grew;) {
        grew = false;
        for (const auto& m : mi)
            if (m.id != m.parent && std::find(sky.begin(), sky.end(), m.parent) != sky.end() &&
                std::find(sky.begin(), sky.end(), m.id) == sky.end()) {
                sky.push_back(m.id);
                grew = true;
            }
    }
    for (const auto& a : mi) {
        if (a.id == rid || std::find(sky.begin(), sky.end(), a.id) == sky.end() || a.ro || a.dev != s.dev) continue;
        if (a.fstype == "proc" || a.fstype == "sysfs" || a.fstype == "cgroup" || a.fstype == "cgroup2") continue;
        if (std::find(NOT_W.begin(), NOT_W.end(), a.id) != NOT_W.end()) continue;
        if (a.fstype == "tmpfs" && priv_dev(a.dev)) continue;   // daemon 自己開的 tmpfs 不算可寫掛載（跟 layout_problem 同一個定義）
        bool stacked = false;   // 同一個位置上面又疊了一個（start -in 蓋在 parent 的 tmpfs 上的那塊）：底下這個走不到
        for (const auto& o : mi) stacked = stacked || (o.parent == a.id && o.point == a.point && o.id != a.id);
        if (stacked) continue;
        if (below(s.path, a.root)) {
            std::string want = (a.point == "/" ? "" : a.point) + s.path.substr(a.root == "/" ? 0 : a.root.size());
            bool pinned = false;
            int fd = open_point(root, rel_of(dst), O_PATH);
            if (fd >= 0) {
                struct stat st;
                pinned = fstat(fd, &st) == 0 && st.st_dev == s.sdev && st.st_ino == s.sino && fd_path(fd) == want;
                close(fd);
            }
            if (pinned && pin) *pin = true;   // 掛上之後 landed_problem 再確認一次真的蓋在來源自己上面（審查 L3）
            if (!pinned)
                return "writable bind at " + dst + ": its source " + s.real + " is inside the folder of the writable mount at " + a.point +
                       " (writable sources may not be nested): through " + a.point + " the proc could rename the folder and take this "
                       "mount, with any cover in it, along, or walk around the covers. Bind it exactly where that folder already "
                       "shows, at " + want + " (the same folder seen twice is pinned: it cannot be renamed), or use folders that do "
                       "not contain each other";
        } else if (below(a.root, s.path)) {
            // 准的一種：B 自己帶著的那份裡，A 的夾那個位置本來就掛著同一個夾（B 是連底下的掛載一起複製的，例 start -in 的 child
            // 綁 PARENT 的 /work、/work/a 是 PARENT 釘住的那條）：那個夾在這份裡是掛載點（改名 EBUSY），經 B 走過去進的是那個掛載
            std::string rel = a.root.substr(s.path == "/" ? 1 : s.path.size() + 1);
            bool brought = false;
            open_how how{};
            how.flags = O_PATH | O_CLOEXEC;
            how.resolve = RESOLVE_BENEATH | RESOLVE_NO_SYMLINKS | RESOLVE_NO_MAGICLINKS;
            int f = static_cast<int>(syscall(SYS_openat2, clone, rel.c_str(), &how, sizeof how));
            int g = open_point(root, rel_of(a.point), O_PATH);
            auto mount_root = [&](const std::string& r) {   // B 那份裡這個位置是一個掛載的根（中間每一層也要是，不然中間那層改得了名）
                int x = static_cast<int>(syscall(SYS_openat2, clone, r.c_str(), &how, sizeof how));
                struct statx sx{};
                bool yes = x >= 0 && statx(x, "", AT_EMPTY_PATH | AT_SYMLINK_NOFOLLOW, 0, &sx) == 0 &&
                           (sx.stx_attributes_mask & STATX_ATTR_MOUNT_ROOT) && (sx.stx_attributes & STATX_ATTR_MOUNT_ROOT);
                if (x >= 0) close(x);
                return yes;
            };
            if (f >= 0 && g >= 0) {
                struct stat fs, gs;
                brought = mount_root(rel) && fstat(f, &fs) == 0 && fstat(g, &gs) == 0 && mnt_id(g) == a.id && fs.st_dev == gs.st_dev &&
                          fs.st_ino == gs.st_ino;
                for (size_t i = 0; brought && i < rel.size(); ++i)
                    if (rel[i] == '/') brought = mount_root(rel.substr(0, i));
            }
            if (f >= 0) close(f);
            if (g >= 0) close(g);
            if (!brought)
                return "writable bind at " + dst + ": its source " + s.real + " holds the folder of the writable mount already at " +
                   a.point + " (writable sources may not be nested): through " + dst + " the proc could rename that folder and take " +
                   a.point + ", with any cover in it, along, or walk around the covers. List this outer one first and bind the inner "
                   "one exactly where its folder shows inside it, or use folders that do not contain each other";
        }
    }
    return "";
}

// ---- 可寫 bind 帶進來的子掛載也照第一層規則（審查 6b0b00618 第 2 條；README「可寫掛載裡的掛載只能在第一層」）
// 來源底下的掛載會被一起帶進天空的兩種：clone_src 不帶底下的複製被拒（EINVAL：底下有鎖住的掛載，例 daemon 跑在別人開的 user
// namespace 裡）時改連底下的一起複製；start -in 的 PARENT 來源一定連底下的一起複製。layout_problem 只看設定寫的那個 dst，帶進來的
// 不經過它。top＝剛掛上的可寫 bind 的掛載 id：它與它底下每個可寫的掛載，裡面的掛載都要在第一層，不然 proc 改中間那層的名字就把
// 那個掛載搬走（在主機上也跟著搬：掛載跟著 dentry 走），原路徑空出來給它寫。被疊住的（start -in 蓋在 parent tmpfs 上的那塊底下）
// 走不到，不看。回 "" 或拒的原因
std::string sub_problem(long top, const std::string& dst) {
    auto mi = my_mountinfo();
    std::vector<long> todo{top};
    while (!todo.empty()) {
        long x = todo.back();
        todo.pop_back();
        auto it = std::find_if(mi.begin(), mi.end(), [&](const MiRow& r) { return r.id == x; });
        if (it == mi.end()) continue;
        const MiRow X = *it;
        long over = -1;
        for (const auto& o : mi)
            if (o.parent == x && o.id != x && o.point == X.point) over = o.id;
        if (over >= 0) {   // 上面疊了一個：底下這個與它底下的走不到，看疊上去的那個
            todo.push_back(over);
            continue;
        }
        bool w = !X.ro && X.fstype != "proc" && X.fstype != "sysfs" && X.fstype != "cgroup" && X.fstype != "cgroup2" &&
                 std::find(NOT_W.begin(), NOT_W.end(), x) == NOT_W.end() && !(X.fstype == "tmpfs" && priv_dev(X.dev));
        for (const auto& m : mi) {
            if (m.parent != x || m.id == x) continue;
            todo.push_back(m.id);
            if (!w) continue;
            size_t cut = X.point == "/" ? 1 : X.point.size() + 1;
            if (m.point.size() <= cut || (X.point != "/" && m.point.compare(0, X.point.size() + 1, X.point + "/") != 0)) continue;
            std::string inner = m.point.substr(cut);
            size_t slash = inner.find('/');
            if (slash == std::string::npos) continue;   // 第一層：掛載點本身改不了名（EBUSY）
            size_t n = 1 + static_cast<size_t>(std::count(inner.begin(), inner.end(), '/'));
            std::string first = (X.point == "/" ? "" : X.point) + "/" + inner.substr(0, slash);
            return "writable bind at " + dst + " brings along the mount at " + m.point + " from under its source, " + std::to_string(n) +
                   " levels below " + X.point + ", the root of the writable mount it is in: the proc could rename " + first +
                   " and take that mount along (M-1; the mount moves on the host too). Bind a source with no mounts below its first "
                   "level, or bind the folders on the way (" + first + " ...) separately so each is its own mount";
        }
    }
    return "";
}

// ---- 掛上之後再查一次（審查 L3）
// layout_problem 與 nest_problem 是掛之前照路徑查的；查完到 move_mount 之間，在跑的那隻（ctl mount）或 start -in 的 parent（child
// 抄的是同一批 dentry）可以改名：把掛載點那個夾搬到可寫掛載的第二層以下、把釘住的那個夾換掉。所以掛上之後照 t（新掛載底下的那個
// dentry）再查：t 所在的掛載可寫（跟 layout_problem 同一個定義）、t 又不是那個掛載的根時，t 的上一層要正好是那個掛載的根——經
// 現在的路徑開 t 的上一層，要是那個掛載的根，而且從那裡往下那個名字走到的就是新掛載。掛上之後 t 是掛載點，在這份 namespace 裡
// 改不了名（EBUSY），第一層的永遠在第一層、兩層以上的永遠不會變成第一層，所以這次查的結果不會再被改名推翻。
// 只在同一份 mount namespace 裡成立：start -in 的 parent 在自己那份裡，同一個 dentry 在它那邊不是掛載點，它照樣改得了 child 掛載
// 底下那個夾（或上面幾層）的名字、也能拿一個空夾改名蓋過去，child 那個掛載就被卸掉（detach）。這是 parent 本來就寫得到的地方，
// 照「parent 與 child」那樣接受（README 第一層那節），這裡不擋（第 3 輪審查 L-2）。
// 新掛載要真的落在要的地方才算（第 3 輪審查 L-1）：ctl mount 時那隻（或 start -in 時 parent）在查與掛之間把夾改名（/w/x 改成
// /w/y、再建一個空的 /w/x），新掛載會落到別的第一層位置；那樣 init 收到 done、ns.json 記在 DST、卻卸不掉（ctl umount 只卸 daemon
// 放在 DST 的）。要的地方：PR.in（ctl mount、start -in；路上不准有 symlink，DST 是乾淨的絕對路徑）就是 DST 本身——不能用 where，
// layout_problem 算 where 時讀的那個夾也可能剛好被改了名；一般起動（天空裡還沒有別人）用 where（設定裡的 symlink 照跟）。
// pin：nest_problem 靠「同一個夾看兩次」准的，掛上之後 t 要正好是來源那個夾。不對就卸掉新掛的再拒（take_back）。
// m：新掛載（move_mount 之後 fd 指的就是它）
std::string landed_problem(int root, int t, int m, const std::string& dst, const SrcId* pin, const std::string& where) {
    const std::string moved = "mount at " + dst + ": something on the way was renamed while it was being mounted, ";
    const std::string& want = PR.in ? dst : where;
    if (!want.empty()) {
        std::string got = fd_path(m);
        // 正在做的改名要先等它做完：核心的 rename 先查「是不是掛載點」再搬，中間只鎖著上一層夾（搬夾時不鎖夾本身），move_mount 正好
        // 插在中間的話，新掛載掛上了、夾照樣被搬走（測試量到過：對完是 /w/x、之後在 /w/y）。在現在的上一層查一個沒有的名字
        // （每次不同，不會從快取拿）要拿那一層的鎖，拿到時做到一半的改名已經做完；之後的改名都會看到掛載點、EBUSY。再讀一次真路徑
        if (size_t s = got.rfind('/'); !got.empty() && got[0] == '/' && s != std::string::npos) {
            open_how how{};
            how.flags = O_PATH | O_DIRECTORY | O_CLOEXEC;
            how.resolve = RESOLVE_IN_ROOT | RESOLVE_NO_SYMLINKS | RESOLVE_NO_MAGICLINKS;
            // 這招靠的是核心的鎖：快取裡沒有的名字要走「慢的查找」（lookup_slow），那會拿上一層夾 inode 的 i_rwsem（共享）；rename
            // 在 lock_rename 裡拿的是同一把鎖（獨佔），從查「是不是掛載點」到搬完都拿著。所以這次查找拿到鎖時，做到一半的改名一定已經
            // 做完。查的結果不重要（本來就沒有那個名字，該是 ENOENT），但上一層開不了、或查找不是 ENOENT（例如 EACCES、ENOMEM、
            // EINTR，可能根本沒拿到那把鎖），就不知道改名做完了沒有：當成「不知道落在哪」，拆掉再拒（第 4 輪審查 N-1）
            int u = static_cast<int>(syscall(SYS_openat2, root, s == 0 ? "." : rel_of(got.substr(0, s)).c_str(), &how, sizeof how));
            if (u < 0) return "mount at " + dst + ": cannot tell where it landed (cannot open the folder above it); taken back";
            static unsigned long n = 0;
            struct timespec ts{};
            clock_gettime(CLOCK_MONOTONIC, &ts);
            std::string probe = ".aos-landed-" + std::to_string(getpid()) + "-" + std::to_string(++n) + "-" +
                                std::to_string(static_cast<long long>(ts.tv_sec) * 1000000000LL + ts.tv_nsec);
            struct stat x;
            int r = fstatat(u, probe.c_str(), &x, AT_SYMLINK_NOFOLLOW);
            int e = errno;
            close(u);
            if (r == 0 || e != ENOENT)
                return "mount at " + dst + ": cannot tell where it landed (the check in the folder above it failed); taken back";
            got = fd_path(m);
        }
        if (got != want)
            return moved + "and it landed at " + (got.empty() ? std::string("?") : got) + " instead of " + want + "; taken back, try again";
    }
    struct stat st;
    if (pin && (fstat(t, &st) != 0 || st.st_dev != pin->sdev || st.st_ino != pin->sino))
        return moved + "and it no longer sits on its own source folder (writable sources may not be nested); taken back, try again";
    struct statx sx{};
    if (statx(t, "", AT_EMPTY_PATH | AT_SYMLINK_NOFOLLOW, STATX_MNT_ID, &sx) != 0 || !(sx.stx_mask & STATX_MNT_ID) ||
        !(sx.stx_attributes_mask & STATX_ATTR_MOUNT_ROOT))
        return "mount at " + dst + ": cannot tell where it landed; taken back";
    if (sx.stx_attributes & STATX_ATTR_MOUNT_ROOT) return "";   // 疊在一個掛載的根上：那個掛載裡第 0 層
    long id = static_cast<long>(sx.stx_mnt_id);
    struct statvfs sv;
    struct statfs sf;
    if (fstatvfs(t, &sv) != 0 || fstatfs(t, &sf) != 0 || fstat(t, &st) != 0) return "mount at " + dst + ": cannot tell where it landed; taken back";
    bool writable = !(sv.f_flag & ST_RDONLY) && sf.f_type != PROC_SUPER_MAGIC && sf.f_type != SYSFS_MAGIC &&
                    sf.f_type != CGROUP2_SUPER_MAGIC && sf.f_type != CGROUP_SUPER_MAGIC &&
                    std::find(NOT_W.begin(), NOT_W.end(), id) == NOT_W.end() && !(sf.f_type == TMPFS_MAGIC && priv_dev(st.st_dev));
    if (!writable) return "";
    std::string at = fd_path(t);
    size_t s = at.rfind('/');
    bool first = false;
    if (!at.empty() && at[0] == '/' && s != std::string::npos && s + 1 < at.size()) {
        std::string name = at.substr(s + 1);
        open_how how{};
        how.flags = O_PATH | O_DIRECTORY | O_CLOEXEC;
        how.resolve = RESOLVE_IN_ROOT | RESOLVE_NO_SYMLINKS | RESOLVE_NO_MAGICLINKS;
        int u = static_cast<int>(syscall(SYS_openat2, root, s == 0 ? "." : rel_of(at.substr(0, s)).c_str(), &how, sizeof how));
        struct statx ux{};
        if (u >= 0 && statx(u, "", AT_EMPTY_PATH | AT_SYMLINK_NOFOLLOW, STATX_MNT_ID, &ux) == 0 && (ux.stx_mask & STATX_MNT_ID) &&
            (ux.stx_attributes & STATX_ATTR_MOUNT_ROOT) && static_cast<long>(ux.stx_mnt_id) == id) {
            how.flags = O_PATH | O_CLOEXEC;
            how.resolve = RESOLVE_BENEATH | RESOLVE_NO_SYMLINKS | RESOLVE_NO_MAGICLINKS;
            int v = static_cast<int>(syscall(SYS_openat2, u, name.c_str(), &how, sizeof how));
            first = v >= 0 && mnt_id(v) == mnt_id(m) && mnt_id(m) >= 0;
            if (v >= 0) close(v);
        }
        if (u >= 0) close(u);
    }
    if (!first)
        return moved + "and it is no longer at the first level of the writable mount it is in (M-1); taken back, try again";
    return "";
}

// 剛掛上的 m 卸掉再拒（起動時整片天空跟著這個行程沒了，卸不卸都一樣；ctl mount 時不留東西）
void take_back(int m, const std::string& dst, const std::string& bad) {
    if (fchdir(W.procfd) != 0 || umount2(("self/fd/" + std::to_string(m)).c_str(), MNT_DETACH) != 0)
        die("take back the mount at " + dst + " after refusing it (" + bad + ")", errno ? errno : EIO);
    layout_die(bad);
}

// B 行後面帶的：蓋在 parent tmpfs 上的那幾塊的掛載 id（" S7,8"，start -in 才有；ctl umount 時用）、從 parent 複製來的掛載 id
// （" C9,10"，start -in 才有；ctl umount 時用）與 daemon 替它開的 tmpfs 的 dev
// （" P1,2,3"；ctl mount 時用）
std::string priv_list() {
    std::string l;
    for (long id : SCRUB) l += (l.empty() ? " S" : ",") + std::to_string(id);
    for (size_t i = 0; i < COPIED.size(); ++i) l += (i == 0 ? " C" : ",") + std::to_string(COPIED[i]);
    for (size_t i = 0; i < PRIV.size(); ++i) l += (i == 0 ? " P" : ",") + std::to_string(static_cast<unsigned long long>(PRIV[i]));
    return l;
}

// 開 parent 天空裡的路徑時，權限照 parent 算：fsuid／fsgid 換成它的 uid，effective 只留 SYS_ADMIN（複製掛載要）與 SYS_CHROOT
// （setns 回來要）——DAC_OVERRIDE、SYS_PTRACE 這些都拿掉，parent 自己進不去、寫不了的地方，daemon 不替它的 child 進。on＝true 換回來
void fs_as(int uid, bool on) {
    __user_cap_header_struct h{_LINUX_CAPABILITY_VERSION_3, 0};
    __user_cap_data_struct d[2]{};
    if (!on) {
        setfsgid(static_cast<gid_t>(uid));
        setfsuid(static_cast<uid_t>(uid));
        // 兩個都要換到（第二次審查 N5：setfsgid 以前沒查；-1 不是合法的 id，只回現在的值）
        if (static_cast<int>(setfsgid(static_cast<gid_t>(-1))) != uid) die("setfsgid " + std::to_string(uid), EPERM);
        if (static_cast<int>(setfsuid(static_cast<uid_t>(-1))) != uid) die("setfsuid " + std::to_string(uid), EPERM);
    }
    if (syscall(SYS_capget, &h, d) != 0) die("capget", errno);
    uint64_t perm = d[0].permitted | static_cast<uint64_t>(d[1].permitted) << 32;
    uint64_t eff = on ? perm : perm & ((1ull << CAP_SYS_ADMIN) | (1ull << CAP_SYS_CHROOT));
    d[0].effective = static_cast<uint32_t>(eff);
    d[1].effective = static_cast<uint32_t>(eff >> 32);
    if (syscall(SYS_capset, &h, d) != 0) die("capset", errno);
    if (on) {
        setfsuid(0);
        setfsgid(0);
    }
}

// parent 天空裡的一個路徑，從它的根往下開：一段 symlink 都不准經過（RESOLVE_NO_SYMLINKS；parent 在可寫的地方放的 symlink
// 帶不到別處）、.. 出不了根。呼叫前已經 setns 進 parent 的 mount namespace、fs_as 成 parent 的 uid
int open_in_parent(int proot, const std::string& path, int flags, mode_t mode, const std::string& what, const std::string& parent) {
    open_how how{};
    // O_NOFOLLOW 不加：跟 O_PATH 一起時最後一段是 symlink 會開到 symlink 本身；RESOLVE_NO_SYMLINKS 本來就連最後一段也擋
    how.flags = static_cast<unsigned long long>(flags | O_CLOEXEC);
    how.mode = (flags & O_CREAT) ? mode : 0;
    how.resolve = RESOLVE_IN_ROOT | RESOLVE_NO_SYMLINKS | RESOLVE_NO_MAGICLINKS;
    int fd = static_cast<int>(syscall(SYS_openat2, proot, rel_of(path).empty() ? "." : rel_of(path).c_str(), &how, sizeof how));
    if (fd < 0) {
        int e = errno;
        die(what + " " + path + " in " + parent + "'s ns" + (e == ELOOP ? " (a symlink is on the way; give the real path)" : ""), e);
    }
    return fd;
}

// 把 parent 的根那塊 tmpfs（唯讀、只有夾、空檔與 symlink：掛載點與設定裡的 symlink）照樣抄進 child 自己的根。
// 條目最多 SKEL_MAX 個、最深 64 層，超過就不抄、起不來（第二次審查 N1 第 5 點：不讓一棵大樹拖到 10 秒逾時；parent 的根是 daemon
// 照它的設定建的，正常只有幾十個）
const int SKEL_MAX = 4096;
void copy_skel(int from, int to, int depth, int& count) {
    if (depth > 64) die("copy the parent's root: too deep", ELOOP);
    int rd = openat(from, ".", O_RDONLY | O_DIRECTORY | O_CLOEXEC);
    DIR* dir = rd < 0 ? nullptr : fdopendir(rd);
    if (!dir) die("copy the parent's root: open", errno);
    while (dirent* e = readdir(dir)) {
        std::string n = e->d_name;
        if (n == "." || n == "..") continue;
        if (++count > SKEL_MAX)
            die("copy the parent's root: it holds more than " + std::to_string(SKEL_MAX) + " entries (mount points and symlinks); refused", E2BIG);
        struct stat st;
        if (fstatat(dirfd(dir), n.c_str(), &st, AT_SYMLINK_NOFOLLOW) != 0) die("copy the parent's root: stat " + n, errno);
        if (S_ISDIR(st.st_mode)) {
            if (mkdirat(to, n.c_str(), 0755) != 0 && errno != EEXIST) die("copy the parent's root: mkdir " + n, errno);
            int a = openat(dirfd(dir), n.c_str(), O_PATH | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
            int b = openat(to, n.c_str(), O_PATH | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
            if (a < 0 || b < 0) die("copy the parent's root: open " + n, errno);
            copy_skel(a, b, depth + 1, count);
            close(a);
            close(b);
        } else if (S_ISLNK(st.st_mode)) {
            char buf[4096];
            ssize_t k = readlinkat(dirfd(dir), n.c_str(), buf, sizeof buf - 1);
            if (k < 0) die("copy the parent's root: readlink " + n, errno);
            buf[k] = 0;
            if (symlinkat(buf, to, n.c_str()) != 0) die("copy the parent's root: symlink " + n, errno);
        } else if (S_ISREG(st.st_mode)) {
            int f = openat(to, n.c_str(), O_CREAT | O_EXCL | O_WRONLY | O_CLOEXEC | O_NOFOLLOW, 0644);
            if (f < 0) die("copy the parent's root: create " + n, errno);
            close(f);
        }
    }
    closedir(dir);
}

// child 的根底下某個從 parent 複製來的掛載 r：照它現在的位置開、確定開到的就是它（掛載 id 一樣）。被同一個位置後掛的蓋住了回 -1；
// 位置變了（parent 剛好在改名）就失敗，不猜
int open_mount(int root, const MiRow& r, const std::vector<MiRow>& mi) {
    open_how how{};
    how.flags = O_PATH | O_CLOEXEC | O_NOFOLLOW;
    how.resolve = RESOLVE_BENEATH | RESOLVE_NO_SYMLINKS | RESOLVE_NO_MAGICLINKS;
    std::string rel = rel_of(r.point);
    int fd = static_cast<int>(syscall(SYS_openat2, root, rel.empty() ? "." : rel.c_str(), &how, sizeof how));
    if (fd < 0) die("find the copied mount at " + r.point + " (did the parent rename it just now? try again)", errno);
    if (mnt_id(fd) == r.id) return fd;
    close(fd);
    for (const auto& m : mi)
        if (m.parent == r.id && m.point == r.point) return -1;
    die("find the copied mount at " + r.point + " (it moved while being copied; try again)", EAGAIN);
}

// 從 parent 複製來的樹（tops 這幾個掛載與它們底下的）整理一遍：daemon 的目錄（aos-procfs）與 cgroup 夾（init 才有）卸掉；
// 可寫的 tmpfs 上面各蓋一塊新的空 tmpfs（內容不分給 child，parent 的那塊照樣墊在底下：它可能是遮罩）
// tops 與它們底下的掛載 id
std::vector<long> below_of(const std::vector<MiRow>& mi, std::vector<long> in) {
    for (bool grew = true; grew;) {
        grew = false;
        for (const auto& m : mi)
            if (std::find(in.begin(), in.end(), m.parent) != in.end() && std::find(in.begin(), in.end(), m.id) == in.end()) {
                in.push_back(m.id);
                grew = true;
            }
    }
    return in;
}

// 現在的 mountinfo 裡 tops 與它們底下的掛載，除了 SCRUB 的與 skip 的，記進 COPIED
void note_copied(const std::vector<long>& tops, long skip) {
    auto mi = my_mountinfo();
    for (long id : below_of(mi, tops))
        if (id != skip && std::find(SCRUB.begin(), SCRUB.end(), id) == SCRUB.end() &&
            std::find(COPIED.begin(), COPIED.end(), id) == COPIED.end())
            COPIED.push_back(id);
}

void scrub_copied(int root, long root_id, const std::vector<long>& tops, dev_t aos_dev, dev_t cg_dev) {
    auto mi = my_mountinfo();
    std::vector<long> in = below_of(mi, tops), ours = below_of(mi, {root_id});
    auto inside = [&](const MiRow& m) { return std::find(in.begin(), in.end(), m.id) != in.end(); };
    // 外面（daemon 握著的那一層，這份 namespace 是從它抄來的）也有的檔案系統：是 bind 進來的外面的夾（例 /tmp 底下的），不是
    // parent 自己的 tmpfs 條目，不蓋
    std::vector<dev_t> outside;
    for (const auto& m : mi)
        if (std::find(ours.begin(), ours.end(), m.id) == ours.end()) outside.push_back(m.dev);
    auto from_outside = [&](dev_t d) { return std::find(outside.begin(), outside.end(), d) != outside.end(); };
    for (const auto& m : mi) {
        if (!inside(m) || !((aos_dev && m.dev == aos_dev) || (cg_dev && m.dev == cg_dev))) continue;
        int fd = open_mount(root, m, mi);
        if (fd < 0) die("the daemon's directory or cgroup folder at " + m.point + " is covered", EBUSY);
        if (fchdir(W.procfd) != 0) die("chdir to the daemon's procfs", errno);
        if (umount2(("self/fd/" + std::to_string(fd)).c_str(), MNT_DETACH) != 0) die("drop " + m.point + " (the daemon's) from the copy", errno);
        close(fd);
        if (m.parent == root_id) unlinkat(root, rel_of(m.point).c_str(), AT_REMOVEDIR);   // 留下的空夾也拿掉（拿不掉就算了）
    }
    std::vector<long> fresh;
    for (const auto& m : mi) {
        if (!inside(m) || m.fstype != "tmpfs" || m.ro || from_outside(m.dev) || (aos_dev && m.dev == aos_dev) || (cg_dev && m.dev == cg_dev))
            continue;
        bool below = false;   // 上層已經蓋了新的就不用（蓋住了）
        for (long p = m.parent; p >= 0 && !below;) {
            below = std::find(fresh.begin(), fresh.end(), p) != fresh.end();
            auto it = std::find_if(mi.begin(), mi.end(), [&](const MiRow& x) { return x.id == p; });
            p = it == mi.end() ? -1 : it->parent;
        }
        if (below) continue;
        int fd = open_mount(root, m, mi);
        if (fd < 0) continue;
        struct statfs sf;
        if (fstatfs(fd, &sf) != 0) die("statfs the parent's tmpfs at " + m.point, errno);
        std::string step;
        int t = new_fs("tmpfs", MOUNT_ATTR_NOSUID | MOUNT_ATTR_NODEV,
                       tmpfs_opts("1777", std::to_string(static_cast<unsigned long long>(sf.f_blocks) * sf.f_bsize)), step);
        if (t < 0) die(step + " over the parent's tmpfs at " + m.point, errno);
        if (move_mount(t, "", fd, "", MOVE_MOUNT_F_EMPTY_PATH | MOVE_MOUNT_T_EMPTY_PATH) != 0)
            die("put a fresh tmpfs over the parent's at " + m.point, errno);
        PR.fresh.push_back(mnt_id(t));
        SCRUB.push_back(mnt_id(t));
        note_priv(t);
        close(t);
        close(fd);
        fresh.push_back(m.id);
    }
}

// 複製來的整棵樹掛進 child 的天空：每個掛載自己的旗標（唯讀、nosuid、nodev…）照留，只把傳播改 private
long attach_tree(int clone, int root, const std::string& dst) {
    long id = mnt_id(clone);
    int t = mkpoint(root, dst, is_dir_fd(clone));
    if (t < 0) point_die(dst, errno);
    if (set_attr(clone, "", AT_EMPTY_PATH | AT_RECURSIVE, 0, 0, MS_PRIVATE) != 0) die("set propagation on the copy of " + dst, errno);
    if (move_mount(clone, "", t, "", MOVE_MOUNT_F_EMPTY_PATH | MOVE_MOUNT_T_EMPTY_PATH) != 0) die("attach the copy of " + dst, errno);
    close(t);
    close(clone);
    return id;
}

// 子行程：exec 之前全部在這裡做；失敗就把原因寫回 report_fd、_exit(127)
[[noreturn]] void child(const ProcConfig& cfg, bool init, const std::vector<Mount>& mounts,
                        const std::string& cgroup, std::vector<char*>& argv, std::vector<char*>& envp, int go,
                        std::vector<std::vector<sock_filter>>& filters, const Inside& in) {
    int netfd = in.netfd;
    sigset_t none;
    sigemptyset(&none);
    sigprocmask(SIG_SETMASK, &none, nullptr);
    for (int s = 1; s < 32; ++s)
        if (s != SIGKILL && s != SIGSTOP) signal(s, SIG_DFL);
    setsid();
    // init：daemon 的目錄（與 cgroup 夾）只在 daemon 的小世界裡（/aos、/cgroup），趁還在這裡先複製成還沒掛上的掛載
    int aos_clone = -1, cg_clone = -1;
    if (init) {
        aos_clone = open_tree(AT_FDCWD, "/aos", OPEN_TREE_CLONE | OPEN_TREE_CLOEXEC);
        if (aos_clone < 0) die("clone the daemon's directory", errno);
        if (W.cgfd >= 0 && (cg_clone = open_tree(AT_FDCWD, "/cgroup", OPEN_TREE_CLONE | OPEN_TREE_CLOEXEC)) < 0)
            die("clone the cgroup directory", errno);
    }
    // start -in：parent 的 mount namespace 先握住；daemon 的目錄（aos-procfs）與 cgroup 夾是哪個裝置也先記下
    //（從 parent 複製來的樹裡有它們就卸掉：init 的 child 不帶 /aos、/cgroup）。daemon 的目錄照小世界的 mountinfo 看，不去問 FUSE。
    // 根不從 /proc/<PID>/root 拿（第二次審查 N1：主行程開了自己的 user namespace 就能 chroot，那個根就不是 daemon 給的）：
    // 下面 setns 進那份 mount namespace 後的 "/" 就是它的根，再對 parent 起的時候記下的掛載 id
    int pns = -1;
    dev_t aos_dev = 0, cg_dev = 0;
    if (in.parent_pid > 0) {
        for (const auto& m : my_mountinfo())
            if (m.point == "/aos") aos_dev = m.dev;
        struct stat cst;
        if (W.cgfd >= 0 && fstat(W.cgfd, &cst) == 0) cg_dev = cst.st_dev;
        std::string base = std::to_string(in.parent_pid);
        pns = openat(W.procfd, (base + "/ns/mnt").c_str(), O_RDONLY | O_CLOEXEC);
        if (pns < 0) die("open the mount namespace of " + in.parent, errno);
        if (std::string why = ns_not_ours(in.parent_pid, pns, in.parent_mntns_dev, in.parent_mntns_ino); !why.empty())
            die(in.parent + ": " + why, EPERM);
        // N5：主執行緒開的 netfd 要是 parent 起的時候量的那份 network namespace
        struct stat nst;
        if (netfd >= 0 && (fstat(netfd, &nst) != 0 || in.parent_netns_ino == 0 || nst.st_dev != in.parent_netns_dev ||
                           nst.st_ino != in.parent_netns_ino))
            die(in.parent + ": its main process is in a network namespace that is not the one it started with; not followed", EPERM);
        PR.in = true;
        PR.uid = in.parent_uid;
    }

    // 1. 進原本那一層（daemon 換根之前的世界、daemon 握著的那一層）：設定裡的路徑都照那一層解
    if (setns(W.orignsfd, CLONE_NEWNS) != 0) die("setns", errno);
    char hp[32] = {0};
    if (readlinkat(W.hostprocfd, "self", hp, sizeof hp - 1) < 0) die("read host pid", errno);
    // 入口交來的 stdin/stdout/stderr（設定的 stdio，T3）：直接用（fork 帶過來的複本，close-on-exec；下面 dup2 到 0、1、2）
    bool given = in.stdio[0] >= 0;
    int fin = given ? in.stdio[0] : open("/dev/null", O_RDONLY | O_CLOEXEC);
    auto out_fd = [](const std::string& p) {
        // 沒設＝/dev/null（使用者 11-26 定；不再跟 daemon 的 stderr）
        int fd = p.empty() ? open("/dev/null", O_WRONLY | O_CLOEXEC) : open(p.c_str(), O_WRONLY | O_CREAT | O_APPEND | O_CLOEXEC, 0644);
        if (fd < 0) die("open " + (p.empty() ? std::string("/dev/null") : shown_word(p, 256)), errno);
        return fd;
    };
    // start -in：stdout、stderr 是 parent 天空裡的路徑，下面進 parent 的 mount namespace 再開
    int fout = given ? in.stdio[1] : out_fd(in.parent_pid > 0 ? "" : cfg.stdout_path);
    int ferr = given ? in.stdio[2] : out_fd(in.parent_pid > 0 ? "" : cfg.stderr_path);
    if (fin < 0) die("open /dev/null", errno);

    // 2. 來源先全部拿好（bind 複製成還沒掛上的掛載；overlay 照外面的路徑疊好、也是還沒掛上的掛載），順便量出真實位置
    //    （ns.json 的 real），一條一行 "R<第幾個>\t<路徑>…" 先告訴 daemon（路徑照天空表的寫法跳脫，不會有 tab、換行）
    std::vector<int> clones(mounts.size(), -1);
    std::vector<SrcId> sids(mounts.size());   // 可寫 bind 的來源（可寫來源不能巢狀）
    for (size_t i = 0; i < mounts.size(); ++i) {
        std::string step;
        std::vector<std::string> reals;
        if (mounts[i].from_parent || !mounts[i].in_src.empty() || !mounts[i].in_lower.empty()) continue;   // 下面在 parent 那裡拿
        if (mounts[i].kind == "bind") {
            std::string real;
            if ((clones[i] = clone_src(mounts[i].src, mounts[i].beneath, real, step, &sids[i])) < 0) die(step, errno);
            reals.push_back(real);
        } else if (mounts[i].kind == "overlay") {
            // 量 real 的那個 fd 直接拿去疊（README「從同一個 fd 量與複製」），疊好才關。
            // FUSE 不給當 lower（使用者 11-29 第 3 題甲）：overlay 用掛它的人（daemon）的身分去讀下層，繞過 FUSE 自己
            // 「只有掛的那個人能進」的檢查，subuid 的 proc 會讀到原本讀不到的東西；看的是開好的 fd，經 symlink 指過去的也擋得到
            std::vector<int> fds;
            for (size_t k = 0; k < mounts[i].lower.size(); ++k) {
                const std::string& l = mounts[i].lower[k];
                int fd = open_src(l, "", O_DIRECTORY, "overlay lower", step);
                if (fd < 0) die(step, errno);
                struct statfs sf;
                if (fstatfs(fd, &sf) != 0) die("overlay lower " + shown_word(l, 256) + ": statfs", errno);
                if (sf.f_type == FUSE_SUPER_MAGIC)
                    die("overlay lower " + shown_word(l, 256) + " is a FUSE mount: refused (overlay would read it as the daemon, "
                        "bypassing FUSE's own access check; bind it instead)", EPERM);
                fds.push_back(fd);
                reals.push_back(fd_path(fd));
            }
            clones[i] = overlay_mount(fds, step);
            int e = errno;
            for (int fd : fds) close(fd);
            if (clones[i] < 0) die(step + " (" + shown_word(mounts[i].src, 256) + ")", e);
        }
        if (reals.empty()) continue;
        std::string line = "R" + std::to_string(i);
        for (const auto& r : reals) line += "\t" + esc(r);
        say(report_fd, line + "\n");
    }

    // 2b. start -in：進 parent 的 mount namespace，照它「現在真的」掛載樹拿（審查 11-29 的 1～5）：根那塊 tmpfs（只抄裡面的夾、
    //     symlink）、根上的每個掛載連底下的一起複製（遮罩、唯讀的子掛載都在它們真的在的地方，旗標照留）；child 自己的 bind 來源、
    //     overlay 每層、stdout／stderr 都從 parent 的根往下開（一段 symlink 都不准經過），bind 也連底下的一起複製、要 rw 時那裡要可寫。
    //     開路徑時用 parent 的 uid 算權限。parent 的天空是 private 的，外面後來掛的進不來，複製的也就沒有
    std::vector<std::pair<std::string, int>> tops;
    int skel = -1;
    if (in.parent_pid > 0) {
        const std::string& pa = in.parent;
        if (setns(pns, CLONE_NEWNS) != 0) die("enter the mount namespace of " + pa, errno);
        close(pns);
        // 第二次審查 N1：setns 之後這個行程的根就是那份 mount namespace 的根（上面疊的最上面那個），不經 /proc/<PID>/root。
        // 它要是 daemon 替 parent 組的那塊：tmpfs、唯讀、掛載 id 跟 parent 起的時候量的一樣、mountinfo 裡就在 "/"
        int proot = open("/", O_PATH | O_DIRECTORY | O_CLOEXEC);
        if (proot < 0) die("open the root of " + pa + "'s ns", errno);
        fs_as(in.parent_uid, false);
        long rid = mnt_id(proot);
        auto pmi = my_mountinfo();
        {
            struct statfs sf;
            struct statvfs sv;
            bool at_slash = false;
            for (const auto& m : pmi) at_slash = at_slash || (m.id == rid && m.point == "/");
            if (fstatfs(proot, &sf) != 0 || sf.f_type != TMPFS_MAGIC || fstatvfs(proot, &sv) != 0 || !(sv.f_flag & ST_RDONLY) ||
                in.parent_root_mnt == 0 || mnt_key(proot) != in.parent_root_mnt || !at_slash)
                die("the root of " + pa + "'s ns is not the read-only tmpfs the daemon made for it; not followed", EPERM);
        }
        if ((skel = open_tree(proot, "", OPEN_TREE_CLONE | OPEN_TREE_CLOEXEC | AT_EMPTY_PATH)) < 0) die("copy the root of " + pa, errno);
        // 根上的每個掛載：從根往下開（一段 symlink 都不准經過），開到的要是 mountinfo 那一筆（或疊在它上面同一位置的）；
        // 被別的根上的掛載整個蓋住的（點在它底下，例 /m/sub 被後掛的 /m 蓋住）照舊複製那個位置上看得到的
        for (const auto& m : pmi) {
            if (m.parent != rid || m.id == rid) continue;
            bool seen = false, covered = false;
            for (const auto& t : tops) seen = seen || t.first == m.point;
            if (seen) continue;
            for (const auto& o : pmi)
                covered = covered || (o.parent == rid && o.id != rid && o.point != m.point && m.point.rfind(o.point + "/", 0) == 0);
            open_how how{};
            how.flags = O_PATH | O_CLOEXEC;
            how.resolve = RESOLVE_IN_ROOT | RESOLVE_NO_SYMLINKS | RESOLVE_NO_MAGICLINKS;
            std::string rel = rel_of(m.point);
            int fd = static_cast<int>(syscall(SYS_openat2, proot, rel.c_str(), &how, sizeof how));
            if (fd < 0) {
                int e = errno;
                die("copy " + pa + "'s mount at " + m.point + (e == ELOOP ? " (a symlink is on the way)" : ""), e);
            }
            std::vector<long> chain{m.id};   // m 與疊在它上面、同一位置的
            for (bool grew = true; grew;) {
                grew = false;
                for (const auto& o : pmi)
                    if (o.point == m.point && std::find(chain.begin(), chain.end(), o.parent) != chain.end() &&
                        std::find(chain.begin(), chain.end(), o.id) == chain.end()) {
                        chain.push_back(o.id);
                        grew = true;
                    }
            }
            if (!covered && std::find(chain.begin(), chain.end(), mnt_id(fd)) == chain.end())
                die("copy " + pa + "'s mount at " + m.point + ": another mount is there (did it move just now? try again)", EAGAIN);
            int c = open_tree(fd, "", OPEN_TREE_CLONE | OPEN_TREE_CLOEXEC | AT_EMPTY_PATH | AT_RECURSIVE);
            if (c < 0) die("copy " + pa + "'s mount at " + m.point, errno);
            close(fd);
            tops.emplace_back(m.point, c);
        }
        for (size_t i = 0; i < mounts.size(); ++i) {
            std::string step;
            if (!mounts[i].in_src.empty()) {
                int fd = open_in_parent(proot, mounts[i].in_src, O_PATH, 0, "bind source", pa);
                sids[i] = src_id(fd);   // 照 parent 那份 mount namespace 的 mountinfo 算（跟 child 抄來的那些掛載同一套）
                struct statvfs sv;
                if (mounts[i].rw && (fstatvfs(fd, &sv) != 0 || (sv.f_flag & ST_RDONLY)))
                    die("bind source " + shown_word(mounts[i].in_src, 256) + " is read-only in " + pa + "'s ns, so it cannot be rw inside it", EROFS);
                if ((clones[i] = open_tree(fd, "", OPEN_TREE_CLONE | OPEN_TREE_CLOEXEC | AT_EMPTY_PATH | AT_RECURSIVE)) < 0)
                    die("copy bind source " + shown_word(mounts[i].in_src, 256) + " in " + pa + "'s ns", errno);
                close(fd);
            } else if (!mounts[i].in_lower.empty()) {
                // overlay 看不到下層夾底下的掛載（會露出被蓋住的）：那一層所在的掛載底下有別的掛載就不收
                std::vector<int> fds;
                for (const auto& l : mounts[i].in_lower) {
                    int fd = open_in_parent(proot, l, O_PATH | O_DIRECTORY, 0, "overlay lower", pa);
                    struct statfs sf;
                    if (fstatfs(fd, &sf) != 0) die("overlay lower " + shown_word(l, 256) + ": statfs", errno);
                    if (sf.f_type == FUSE_SUPER_MAGIC)
                        die("overlay lower " + shown_word(l, 256) + " is a FUSE mount: refused (overlay would read it as the daemon, "
                            "bypassing FUSE's own access check; bind it instead)", EPERM);
                    long id = mnt_id(fd);
                    for (const auto& m : pmi)
                        if (m.parent == id && m.id != id)
                            die("overlay lower " + shown_word(l, 256) + ": " + pa + " has a mount at " + m.point + " on the same mount (an overlay "
                                "would show what it covers); bind it instead", EBUSY);
                    fds.push_back(fd);
                }
                clones[i] = overlay_mount(fds, step);
                int e = errno;
                for (int fd : fds) close(fd);
                if (clones[i] < 0) die(step + " (" + shown_word(mounts[i].src, 256) + ")", e);
            }
        }
        // stdout、stderr：要是一般的檔，不在 proc、sysfs、cgroup、FUSE（含 daemon 的目錄）上（那些檔的權限不只看檔案的權限位）
        //（第二次審查 N3）先 O_PATH 開（不真的打開：parent 放的 FIFO 不會卡住、裝置不會被碰），沒有才建（O_EXCL、O_NONBLOCK）；
        // 查過是一般的檔，再經 /proc/self/fd 照同一個 inode 開來寫（權限照 parent 的 uid）
        auto out_in_parent = [&](int& fd, const std::string& p, const char* what) {
            if (p.empty()) return;
            close(fd);
            open_how how{};
            how.flags = O_PATH | O_CLOEXEC;
            how.resolve = RESOLVE_IN_ROOT | RESOLVE_NO_SYMLINKS | RESOLVE_NO_MAGICLINKS;
            int pf = static_cast<int>(syscall(SYS_openat2, proot, rel_of(p).c_str(), &how, sizeof how));
            if (pf < 0 && errno == ENOENT)
                close(open_in_parent(proot, p, O_WRONLY | O_CREAT | O_EXCL | O_NOCTTY | O_NONBLOCK, 0644, what, pa));
            if (pf < 0) pf = open_in_parent(proot, p, O_PATH, 0, what, pa);
            struct stat st;
            struct statfs sf;
            if (fstat(pf, &st) != 0 || fstatfs(pf, &sf) != 0) die(std::string(what) + " " + p + ": stat", errno);
            if (!S_ISREG(st.st_mode) || sf.f_type == PROC_SUPER_MAGIC || sf.f_type == SYSFS_MAGIC || sf.f_type == CGROUP2_SUPER_MAGIC ||
                sf.f_type == FUSE_SUPER_MAGIC || (aos_dev && st.st_dev == aos_dev) || (cg_dev && st.st_dev == cg_dev))
                die(std::string(what) + " " + p + " in " + pa + "'s ns is not a plain file (FIFOs, devices, proc, sysfs, cgroup and FUSE files are refused)", EPERM);
            fd = openat(W.procfd, ("self/fd/" + std::to_string(pf)).c_str(), O_WRONLY | O_APPEND | O_NOCTTY | O_CLOEXEC);
            if (fd < 0) die(std::string(what) + " " + p + " in " + pa + "'s ns: open for writing", errno);
            close(pf);
        };
        out_in_parent(fout, cfg.stdout_path, "stdout");
        out_in_parent(ferr, cfg.stderr_path, "stderr");
        fs_as(in.parent_uid, true);
        close(proot);
        if (setns(W.orignsfd, CLONE_NEWNS) != 0) die("setns", errno);
    }

    // 3. 自己一份 mount namespace，根從一塊新的 tmpfs 組起；net none 時順便開自己的 network namespace、打開 lo。
    //    根那塊 tmpfs 掛在這份的 "/" 上面（不靠外面要有哪個夾當墊腳；以前墊在 /tmp），之後 pivot_root 換過去
    if (unshare(CLONE_NEWNS) != 0) die("unshare mount namespace", errno);
    // 每隻（含 init）自己一份 IPC namespace（最小方案第 5 節第 8 條：每隻都開、不做開關）：SysV 共享記憶體／號誌／訊息佇列與
    // POSIX mqueue 只在自己這份裡，外面、兄弟建的看不到，自己建的也出不去；新的這份屬於 daemon 的 user namespace
    if (unshare(CLONE_NEWIPC) != 0) die("unshare ipc namespace", errno);
    // 在 parent 的包裡起、parent 有自己的 network namespace：進它那一份（lo 已經開了），不另開
    if (netfd >= 0) {
        if (setns(netfd, CLONE_NEWNET) != 0) die("join the parent's network namespace", errno);
        close(netfd);
    } else if (cfg.net == "proc") {
        join_net_proc(cfg, in);
        loopback_up();
    } else if (cfg.net == "none") {
        if (unshare(CLONE_NEWNET) != 0) die("unshare network namespace", errno);
        loopback_up();
    }
    std::string step;
    int root = new_fs("tmpfs", MOUNT_ATTR_NOSUID | MOUNT_ATTR_NODEV, tmpfs_opts("0755", cfg.root_size), step);
    if (root < 0) die(step + " (the root)", errno);
    if (move_mount(root, "", AT_FDCWD, "/", MOVE_MOUNT_F_EMPTY_PATH) != 0) die("attach the root tmpfs", errno);
    long root_id = mnt_id(root);
    PR.fresh.push_back(root_id);
    NOT_W.push_back(root_id);
    note_priv(root);
    if (in.parent_pid > 0) {
        // parent 的根：抄夾與 symlink；根上的每個掛載（連底下的）掛回同一個位置；再整理（卸 daemon 的、tmpfs 蓋新的）
        int count = 0;
        copy_skel(skel, root, 0, count);
        close(skel);
        std::vector<long> ids;
        for (auto& [path, c] : tops) ids.push_back(attach_tree(c, root, path));
        scrub_copied(root, root_id, ids, aos_dev, cg_dev);
        note_copied(ids, -1);   // 整理完還在的：parent 的掛載（與底下的）都是複製來的
    }
    size_t mi = 1 + in.parent_rows.size();
    for (const auto& e : cfg.ns) {
        if (e.kind == "bind") {
            long cid = mnt_id(clones[mi]);
            long id = e.in_src.empty() ? -1 : cid;
            attach(clones[mi], root, e.dst, e.rw, true, e.src, &sids[mi]);
            if (id >= 0) {
                scrub_copied(root, root_id, {id}, aos_dev, cg_dev);
                note_copied({id}, id);   // 最上面那個是 child 自己的條目（卸得掉）；底下跟著帶進來的是 parent 的
            }
            // 帶進來的子掛載（審查 6b0b00618 第 2 條）：起不來就整個不起，天空跟著這個行程沒了
            if (e.rw)
                if (std::string bad = sub_problem(cid, e.dst); !bad.empty()) layout_die(bad);
            ++mi;
        } else if (e.kind == "tmpfs") {
            mount_fs(root, e.dst, "tmpfs", MOUNT_ATTR_NOSUID | MOUNT_ATTR_NODEV, tmpfs_opts("1777", e.size));
            ++mi;
        } else if (e.kind == "proc") {
            mount_fs(root, e.dst, "proc", MOUNT_ATTR_NOSUID | MOUNT_ATTR_NODEV | MOUNT_ATTR_NOEXEC, {});
            ++mi;
        } else if (e.kind == "overlay") {
            attach(clones[mi], root, e.dst, false, true, "overlay at " + e.dst);
            ++mi;
        } else if (e.kind == "dev") {
            mount_fs(root, e.dst, "tmpfs", MOUNT_ATTR_NOSUID | MOUNT_ATTR_NOEXEC, tmpfs_opts("0755", ""));
            NOT_W.push_back(PR.fresh.back());   // /dev 那塊組好會改唯讀
            ++mi;
            for (const char* n : DEV_NODES) {
                attach(clones[mi], root, e.dst + "/" + n, true, false, std::string("/dev/") + n);
                ++mi;
            }
            if (e.tun) {
                attach(clones[mi], root, e.dst + "/net/tun", true, false, "/dev/net/tun");
                ++mi;
            }
            const char* links[][2] = {{"fd", "/proc/self/fd"}, {"stdin", "/proc/self/fd/0"},
                                      {"stdout", "/proc/self/fd/1"}, {"stderr", "/proc/self/fd/2"}};
            int d = openat2_in(root, rel_of(e.dst), O_PATH | O_DIRECTORY);
            if (d < 0) die("open " + e.dst, errno);
            for (auto& l : links)
                if (symlinkat(l[1], d, l[0]) != 0) die("symlink " + e.dst + "/" + l[0], errno);
            if (set_attr(d, "", AT_EMPTY_PATH, MOUNT_ATTR_RDONLY) != 0) die("make " + e.dst + " read-only", errno);
            close(d);
        } else if (e.kind == "symlink") {
            std::string last;
            int pfd = parent_dir(root, e.dst, last);
            if (pfd < 0 || make_at(pfd, last, false, e.src) != 0) {
                int er = errno;
                die("symlink " + e.dst + (PR.in && er == ELOOP ? " (a symlink is on the way; give the real path)" : ""), er);
            }
            close(pfd);
        }
    }
    if (init) {
        // 天空裡的位置：daemon_path（預設 /aos）＝daemon 的目錄（可寫：ctl 要寫），旁邊的 cgroup＝cgroup 夾（procs/<名>/cgroup 的相對連結才通）
        attach(aos_clone, root, init_daemon_path(cfg), true, true, "the daemon's directory");
        if (cg_clone >= 0) attach(cg_clone, root, init_cgroup_path(cfg), true, true, "the cgroup directory");
    }
    if (set_attr(root, "", AT_EMPTY_PATH, MOUNT_ATTR_RDONLY) != 0) die("make root read-only", errno);

    // 4. 換根，舊的根整片卸掉
    if (fchdir(root) != 0) die("chdir root", errno);
    if (syscall(SYS_pivot_root, ".", ".") != 0) die("pivot_root", errno);
    if (umount2(".", MNT_DETACH) != 0) die("detach old root", errno);
    if (chdir("/") != 0) die("chdir /", errno);
    close(root);

    // 5. 進自己的 cgroup（改 uid 之前：cgroup 檔屬於天空裡的 0 號）：行程放在夾底下的 self/（夾本身寫上限、開 controller 給底下）
    if (!cgroup.empty()) {
        int fd = openat(W.cgfd, (cgroup + "/self/cgroup.procs").c_str(), O_WRONLY | O_CLOEXEC);
        if (fd < 0 || write(fd, "0", 1) != 1) die("join cgroup " + cgroup, errno);
        close(fd);
    }

    // 6. 告訴 daemon 天空組好了（daemon 趁這時讀 mountinfo），等它說可以走
    //    連同自己的 mount namespace（dev、ino；之後 ctl mount／umount、start -in 只認這份，審查 F2）。自己量：start -in 的 fsuid 換過，
    //    daemon 從外面 stat 它的 /proc/<PID>/ns/mnt 會被拒
    //    還有根那塊 tmpfs 的掛載 id 與自己的 network namespace（進它天空時先對，第二次審查 N1、N5）
    struct stat mst, nst;
    if (fstatat(W.procfd, "self/ns/mnt", &mst, 0) != 0) die("stat own mount namespace", errno);
    if (fstatat(W.procfd, "self/ns/net", &nst, 0) != 0) die("stat own network namespace", errno);
    int me = open("/", O_PATH | O_DIRECTORY | O_CLOEXEC);
    unsigned long long rk = me < 0 ? 0 : mnt_key(me);
    if (rk == 0) die("read the mount id of the root", errno);
    close(me);
    say(report_fd, std::string("B") + hp + " " + std::to_string(mst.st_dev) + " " + std::to_string(mst.st_ino) + " " + std::to_string(rk) +
                       " " + std::to_string(nst.st_dev) + " " + std::to_string(nst.st_ino) + priv_list() + "\n");
    char g = 0;
    if (read(go, &g, 1) != 1 || g != 'G') _exit(1);

    // 7. 上鎖
    if (W.setgroups_ok && setgroups(0, nullptr) != 0) die("setgroups", errno);
    if (prctl(PR_CAP_AMBIENT, PR_CAP_AMBIENT_CLEAR_ALL, 0, 0, 0) != 0) die("clear ambient caps", errno);
    if (prctl(PR_SET_SECUREBITS, SECBITS, 0, 0, 0) != 0) die("securebits", errno);
    for (int c = 0; c < 64; ++c) {
        if (prctl(PR_CAPBSET_DROP, c, 0, 0, 0) != 0) {
            if (errno == EINVAL) break;
            die("drop bounding cap " + std::to_string(c), errno);
        }
    }
    uid_t u = static_cast<uid_t>(cfg.uid);
    if (setresgid(u, u, u) != 0) die("setresgid", errno);
    if (setresuid(u, u, u) != 0) die("setresuid", errno);
    set_caps(0);
    if (prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) != 0) die("no_new_privs", errno);
    if (!init || cfg.landlock) {
        // scoped（網路 proc）：不管檔案系統（Linux 只在 domain 管了檔案系統權限時擋 mount），只管訊號與 abstract socket；spawn 先查過 ABI ≥ 6
        // REFER（使用者 11-29 照推薦准）：Linux 對每個管檔案系統的 domain 都預設不准 REFER（沒列進 handled 也一樣），跨夾 rename／link
        // 一律 EXDEV（pip 從原始碼建、uv、cargo、git push／branch -m／mv、tar 的跨夾 hardlink 都壞）。這裡把 REFER 列進 handled，
        // 再加一條規則：在自己的 "/" 往下只給 REFER。這樣多出來的只有「同一個掛載裡跨夾搬與連」，理由：
        //   - 掛載邊界、唯讀、權限檢查都在 VFS，Landlock 之前：兩個掛載之間照樣 EXDEV，唯讀的照樣 EROFS，夾要可寫照樣要可寫；
        //   - 蓋住的路徑叫不到名字，搬或連都要名字（叫到的是蓋在上面那個掛載）；
        //   - 這個 domain 裡每個地方的權限都一樣（MAKE_BLOCK 哪裡都沒給，REFER 哪裡都給），搬過去拿不到新的權限；Landlock 自己的
        //     「搬了不能多拿權限」檢查照樣跑，proc 自己再疊的層（規則不一樣）照樣擋；
        //   - 規則掛在 "/" 這個 inode 上，Landlock 從路徑往上走到根都會經過它，之後 ctl mount 加的掛載也算在內；從根外面拿到的
        //     fd（不經過 "/"）拿不到 REFER，只是更嚴，不是更鬆。
        //   - 這條靠的是「"/" 上面不會再掛東西」：設定的 dst "/" 與 `ctl mount … /` 現在都拒。哪天准了，蓋上來的掛載的根不是這個
        //     inode，規則就悄悄對不到（往關的方向壞：跨夾又變回 EXDEV，不會變鬆），要記得一起改這裡（REFER 審查 11-29）。
        // ABI 1 沒有 REFER（列進 handled 會 EINVAL）：照舊只管 MAKE_BLOCK、不加規則，跨夾照舊 EXDEV，locks 裡寫明
        bool refer = !cfg.landlock_scoped && W.landlock_abi >= 2;
        LandlockAttr a{cfg.landlock_scoped ? 0
                                           : static_cast<uint64_t>(LANDLOCK_ACCESS_FS_MAKE_BLOCK | (refer ? LANDLOCK_ACCESS_FS_REFER : 0)),
                       0, 0};
        size_t sz = sizeof(uint64_t);
        if (W.landlock_abi >= 6) {
            a.scoped = 0x3;   // LANDLOCK_SCOPE_ABSTRACT_UNIX_SOCKET | LANDLOCK_SCOPE_SIGNAL
            sz = sizeof a;
        }
        int rfd = static_cast<int>(syscall(SYS_landlock_create_ruleset, &a, sz, 0));
        if (rfd < 0) die("landlock ruleset", errno);
        if (refer) {
            int rootfd = open("/", O_PATH | O_DIRECTORY | O_CLOEXEC);
            if (rootfd < 0) die("open / for the landlock refer rule", errno);
            landlock_path_beneath_attr pb{};
            pb.allowed_access = LANDLOCK_ACCESS_FS_REFER;
            pb.parent_fd = rootfd;
            if (syscall(SYS_landlock_add_rule, rfd, LANDLOCK_RULE_PATH_BENEATH, &pb, 0) != 0) die("landlock refer rule", errno);
            close(rootfd);
        }
        if (syscall(SYS_landlock_restrict_self, rfd, 0) != 0) die("landlock restrict", errno);
        close(rfd);
    }

    // 8. exec
    if (chdir(cfg.cwd.c_str()) != 0) die("chdir " + shown_word(cfg.cwd, 256), errno);
    if (dup2(fin, 0) < 0 || dup2(fout, 1) < 0 || dup2(ferr, 2) < 0) die("dup2", errno);
    close_range(3, ~0u, CLOSE_RANGE_CLOEXEC);
    // seccomp：exec 前最後一步（no_new_privs、Landlock 之後），daemon 自己的預備不受影響；過濾器 fork 前就組好了。
    // 在包裡起的先上 parent 上過的（照它當時的順序），再上自己的；Linux 每一層都看，最嚴的那個算
    for (auto& f : filters) {
        sock_fprog prog{static_cast<unsigned short>(f.size()), f.data()};
        if (syscall(SYS_seccomp, SECCOMP_SET_MODE_FILTER, 0, &prog) != 0) die("seccomp", errno);
    }
    execve(argv[0], argv.data(), envp.data());
    die("exec " + shown_word(cfg.argv[0], 256), errno);
}

// 讀一行（到 \n 或 EOF）；timeout 秒內沒讀完回 false
bool read_msg(int fd, double timeout, std::string& out, bool& eof) {
    out.clear();
    eof = false;
    double end = mono_now() + timeout;
    for (;;) {
        double left = end - mono_now();
        if (left <= 0) return false;
        pollfd p{fd, POLLIN, 0};
        int r = poll(&p, 1, static_cast<int>(left * 1000) + 1);
        if (r < 0 && errno == EINTR) continue;
        if (r <= 0) continue;
        char c;
        ssize_t n = read(fd, &c, 1);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) {
            eof = true;
            return true;
        }
        if (c == '\n') return true;
        out += c;
    }
}

// 等 pid 結束最多 secs 秒（WNOHANG 輪詢，monotonic）；收到了回 true。沒收到（例如卡在不回應的檔案系統上，SIGKILL 也要等那個
// 請求回來）就回 false、不再等：那個 PID 留給主循環平常的 reap_all 收（它略過不認得的 PID）
bool reap_within(pid_t pid, double secs) {
    double end = mono_now() + secs;
    for (;;) {
        int st;
        pid_t r = waitpid(pid, &st, WNOHANG);
        if (r == pid || (r < 0 && errno != EINTR)) return true;
        if (mono_now() >= end) return false;
        usleep(2000);
    }
}

// 子行程（起 proc 的、跑的時候掛卸的幫手）失敗或逾時：SIGKILL，最多等 KILL_WAIT 秒，沒走就留給主循環收
const double KILL_WAIT = 0.5;
bool kill_and_leave(pid_t pid, const std::string& what) {
    kill(pid, SIGKILL);
    if (reap_within(pid, KILL_WAIT)) return true;
    log(what + ": pid " + std::to_string(pid) + " did not exit " + seconds_text(KILL_WAIT) +
        " s after SIGKILL (stuck in the kernel?); not waiting for it, the main loop reaps it when it goes");
    return false;
}

std::vector<std::string> locks_of(const ProcConfig& cfg, bool init, const Inside& in) {
    std::vector<std::string> l;
    if (!in.parent.empty())
        l.push_back("inside: " + in.parent + " (a copy of its mount tree first, a fresh empty tmpfs over each of its tmpfs; cgroup under its cgroup; " +
                    (in.netfd >= 0 ? "its network namespace; " : "") + std::to_string(in.seccomp.size()) +
                    " seccomp filter(s) of it first; landlock domain beside it, not inside it)");
    if (cfg.landlock_scoped) {
        l.push_back("landlock: own domain (ABI " + std::to_string(W.landlock_abi) + "), scoped (net proc): no fs access handled, "
                    "so it may mount inside namespaces it makes; scoped: signal, abstract unix socket");
    } else if (!init || cfg.landlock) {
        std::string s = "landlock: own domain (ABI " + std::to_string(W.landlock_abi) + "); fs: make_block handled, " +
                        (W.landlock_abi >= 2 ? std::string("refer: cross-directory rename and link inside one mount (one rule on /, refer only); ")
                                             : std::string("no refer (needs ABI 2): cross-directory rename and link fail with EXDEV; "));
        s += W.landlock_abi >= 6 ? "scoped: signal, abstract unix socket"
                                 : "signal and abstract unix socket scoping not available (needs ABI 6)";
        if (init) s += "; init asked for it (locks.landlock true)";
        l.push_back(s);
    } else {
        l.push_back("landlock: none (init)");
    }
    l.push_back("capabilities: none (bounding set empty)");
    if (init)
        l.push_back("daemon directory: " + init_daemon_path(cfg) + " in its ns" +
                    (W.cgfd >= 0 ? ", cgroup directory at " + init_cgroup_path(cfg) : std::string()));
    // Landlock ABI 6 以前擋不住訊號：uid 0 的 proc（外面的使用者本人）送得到 init 與其他 uid 0 的 proc（daemon 自己不理它送的停止訊號）
    if (!init && cfg.uid == 0 && W.landlock_abi < 6)
        l.push_back("signals: can signal init and other uid-0 procs (Landlock ABI " + std::to_string(W.landlock_abi) +
                    " has no signal scoping; the daemon ignores stop signals from it)");
    l.push_back(in.netfd >= 0 ? "net: " + in.parent + "'s network namespace (loopback only)"
                : cfg.net == "proc" ? "net: own netns from net proc " + cfg.net_proc + " (asked at " + cfg.net_socket + " in its ns)"
                : cfg.net == "none" ? "net: none (own netns, loopback only)" : "net: host (the daemon's network namespace)");
    for (const auto& e : cfg.ns)
        if (e.tun) l.push_back("dev: " + e.dst + "/net/tun (net proc)");
    l.push_back("ipc: own ipc namespace (SysV shm, semaphores, message queues and POSIX mqueues are its own)");
    l.push_back("securebits: noroot, no_setuid_fixup, keep_caps_locked, no_cap_ambient_raise (all locked)");
    l.push_back("no_new_privs");
    l.push_back(seccomp_lock_line(cfg));
    l.push_back(W.setgroups_ok ? "groups: cleared" : "groups: kept (setgroups is denied without newgidmap)");
    l.push_back("ns: root built from zero, read-only root, mount and umount need capabilities it does not have");
    for (const auto& [k, v] : cfg.cgroup) l.push_back("cgroup: " + k + "=" + v);
    return l;
}

// 全部預備好的子行程（跑的時候掛／卸）：進 pid 那隻的天空，fn 在裡面做事；回 "" 或錯誤。
// 幫手成功時可以寫一行 "R<路徑>"（跳脫過的）回來，放進 real
template <class F>
std::string in_ns_helper(const Spawned& sp, const std::string& what, F fn, std::string* real = nullptr) {
    int st[2];
    if (pipe2(st, O_CLOEXEC) != 0) return "Internal pipe: " + errstr(errno);
    pid_t h = fork();
    if (h < 0) {
        close(st[0]);
        close(st[1]);
        return "Internal fork: " + errstr(errno);
    }
    if (h == 0) {
        close(st[0]);
        report_fd = st[1];
        std::string base = std::to_string(sp.pid);
        int nsfd = openat(W.procfd, (base + "/ns/mnt").c_str(), O_RDONLY | O_CLOEXEC);
        if (nsfd < 0) die("open the proc's mount namespace", errno);
        if (std::string why = ns_not_ours(sp.pid, nsfd, sp.mntns_dev, sp.mntns_ino); !why.empty()) die(why, EPERM);
        if (setns(W.orignsfd, CLONE_NEWNS) != 0) die("setns", errno);
        fn(nsfd);
        _exit(0);
    }
    close(st[1]);
    std::string msg;
    bool eof;
    bool ok = read_msg(st[0], 10, msg, eof);
    close(st[0]);
    if (!ok) {
        // 卡住了（例如來源在不回應的 FUSE 上）：不等它，主循環之後收
        kill_and_leave(h, what + " helper");
        return "Timeout " + what + " took more than 10 s";
    }
    // 幫手寫完（或沒寫）就 _exit 了；照理馬上收得到，收不到也不等
    if (!reap_within(h, 1)) log(what + " helper: pid " + std::to_string(h) + " has not exited yet; the main loop reaps it");
    if (!msg.empty() && msg[0] == 'R') {
        if (real) *real = unesc(msg.substr(1));
        return "";
    }
    return msg.empty() ? "" : msg.substr(1);
}

// 進那隻的 mount namespace：setns 之後這個行程的根就是那份的根，不經 /proc/<PID>/root（第二次審查 N2：主行程 chroot 過的話那不是
// daemon 給的根）；要是它起的時候量的那塊（掛載 id 一樣）
void enter_ns(int nsfd, const Spawned& sp) {
    if (setns(nsfd, CLONE_NEWNS) != 0) die("setns into the ns", errno);
    if (chdir("/") != 0) die("chdir into the ns", errno);
    int r = open("/", O_PATH | O_DIRECTORY | O_CLOEXEC);
    if (r < 0 || sp.root_mnt == 0 || mnt_key(r) != sp.root_mnt) die("the root of its ns is not the one the daemon made for it; not followed", EPERM);
    close(r);
}

}  // namespace

std::string spawn(const ProcConfig& cfg, bool init, long seq, Spawned& out, const Inside& in) {
    if ((!init || cfg.landlock) && W.landlock_abi < 1)
        return std::string("LandlockUnavailable this kernel has no Landlock; ") +
               (init ? "init asked for it (locks.landlock true)" : "only init may run without it");
    if (init && cfg.role == "net") return "ConfigBad init cannot have \"role\": \"net\"";   // 審查 F3（設定那邊 uid 0 已經擋了，這裡再擋一次）
    if (cfg.landlock_scoped && (init || W.landlock_abi < 6))
        return init ? std::string("ConfigBad init cannot have locks.landlock \"scoped\"")
                    : "LandlockUnavailable locks.landlock \"scoped\" needs Landlock ABI 6 (Linux 6.12), have " + std::to_string(W.landlock_abi);
    if (cfg.uid > 0 && cfg.uid > W.subuid_count)
        return "UidUnavailable uid " + std::to_string(cfg.uid) + " needs a subuid range of at least that size (have " +
               std::to_string(W.subuid_count) + ")";
    out = Spawned{};
    out.mounts = plan_mounts(cfg);
    out.mounts.insert(out.mounts.begin() + 1, in.parent_rows.begin(), in.parent_rows.end());
    if (init) {
        std::string bad = init_ns_conflict(cfg, W.cgfd >= 0);
        if (!bad.empty()) return bad;
        Mount a{"aos", "-", init_daemon_path(cfg), true};
        a.by = "daemon";   // daemon 自己加的（設定裡沒有）
        out.mounts.push_back(a);
        if (W.cgfd >= 0) {
            Mount c{"cgroup", W.cg_host, init_cgroup_path(cfg), true};
            c.by = "daemon";
            c.real = W.cg_host;   // daemon 起動時開的 cgroup 夾（小世界裡的 cgroup/ 就是它）
            out.mounts.push_back(c);
        }
    }
    out.locks = locks_of(cfg, init, in);

    // cgroup：起動前開好、寫好上限。夾 P＝p-<名>-<流水號>（在包裡起的開在 parent 的夾底下），上限寫在 P；行程放 P/self；
    // P 本身不放行程，所以 P 有的 controller 全開給底下（cgroup v2 有行程的夾不能開給底下：「no internal processes」），
    // 之後在它包裡起的 P/p-… 才寫得了上限。P 的上限管 P 底下全部（它自己與在它包裡起的）
    if (W.cgfd >= 0) {
        out.cgroup = (in.cgroup.empty() ? "" : in.cgroup + "/") + "p-" + cfg.name + "-" + std::to_string(seq);
        if (mkdirat(W.cgfd, out.cgroup.c_str(), 0755) != 0)
            return "CgroupFailed mkdir " + out.cgroup + ": " + errstr(errno);
        auto put = [&](const std::string& f, const std::string& v) {
            int fd = openat(W.cgfd, (out.cgroup + "/" + f).c_str(), O_WRONLY | O_CLOEXEC);
            bool ok = fd >= 0 && write(fd, v.data(), v.size()) == static_cast<ssize_t>(v.size());
            int e = errno;
            if (fd >= 0) close(fd);
            errno = e;
            return ok;
        };
        for (const auto& [k, v] : cfg.cgroup) {
            if (!put(k, v)) {
                int e = errno;
                cg_rmtree(out.cgroup);
                return "CgroupLimitFailed " + shown_key(k) + " (a value of " + std::to_string(v.size()) + " bytes): " + errstr(e) +
                       (e == ENOENT ? " (that controller is not delegated here)" : "");
            }
        }
        std::string err;
        if (mkdirat(W.cgfd, (out.cgroup + "/self").c_str(), 0755) != 0) err = "mkdir " + out.cgroup + "/self: " + errstr(errno);
        // 開不了的 controller 不算起不來（照理不會）：記一行；之後在它包裡起的寫那種上限時才失敗（CgroupLimitFailed）
        std::istringstream ctrls(read_fd_at(W.cgfd, out.cgroup + "/cgroup.controllers"));
        for (std::string x; err.empty() && ctrls >> x;)
            if (!put("cgroup.subtree_control", "+" + x)) log("cgroup: cannot enable " + x + " below " + out.cgroup + ": " + errstr(errno));
        if (!err.empty()) {
            cg_rmtree(out.cgroup);
            return "CgroupFailed " + err;
        }
    } else if (!cfg.cgroup.empty()) {
        return "CgroupUnavailable " + W.cg_note;
    }

    // exec 要的東西 fork 之前備好
    std::vector<std::string> env = cfg.env;
    if (env.empty()) env = {"PATH=/usr/local/bin:/usr/bin:/bin", "HOME=/"};
    std::erase_if(env, [](const std::string& e) { return e.rfind("AOS_ROOT=", 0) == 0 || e.rfind("AOS_NAME=", 0) == 0; });
    // AOS_ROOT（根 kernel 的資料夾；11-26～11-30 叫 AOS_DAEMON）只給 init：其他 proc 讀不到 daemon 的目錄，給了反而誤導【擬】
    if (init) env.push_back("AOS_ROOT=" + init_daemon_path(cfg));
    env.push_back("AOS_NAME=" + cfg.name);
    std::vector<std::string> args = cfg.argv;
    std::vector<char*> argv, envp;
    for (auto& a : args) argv.push_back(a.data());
    argv.push_back(nullptr);
    for (auto& e : env) envp.push_back(e.data());
    envp.push_back(nullptr);
    out.seccomp = in.seccomp;
    if (std::vector<sock_filter> own = seccomp_filter(cfg); !own.empty()) out.seccomp.push_back(std::move(own));

    int st[2], go[2];
    if (pipe2(st, O_CLOEXEC) != 0) return "Internal pipe: " + errstr(errno);
    if (pipe2(go, O_CLOEXEC) != 0) {
        close(st[0]);
        close(st[1]);
        return "Internal pipe: " + errstr(errno);
    }
    pid_t pid = fork();
    if (pid == 0) {
        close(st[0]);
        close(go[1]);
        report_fd = st[1];
        child(cfg, init, out.mounts, out.cgroup, argv, envp, go[0], out.seccomp, in);
    }
    close(st[1]);
    close(go[0]);
    auto fail = [&](const std::string& why) {
        close(st[0]);
        if (go[1] >= 0) close(go[1]);
        // 不用會一直等的 waitpid：卡在核心裡的子行程（bind 來源在不回應的檔案系統上）SIGKILL 也要等那個請求回來
        if (pid > 0) kill_and_leave(pid, "start " + cfg.name);
        // 卡在進 cgroup 之前的（例如拿 bind 來源時）夾是空的，照樣刪得掉；子行程還在夾裡（EBUSY）就記下來，主循環之後再刪
        if (!out.cgroup.empty() && cg_rmtree(out.cgroup) != 0) cgroup_remove_later(out.cgroup);
        return why;
    };
    if (pid < 0) return fail("Internal fork: " + errstr(errno));
    std::string msg;
    bool eof;
    // 先是每個來源的真實位置（R 行），再是「組好了」（B 行）；全部一起算 10 秒
    double build_end = mono_now() + 10;
    for (;;) {
        if (!read_msg(st[0], build_end - mono_now(), msg, eof)) return fail("Timeout building the ns took more than 10 s");
        if (msg.empty() || msg[0] != 'R') break;
        size_t tab = msg.find('\t');
        size_t i = static_cast<size_t>(std::atol(msg.c_str() + 1));
        if (tab == std::string::npos || i >= out.mounts.size()) continue;
        std::vector<std::string> reals;
        for (size_t at = tab; at != std::string::npos;) {
            size_t next = msg.find('\t', at + 1);
            reals.push_back(unesc(msg.substr(at + 1, next == std::string::npos ? std::string::npos : next - at - 1)));
            at = next;
        }
        if (out.mounts[i].kind == "overlay") out.mounts[i].real_lower = reals;
        else out.mounts[i].real = reals[0];
    }
    if (!msg.empty() && msg[0] == 'C') return fail("ConfigBad " + msg.substr(1));   // 掛載的位置不行（layout_problem）
    if (msg.empty() || msg[0] != 'B') return fail("StartFailed " + (msg.empty() ? "child exited" : msg.substr(1)));
    out.pid = pid;
    out.host_pid = std::atol(msg.c_str() + 1);
    // 它的 mount namespace（子行程還沒 exec、自己量的，是 daemon 組好的那份）：之後 ctl mount／umount、start -in 只認這份（審查 F2）
    {
        unsigned long long dv = 0, ino = 0, rk = 0, ndv = 0, nino = 0;
        if (sscanf(msg.c_str() + 1, "%*s %llu %llu %llu %llu %llu", &dv, &ino, &rk, &ndv, &nino) != 5 || (dv == 0 && ino == 0) || rk == 0 ||
            nino == 0)
            return fail("Internal the child did not report its mount namespace, root mount and network namespace");
        out.mntns_dev = static_cast<dev_t>(dv);
        out.mntns_ino = static_cast<ino_t>(ino);
        out.root_mnt = rk;
        out.netns_dev = static_cast<dev_t>(ndv);
        out.netns_ino = static_cast<ino_t>(nino);
        // 後面帶的照欄位切（空白分開）：前 6 欄（B 與 host pid、mnt ns 兩個、根掛載、net ns 兩個）固定，之後每欄第一個字是種類
        //（S：蓋在 parent tmpfs 上的掛載 id；C：從 parent 複製來的掛載 id；P：daemon 開的 tmpfs 的 dev），後面是逗號分開的數字；
        // 不在字串裡到處找 " S"（第 4 輪審查 N-2）
        out.scrub_mnt.clear();
        out.copied_mnt.clear();
        out.priv_tmpfs.clear();
        std::istringstream fields(msg);
        std::string f;
        for (int k = 0; fields >> f; ++k) {
            if (k < 6 || f.size() < 2 || (f[0] != 'S' && f[0] != 'C' && f[0] != 'P')) continue;
            for (size_t at = 1; at < f.size();) {
                if (f[0] == 'S') out.scrub_mnt.push_back(std::atol(f.c_str() + at));
                else if (f[0] == 'C') out.copied_mnt.push_back(std::atol(f.c_str() + at));
                else out.priv_tmpfs.push_back(std::strtoull(f.c_str() + at, nullptr, 10));
                at = f.find(',', at);
                if (at == std::string::npos) break;
                ++at;
            }
        }
    }
    std::string now = iso_now();   // ns.json 的 at：天空組好的時間
    for (auto& m : out.mounts) m.at = now;
    out.ns = ns_table(pid, out.mounts, out.ns_check, out.ns_json);
    out.mnt_at = mount_points(pid);   // 還沒 exec：表上的都是 daemon 放的、在它放的位置（第三次審查 M2）
    if (write(go[1], "G", 1) != 1) return fail("StartFailed child went away");
    close(go[1]);
    go[1] = -1;
    if (!read_msg(st[0], 10, msg, eof)) return fail("Timeout exec took more than 10 s");
    if (!msg.empty()) return fail("StartFailed " + msg.substr(1));
    close(st[0]);
    return "";
}

std::string live_mount(const Spawned& sp, int uid, const std::string& src, const std::string& dst, bool rw, std::string& real, long& id) {
    std::string got;
    std::string e = in_ns_helper(sp, "mount", [&](int nsfd) {
        std::string r, step;
        SrcId sid;
        int c = clone_src(src, "", r, step, &sid);
        if (c < 0) die(step, errno);
        enter_ns(nsfd, sp);
        int root = open("/", O_PATH | O_DIRECTORY | O_CLOEXEC);
        if (root < 0) die("open the root of its ns", errno);
        // 建掛載點照 start -in 的 N4 規則（第三次審查 M3）：路上一段 symlink 都不准經過；在根（daemon 做的）以外的地方用那隻的 uid 建，
        // 它自己建不了的地方 daemon 不替它建。根是唯讀的：經根的私有可寫複製建，不再暫時把它的根改成可寫（第三次審查 M1）
        long rid = mnt_id(root);
        if (rid < 0) die("read the mount id of its root", errno);
        PR.in = true;
        PR.uid = uid;
        PR.fresh = {rid};
        PR.root = root;
        PRIV.assign(sp.priv_tmpfs.begin(), sp.priv_tmpfs.end());   // 起的時候 daemon 替它開的 tmpfs（不算可寫掛載）
        // 可寫掛載裡兩層以上、或 -w 會蓋住底下已經有的掛載：拒，掛載點不建（M-1，使用者 11-29 第 1 題乙）
        if (std::string bad = layout_problem(root, dst, rw); !bad.empty()) layout_die(bad);
        int t = mkpoint(root, dst, is_dir_fd(c));
        if (t < 0) point_die(dst, errno);
        close(t);
        if (PR.rw_root >= 0) close(PR.rw_root);   // 那份複製沒掛在哪裡，關掉就沒了
        PR.rw_root = -1;
        long nid = mnt_id(c);
        attach(c, root, dst, rw, true, src, &sid);
        if (rw)
            if (std::string bad = sub_problem(nid, dst); !bad.empty()) {
                // 已經掛上了：先卸掉再拒（審查 6b0b00618 第 2 條）
                auto mi = my_mountinfo();
                auto it = std::find_if(mi.begin(), mi.end(), [&](const MiRow& r) { return r.id == nid; });
                int fd = it == mi.end() ? -1 : open_mount(root, *it, mi);
                if (fd < 0 || fchdir(W.procfd) != 0 || umount2(("self/fd/" + std::to_string(fd)).c_str(), MNT_DETACH) != 0)
                    die("take back the mount at " + dst + " after refusing it (" + bad + ")", errno ? errno : EIO);
                layout_die(bad);
            }
        say(report_fd, "R" + esc(r) + "\t" + std::to_string(nid) + "\n");
    }, &got);
    size_t tab = got.rfind('\t');
    real = got.substr(0, tab);
    id = tab == std::string::npos ? -1 : std::atol(got.c_str() + tab + 1);
    return e;
}

// 卸 DST（第三次審查 M2）：從它的根往下開，一段 symlink 都不准經過；開到的要是一個掛載的根，而且是 daemon 放在 DST 的那個
//（sp.mnt_at 記的掛載 id 與位置）；再經那個 fd 卸（不再照路徑字串卸一次）
// priv：卸完還在它天空裡的、daemon 替它開的 tmpfs 的 dev（審查 L1：卸掉設定裡的 tmpfs 後那個 dev 號碼會放出來，之後主機上新開的
// tmpfs 可能拿到同一個號碼；留在 Spawned::priv_tmpfs 的話，ctl mount 會把綁進來的那塊主機 tmpfs 當成 daemon 自己的、不算可寫。
// 天空裡還有掛載用著那個 dev 時，那塊檔案系統還在、號碼不會給別人）
std::string live_umount(const Spawned& sp, const std::string& dst, std::vector<unsigned long long>& priv) {
    std::string got;
    std::string e = in_ns_helper(sp, "umount", [&](int nsfd) {
        enter_ns(nsfd, sp);
        int root = open("/", O_PATH | O_DIRECTORY | O_CLOEXEC);
        if (root < 0) die("open the root of its ns", errno);
        open_how how{};
        how.flags = O_PATH | O_CLOEXEC;
        how.resolve = RESOLVE_IN_ROOT | RESOLVE_NO_SYMLINKS | RESOLVE_NO_MAGICLINKS;
        int fd = static_cast<int>(syscall(SYS_openat2, root, rel_of(dst).c_str(), &how, sizeof how));
        if (fd < 0) {
            int e = errno;
            die("umount " + dst + (e == ELOOP ? " (a symlink is on the way; give the real path)" : ""), e);
        }
        struct statx sx{};
        if (statx(fd, "", AT_EMPTY_PATH | AT_SYMLINK_NOFOLLOW, STATX_MNT_ID, &sx) != 0) die("umount " + dst + ": statx", errno);
        if (!(sx.stx_attributes_mask & STATX_ATTR_MOUNT_ROOT) || !(sx.stx_mask & STATX_MNT_ID))
            die("umount " + dst + ": cannot tell whether it is a mount", ENOTSUP);
        if (!(sx.stx_attributes & STATX_ATTR_MOUNT_ROOT)) die("umount " + dst + ": nothing is mounted there", EINVAL);
        long id = static_cast<long>(sx.stx_mnt_id);
        if (std::find(sp.scrub_mnt.begin(), sp.scrub_mnt.end(), id) != sp.scrub_mnt.end())
            die("umount " + dst + ": the tmpfs there is the fresh one the daemon put over the parent's tmpfs when it started this proc "
                "in the parent's pack; unmounting it would show the parent's tmpfs to the proc, so it stays", EPERM);
        // 從 parent 複製來的（遮罩、唯讀或可寫的 bind、跟著 child 自己的 bind 帶進來的子掛載）：不卸。README「要使用者定的」第 11 條甲
        //（使用者 11-30「都先按推薦」【擬】）。照開到的那個掛載的 id 認（路上不准有 symlink、從根往下開），不照路徑字串
        if (std::find(sp.copied_mnt.begin(), sp.copied_mnt.end(), id) != sp.copied_mnt.end())
            die("umount " + dst + ": the mount there was copied from the parent's ns when the daemon started this proc in the parent's pack; "
                "unmounting it could show the proc what the parent's config hides from the parent, so it stays (stop the proc to drop it)",
                EPERM);
        bool ours = false;
        for (const auto& [i, at] : sp.mnt_at) ours = ours || (i == id && at == dst);
        if (!ours)
            die("umount " + dst + ": the mount there is not the one the daemon put at " + dst +
                " (did the proc rename or move something on the way?); not unmounted", EPERM);
        if (fchdir(W.procfd) != 0) die("chdir to the daemon's procfs", errno);
        if (umount2(("self/fd/" + std::to_string(fd)).c_str(), MNT_DETACH) != 0) die("umount " + dst, errno);
        std::string keep;
        auto mi = my_mountinfo();
        for (unsigned long long d : sp.priv_tmpfs)
            if (std::any_of(mi.begin(), mi.end(), [&](const MiRow& r) { return static_cast<unsigned long long>(r.dev) == d; }))
                keep += (keep.empty() ? "" : ",") + std::to_string(d);
        say(report_fd, "R" + keep + "\n");
    }, &got);
    priv.clear();
    if (!e.empty()) {
        // 失敗多半是卸之前就停了（號碼還在用）；只有逾時不知道卸了沒有：那時一個都不留（之後 ctl mount 照可寫算，只會更嚴）
        if (e.rfind("Timeout", 0) != 0) priv = sp.priv_tmpfs;
        return e;
    }
    for (size_t at = 0; at < got.size();) {
        priv.push_back(std::strtoull(got.c_str() + at, nullptr, 10));
        at = got.find(',', at);
        if (at == std::string::npos) break;
        ++at;
    }
    return "";
}

}  // namespace d2
