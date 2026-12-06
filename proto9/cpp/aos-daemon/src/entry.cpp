// entry.cpp：daemon 自己擺的入口（T3，11-30【擬】）——.aos/kernel/exec 與 procs/<名>/.aos/kernel/exec（靜態的 aos-daemon-entry）、說明（.aosm）、範本（exec_template）、收呼叫者 stdin/stdout/stderr 與開轉送管子的 socket（.aos/entry/stdio）、等著被 start 拿走的 fd。
#include "common.hpp"
#include "entry.hpp"

#include "aos/procfs.hpp"

#include "nlohmann/json.hpp"

#include <algorithm>
#include <cerrno>
#include <chrono>
#include <cstring>
#include <fcntl.h>
#include <functional>
#include <map>
#include <poll.h>
#include <sys/eventfd.h>
#include <mutex>
#include <sys/random.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <sys/un.h>
#include <thread>
#include <unistd.h>

namespace d2 {

namespace {

std::shared_ptr<const std::string> BYTES;   // aos-daemon-entry 的內容（全部節點共用一份）；空＝沒擺入口

// 等著被 start 拿走的 stdin/stdout/stderr：token → fd（daemon 這邊的複本，close-on-exec）與交來的那條連線。
// 入口把連線開著；連線一斷（入口結束、被殺、start 被當場拒）那組就丟掉，呼叫者的東西不會被 daemon 多拿著
struct Held {
    int fd[3];
    int conn;
    std::chrono::steady_clock::time_point at;
};
std::mutex MU;
std::map<std::string, Held> HELD;
std::map<int, std::function<void()>> WATCH;   // 審查 L5：起了的那隻的連線 → 連線斷了要叫的（殺那隻）
std::vector<int> TO_CLOSE;            // 拿走或丟掉的那幾組的連線：只由收 fd 的線在兩次 poll 之間關（號碼不會在 poll 時被重用）
int WAKE = -1;                        // eventfd：叫收 fd 的線重排 poll
const size_t HELD_MAX = 64;           // 【擬】同時最多 64 組在等
const int HELD_SECONDS = 60;          // 【擬】60 秒沒被 start 拿走就關掉（連線還開著也一樣）
const size_t PENDING_MAX = 64;        // 【擬】連上了、還沒送 fd 的連線最多 64 條（再多的當場回 error 關掉）
const int PENDING_MS = 2000;          // 【擬】連上後 2 秒內要送 fd，不然關掉（各條各算，不擋別條：審查 L1）
dev_t AOS_DEV = 0, CG_DEV = 0;        // daemon 的目錄、cgroup 夾所在的檔案系統：這兩處的 fd 不收
std::string SOCK_PATH;                // 相對 daemon 目錄（daemon 的 cwd）的 socket 路徑
ino_t SOCK_INO = 0;                   // bind 出來的那個節點（被刪或換掉就重擺：審查 L2）

void close3(const int* f) {
    for (int i = 0; i < 3; ++i)
        if (f[i] >= 0) close(f[i]);
}

void wake_taker() {
    uint64_t one = 1;
    if (WAKE >= 0 && write(WAKE, &one, sizeof one) < 0) {}
}

// 拿著 MU 叫：丟掉一組（fd 關掉、連線交給收 fd 的線關）
std::map<std::string, Held>::iterator drop(std::map<std::string, Held>::iterator it) {
    close3(it->second.fd);
    TO_CLOSE.push_back(it->second.conn);
    return HELD.erase(it);
}

// 拿著 MU 叫：丟掉等太久的
void expire() {
    auto now = std::chrono::steady_clock::now();
    for (auto it = HELD.begin(); it != HELD.end();)
        it = now - it->second.at > std::chrono::seconds(HELD_SECONDS) ? drop(it) : std::next(it);
}

// 一個交來的 fd 收不收。收的只有 socket、終端機、/dev/null 一類（1 號主設備的 null、zero、full、random、urandom）。
// 審查 M1（11-30）：普通檔、管子（匿名的也一樣）、FIFO、塊設備、其他字元設備，proc 能經 /proc/self/fd/N 用比這個 fd 大的權限
// 再開一次（uid 0 的 proc 擁有呼叫者的檔：唯讀交來的檔開成可寫、只准附加的 log 開成可讀；fchmod 也行），所以不收——
// 入口要這幾種轉，管子由 daemon 開（審查第二輪；daemon 分不出送來的管子是新開的還是呼叫者自己的，所以送來的管子一律不收）。
// socket 再開是 ENXIO；終端機照交（README「入口」寫了 CMD 拿到終端機能做的事）。
// 另外：夾、O_PATH、daemon 自己的目錄與 cgroup 夾上的檔不收（daemon 目錄裡的檔（ctl）交出去就等於把 ctl 交給那隻 proc）
std::string fd_problem(int fd, const char* what) {
    struct stat st;
    if (fstat(fd, &st) != 0) return std::string(what) + ": fstat: " + errstr(errno);
    int fl = fcntl(fd, F_GETFL);
    if (fl >= 0 && (fl & O_PATH)) return std::string(what) + " is an O_PATH fd";
    if (S_ISDIR(st.st_mode)) return std::string(what) + " is a directory (a proc gets no directory fd from outside its ns)";
    if ((AOS_DEV && st.st_dev == AOS_DEV) || (CG_DEV && st.st_dev == CG_DEV))
        return std::string(what) + " is a file of the daemon's directory or its cgroup folder (that would hand ctl or the "
                                   "cgroup switches to the proc)";
    if (S_ISSOCK(st.st_mode)) return "";
    const char* kind = nullptr;
    if (S_ISCHR(st.st_mode)) {
        if (isatty(fd)) return "";
        unsigned ma = major(st.st_rdev), mi = minor(st.st_rdev);
        if (ma == 1 && (mi == 3 || mi == 5 || mi == 7 || mi == 8 || mi == 9)) return "";
        kind = "a character device other than a terminal or /dev/null, /dev/zero, /dev/full, /dev/random, /dev/urandom";
    } else if (S_ISREG(st.st_mode)) {
        kind = "a regular file";
    } else if (S_ISFIFO(st.st_mode)) {
        kind = "a pipe or FIFO";
    } else if (S_ISBLK(st.st_mode)) {
        kind = "a block device";
    } else {
        kind = "neither a socket, a terminal nor /dev/null";
    }
    return std::string(what) + " is " + kind +
           ": the proc could open it again through /proc/self/fd with more access than this fd gives (write a file handed "
           "over for reading, read one handed over for appending); ask for a pipe instead (\"stdio pipe ...\": the daemon "
           "makes it, and the daemon's entry copies between it and the caller's fd)";
}

// 一則收到的訊息帶來的 fd（SCM_RIGHTS），全部拿出來。審查第三輪 L1：長度 0 的訊息也可能帶 fd（SEQPACKET 收到 0 不一定是
// 對方關了），控制區太小（MSG_CTRUNC）時放得下的那幾個也已經裝進 daemon 了——所以每次 recvmsg 之後不管長度、不管有沒有
// 截斷都先叫這個，提早回去之前把它們關掉
std::vector<int> fds_of(msghdr& m) {
    std::vector<int> fds;
    for (cmsghdr* h = CMSG_FIRSTHDR(&m); h; h = CMSG_NXTHDR(&m, h))
        if (h->cmsg_level == SOL_SOCKET && h->cmsg_type == SCM_RIGHTS && h->cmsg_len >= CMSG_LEN(0)) {
            size_t k = (h->cmsg_len - CMSG_LEN(0)) / sizeof(int);
            for (size_t i = 0; i < k; ++i) {
                int fd;
                memcpy(&fd, CMSG_DATA(h) + i * sizeof(int), sizeof fd);
                fds.push_back(fd);
            }
        }
    return fds;
}

std::string hex_token() {
    unsigned char r[16];
    size_t got = 0;
    while (got < sizeof r) {
        ssize_t n = getrandom(r + got, sizeof r - got, 0);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) return "";
        got += static_cast<size_t>(n);
    }
    static const char* hx = "0123456789abcdef";
    std::string t;
    for (unsigned char c : r) {
        t += hx[c >> 4];
        t += hx[c & 15];
    }
    return t;
}

// 審查第二輪（11-30【擬】）：要轉的串流，管子由 daemon 開。proc 拿這一頭，入口拿另一頭；proc 經 /proc/self/fd/N 再開只開得到
// 這條管子（不是呼叫者的檔或管子），所以 M1 照樣擋住，而 /dev/stdout 這類照用、讀的人走了照樣 SIGPIPE。
// 權限給 0666：管子的 inode 屬於 daemon 的 uid，uid 5 的 proc 再開自己的 /proc/self/fd/1 要過這一關；別人要碰到這條管子得先
// 進得了拿著它的行程的 /proc/<PID>/fd（ptrace 的規矩），所以不多給誰什麼
bool relay_pipe(int p[2]) {
    if (pipe2(p, O_CLOEXEC) != 0) return false;
    if (fchmod(p[0], 0666) != 0) {}
    return true;
}

// 收到的那則的字："stdio"（舊的寫法＝fd fd fd）或 "stdio S0 S1 S2"，S 是 fd（附一個 fd）或 pipe（daemon 開管子），
// S2 也可以是 pipe1（stderr 跟 stdout 同一條管子：stdout 要是 pipe）。回 "" 或原因；spec[i]：0＝fd、1＝pipe、2＝pipe1
std::string parse_spec(const char* data, size_t n, int spec[3]) {
    std::string t(data, n);
    std::vector<std::string> w;
    size_t i = 0;
    while (i < t.size()) {
        size_t j = t.find(' ', i);
        if (j == std::string::npos) j = t.size();
        if (j > i) w.push_back(t.substr(i, j - i));
        i = j + 1;
    }
    const char* form = "send \"stdio\" with 3 fds, or \"stdio S0 S1 S2\" (S: fd, pipe; S2 may be pipe1) with one fd per fd";
    if (w.empty() || w[0] != "stdio") return form;
    if (w.size() == 1) {
        spec[0] = spec[1] = spec[2] = 0;
        return "";
    }
    if (w.size() != 4) return form;
    for (int k = 0; k < 3; ++k) {
        const std::string& x = w[1 + k];
        if (x == "fd") spec[k] = 0;
        else if (x == "pipe") spec[k] = 1;
        else if (x == "pipe1" && k == 2) spec[k] = 2;
        else return form;
    }
    if (spec[2] == 2 && spec[1] != 1) return "pipe1 (stderr on stdout's pipe) needs stdout to be pipe";
    return "";
}

// 一個讀得了的連線（非阻塞）：收一則，回 "ok <token>\n"（要了管子的，附上入口那一頭：stdin 是寫的那頭加一份讀的那頭（入口拿來
// 看 CMD 結束時還剩多少沒讀），stdout、stderr 是讀的那頭；pipe1 不另附）或 "error <原因>\n"。回 false＝還沒東西（照舊等）；
// true＝這條處理完了（放進 HELD，或回了 error、關掉）
bool serve(int c) {
    char data[64];
    alignas(cmsghdr) char cbuf[CMSG_SPACE(sizeof(int) * 8)];
    iovec io{data, sizeof data};
    msghdr m{};
    m.msg_iov = &io;
    m.msg_iovlen = 1;
    m.msg_control = cbuf;
    m.msg_controllen = sizeof cbuf;
    ssize_t n = recvmsg(c, &m, MSG_CMSG_CLOEXEC | MSG_DONTWAIT);
    if (n < 0 && (errno == EAGAIN || errno == EINTR)) return false;
    std::vector<int> fds = n < 0 ? std::vector<int>{} : fds_of(m);
    if (n <= 0) {   // 對方關了、送了一則空的（帶來的 fd 也關掉：審查第三輪 L1）或出錯
        for (int fd : fds) close(fd);
        close(c);
        return true;
    }
    std::string reply;
    int spec[3] = {0, 0, 0};
    if (m.msg_flags & MSG_TRUNC) reply = "error the request is longer than 64 bytes";
    else reply = parse_spec(data, static_cast<size_t>(n), spec);
    if (!reply.empty() && reply.compare(0, 6, "error ") != 0) reply = "error " + reply;
    int want = 0;
    for (int s : spec) want += s == 0;
    if (reply.empty() && ((m.msg_flags & MSG_CTRUNC) || static_cast<int>(fds.size()) != want))
        reply = "error send exactly one fd for each stream given as fd (" + std::to_string(want) + " here; got " +
                std::to_string(fds.size()) + ")";
    int proc[3] = {-1, -1, -1};   // proc 那邊的三個
    std::vector<int> back;        // 給入口的（要了管子的那幾頭）
    if (reply.empty()) {
        const char* what[3] = {"stdin", "stdout", "stderr"};
        size_t next = 0;
        for (int i = 0; i < 3 && reply.empty(); ++i)
            if (spec[i] == 0) {
                std::string p = fd_problem(fds[next], what[i]);
                if (!p.empty()) reply = "error " + p;
                proc[i] = fds[next++];
            }
        for (int i = 0; i < 3 && reply.empty(); ++i) {
            int p[2];
            if (spec[i] == 2) {
                proc[i] = fcntl(proc[1], F_DUPFD_CLOEXEC, 0);
                if (proc[i] < 0) reply = "error dup: " + errstr(errno);
            } else if (spec[i] == 1) {
                if (!relay_pipe(p)) {
                    reply = "error pipe: " + errstr(errno);
                } else if (i == 0) {
                    proc[0] = p[0];
                    back.push_back(p[1]);
                    int r = fcntl(p[0], F_DUPFD_CLOEXEC, 0);
                    if (r < 0) reply = "error dup: " + errstr(errno);
                    else back.push_back(r);
                } else {
                    proc[i] = p[1];
                    back.push_back(p[0]);
                }
            }
        }
        if (!reply.empty()) {
            // 收來的 fd 下面整批關；這裡只關自己開的（spec 不是 fd 的那幾個）
            for (int i = 0; i < 3; ++i)
                if (spec[i] != 0 && proc[i] >= 0) close(proc[i]);
            for (int b : back) close(b);
            back.clear();
        }
    }
    if (reply.empty()) {
        std::string t = hex_token();
        if (t.empty()) reply = "error no random token: " + errstr(errno);
        {
            std::lock_guard<std::mutex> g(MU);
            if (!t.empty() && HELD.size() >= HELD_MAX)
                reply = "error " + std::to_string(HELD_MAX) + " fd sets are already waiting for their start; try again later";
            else if (!t.empty())
                // 回 token 之前就放進表：入口一拿到就可能寫 start，那時一定要找得到
                HELD[t] = Held{{proc[0], proc[1], proc[2]}, c, std::chrono::steady_clock::now()};
        }
        if (reply.empty()) {
            std::string ok = "ok " + t + "\n";
            iovec oi{ok.data(), ok.size()};
            msghdr om{};
            om.msg_iov = &oi;
            om.msg_iovlen = 1;
            alignas(cmsghdr) char ob[CMSG_SPACE(sizeof(int) * 4)];
            if (!back.empty()) {
                memset(ob, 0, sizeof ob);
                om.msg_control = ob;
                om.msg_controllen = CMSG_SPACE(sizeof(int) * back.size());
                cmsghdr* h = CMSG_FIRSTHDR(&om);
                h->cmsg_level = SOL_SOCKET;
                h->cmsg_type = SCM_RIGHTS;
                h->cmsg_len = CMSG_LEN(sizeof(int) * back.size());
                memcpy(CMSG_DATA(h), back.data(), sizeof(int) * back.size());
            }
            ssize_t w = sendmsg(c, &om, MSG_NOSIGNAL | MSG_DONTWAIT);
            // 入口那幾頭交出去了（或交不出去）：daemon 的複本馬上關，不然 stdin 永遠不到底、stdout 的讀的人永遠在
            for (int b : back) close(b);
            if (w != static_cast<ssize_t>(ok.size())) {
                std::lock_guard<std::mutex> g(MU);
                auto it = HELD.find(t);
                if (it != HELD.end()) drop(it);   // 連線由這條線下一圈關
            }
            return true;
        }
        for (int i = 0; i < 3; ++i)
            if (spec[i] != 0 && proc[i] >= 0) close(proc[i]);
        for (int b : back) close(b);
    }
    for (int fd : fds) close(fd);
    reply += "\n";
    if (send(c, reply.data(), reply.size(), MSG_NOSIGNAL | MSG_DONTWAIT) < 0) {}
    close(c);
    return true;
}

// 審查第二輪 L-e：當場拒的連線，先把對方已經送來的收掉（帶來的 fd 關掉）再關。對方送的那則還在這頭沒讀就關，對方讀回覆時
// 拿到的是 ECONNRESET、看不到 error 那句
void refuse(int c, const std::string& line) {
    if (send(c, line.data(), line.size(), MSG_NOSIGNAL | MSG_DONTWAIT) < 0) {}
    shutdown(c, SHUT_WR);
    for (int i = 0; i < 4; ++i) {
        char data[64];
        alignas(cmsghdr) char cbuf[CMSG_SPACE(sizeof(int) * 8)];
        iovec io{data, sizeof data};
        msghdr m{};
        m.msg_iov = &io;
        m.msg_iovlen = 1;
        m.msg_control = cbuf;
        m.msg_controllen = sizeof cbuf;
        ssize_t n = recvmsg(c, &m, MSG_CMSG_CLOEXEC | MSG_DONTWAIT);
        if (n >= 0)   // 長度 0 的那則帶來的 fd 也關（審查第三輪 L1）
            for (int fd : fds_of(m)) close(fd);
        if (n <= 0) break;
    }
    close(c);
}

// 在 SOCK_PATH bind 一個新的（非阻塞）；回 fd 或 -1（errno 照留）。SOCK_INO 記下節點
int make_listener() {
    int s = socket(AF_UNIX, SOCK_SEQPACKET | SOCK_CLOEXEC | SOCK_NONBLOCK, 0);
    if (s < 0) return -1;
    sockaddr_un a{};
    a.sun_family = AF_UNIX;
    snprintf(a.sun_path, sizeof a.sun_path, "%s", SOCK_PATH.c_str());
    struct stat st;
    if (bind(s, reinterpret_cast<sockaddr*>(&a), sizeof a) != 0 || listen(s, 16) != 0 || lstat(SOCK_PATH.c_str(), &st) != 0) {
        int e = errno;
        close(s);
        errno = e;
        return -1;
    }
    SOCK_INO = st.st_ino;
    return s;
}

// 審查 L2：每秒看一次 socket 節點還是不是自己 bind 的那個；被刪了（外面或 init 都刪得了）或換成別的，就刪掉那裡的、重新 bind。
// 不拿 MU（lstat 經 daemon 自己的 FUSE 掛載，回答的線不拿 MU）
void keep_socket(int& s, bool& said) {
    struct stat st;
    bool there = lstat(SOCK_PATH.c_str(), &st) == 0;
    if (there && S_ISSOCK(st.st_mode) && st.st_ino == SOCK_INO) return;
    if (there && unlink(SOCK_PATH.c_str()) != 0) {
        if (!said) log(SOCK_PATH + " is not the daemon's socket any more and cannot be removed: " + errstr(errno));
        said = true;
        return;
    }
    int n = make_listener();
    if (n < 0) {
        if (!said) log(SOCK_PATH + " was removed and cannot be made again: " + errstr(errno) + " (tries again every second)");
        said = true;
        return;
    }
    if (s >= 0) close(s);
    s = n;
    said = false;
    log(SOCK_PATH + (there ? " was replaced by something else" : " was removed") + "; made it again");
}

void taker(int s) {
    struct Pending {
        int c;
        std::chrono::steady_clock::time_point at;
    };
    using clock = std::chrono::steady_clock;
    std::vector<Pending> pending;
    auto pause_until = clock::now(), next_check = clock::now() + std::chrono::seconds(1);
    std::string last_err;
    auto last_err_at = clock::now() - std::chrono::hours(1);
    bool said = false;
    for (;;) {
        std::vector<pollfd> pf{{WAKE, POLLIN, 0}};
        size_t n_held = 0, n_watch = 0;
        {
            std::lock_guard<std::mutex> g(MU);
            for (int c : TO_CLOSE) close(c);
            TO_CLOSE.clear();
            expire();
            for (int c : TO_CLOSE) close(c);
            TO_CLOSE.clear();
            for (const auto& [t, h] : HELD) pf.push_back({h.conn, POLLIN, 0});
            n_held = HELD.size();
            for (const auto& [c, f] : WATCH) pf.push_back({c, POLLIN, 0});
            n_watch = WATCH.size();
        }
        auto now = clock::now();
        for (size_t i = 0; i < pending.size();)
            if (now - pending[i].at > std::chrono::milliseconds(PENDING_MS)) {
                close(pending[i].c);   // 2 秒沒送東西：關掉（只這一條）
                pending.erase(pending.begin() + static_cast<long>(i));
            } else {
                ++i;
            }
        size_t p0 = pf.size();
        for (const auto& p : pending) pf.push_back({p.c, POLLIN, 0});
        bool listening = s >= 0 && now >= pause_until;
        if (listening) pf.push_back({s, POLLIN, 0});
        auto until = next_check;
        for (const auto& p : pending) until = std::min(until, p.at + std::chrono::milliseconds(PENDING_MS) + std::chrono::milliseconds(1));
        if (!listening && s >= 0) until = std::min(until, pause_until);
        long ms = std::chrono::duration_cast<std::chrono::milliseconds>(until - now).count();
        int r = poll(pf.data(), pf.size(), static_cast<int>(std::clamp(ms, 0L, 1000L)));
        if (r < 0 && errno != EINTR) {
            log(".aos/entry/stdio: poll: " + errstr(errno));
            usleep(100000);
            continue;
        }
        if (clock::now() >= next_check) {
            keep_socket(s, said);
            next_check = clock::now() + std::chrono::seconds(1);
        }
        if (r <= 0) continue;
        if (pf[0].revents) {
            uint64_t n;
            if (read(WAKE, &n, sizeof n) < 0) {}
        }
        for (size_t i = 1; i < 1 + n_held; ++i) {
            if (!pf[i].revents) continue;
            std::lock_guard<std::mutex> g(MU);
            for (auto it = HELD.begin(); it != HELD.end(); ++it)
                if (it->second.conn == pf[i].fd) {   // 還在表上（沒被 start 拿走）：入口那頭斷了或亂寫，丟掉
                    drop(it);
                    break;
                }
        }
        std::vector<std::function<void()>> gone;
        for (size_t i = 1 + n_held; i < 1 + n_held + n_watch; ++i) {
            if (!pf[i].revents) continue;
            char b[256];
            ssize_t k = recv(pf[i].fd, b, sizeof b, MSG_DONTWAIT);
            if (k > 0 || (k < 0 && (errno == EAGAIN || errno == EINTR))) continue;   // 送來的字不管；斷了才算
            std::lock_guard<std::mutex> g(MU);
            auto it = WATCH.find(pf[i].fd);
            if (it == WATCH.end()) continue;
            gone.push_back(std::move(it->second));
            WATCH.erase(it);
            close(pf[i].fd);
        }
        {
            std::vector<Pending> keep;
            for (size_t i = 0; i < pending.size(); ++i)
                if (!(pf[p0 + i].revents && serve(pending[i].c))) keep.push_back(pending[i]);
            pending.swap(keep);
        }
        if (listening && pf.back().revents) {
            for (int i = 0; i < 16; ++i) {
                int c = accept4(s, nullptr, nullptr, SOCK_CLOEXEC | SOCK_NONBLOCK);
                if (c < 0) {
                    if (errno == EAGAIN || errno == EWOULDBLOCK || errno == EINTR || errno == ECONNABORTED) break;
                    // 審查 L2：EMFILE 這類一時的錯不讓這條線停掉；先歇 200 ms（不然聽的 socket 一直可讀、空轉），每種錯 10 秒最多記一行
                    std::string e = errstr(errno);
                    if (e != last_err || clock::now() - last_err_at > std::chrono::seconds(10)) {
                        log(".aos/entry/stdio: accept: " + e + "; tries again in 200 ms");
                        last_err = e;
                        last_err_at = clock::now();
                    }
                    pause_until = clock::now() + std::chrono::milliseconds(200);
                    break;
                }
                if (pending.size() >= PENDING_MAX) {
                    refuse(c, "error " + std::to_string(PENDING_MAX) + " connections are already waiting to send their fds; try again later\n");
                    continue;
                }
                pending.push_back({c, clock::now()});
            }
        }
        for (auto& f : gone) f();   // 不拿 MU：on_drop 要拿表的鎖
    }
}

}  // namespace

std::string exec_template_problem(const std::string& text, std::string& compact) {
    std::string why = json_problem(text);
    if (!why.empty()) return why;
    nlohmann::json j = nlohmann::json::parse(text);
    if (!j.is_object()) return "must be a JSON object (a proc config without name and argv)";
    for (const char* k : {"name", "argv", "stdout", "stderr", "stdio", "daemon_access", "daemon_path"})
        if (j.contains(k))
            return std::string("may not have \"") + k +
                   "\" (the entry gives name, argv and stdio; stdout and stderr are the caller's; daemon_access and "
                   "daemon_path are init's)";
    compact = j.dump();
    nlohmann::json t = j;
    t["name"] = "exec-check";
    t["argv"] = nlohmann::json::array({"/x"});
    try {
        ProcConfig c = parse_config(t.dump(), "exec_template");
        if (std::string e = load_seccomp_list(c); !e.empty()) return e;
    } catch (const std::exception& e) {
        return e.what();
    }
    return "";
}

// .aosm 的內容：{"description": 說明}，一行 JSON（說明本身以 \n 結尾，JSON 裡去掉）
static std::string aosm_of(const char* description) {
    std::string d(description);
    if (!d.empty() && d.back() == '\n') d.pop_back();
    return nlohmann::json{{"description", d}}.dump() + "\n";
}

void entry_nodes(aos::procfs::Fs& fs, const Options& o) {
    // .aos/kernel/ 與說明照擺（有沒有入口都一樣說清楚）；入口檔只在讀得到 aos-daemon-entry 時擺。
    // 12-01：入口搬到 .aos/kernel/exec（proto9 spec 第 13～14 條），舊的 aos/exec/path 宣告拿掉（第 15 條：不再適用）
    fs.add_dir(".aos/kernel");
    if (!o.entry_path.empty()) {
        int fd = open(o.entry_path.c_str(), O_RDONLY | O_CLOEXEC);
        std::string s;
        if (fd >= 0) {
            char buf[65536];
            for (;;) {
                ssize_t n = read(fd, buf, sizeof buf);
                if (n < 0 && errno == EINTR) continue;
                if (n <= 0) break;
                s.append(buf, static_cast<size_t>(n));
                if (s.size() > (16u << 20)) break;
            }
            close(fd);
        }
        if (fd < 0 || s.size() < 4 || s.compare(0, 4, "\x7f" "ELF") != 0)
            log("no entry: cannot read " + o.entry_path + (fd < 0 ? ": " + errstr(errno) : " (not an ELF)") +
                " (build it with make); .aos/kernel/exec and procs/<name>/.aos/kernel/exec are left out");
        else BYTES = std::make_shared<const std::string>(std::move(s));
    }
    if (BYTES) {
        fs.add_file(".aos/kernel/exec", BYTES, 0555);
    }
    // 說明放 .aosm（一夾一份 JSON，認得的鍵只有 description；使用者 12-06「A.description」，proto9 spec/iface.md §4.6）。
    // 12-06 以前放 .aos/decl/aos/description；.aos/decl/<介面名> 那套 12-06 從規範拿掉了（spec/README.md 第一節開頭）
    fs.add_json(".aosm", aosm_of(ROOT_DESCRIPTION));
    fs.add_dir(".aos/entry", true);   // sockets: daemon 在這裡 bind stdio（夾 0755；別人也能 bind，但建不了普通檔）
    if (!o.exec_template.empty()) fs.add_json(".aos/entry/template.json", o.exec_template + "\n");
}

void entry_proc_nodes(aos::procfs::Fs& fs, const std::string& d) {
    fs.add_dir(d + "/.aos/kernel");
    if (BYTES) {
        fs.add_file(d + "/.aos/kernel/exec", BYTES, 0555);
    }
    fs.add_json(d + "/.aosm", aosm_of(PROC_DESCRIPTION));
}

void entry_listen(const std::string& sock, int cgfd) {
    struct stat st;
    if (stat(".", &st) == 0) AOS_DEV = st.st_dev;
    if (cgfd >= 0 && fstat(cgfd, &st) == 0) CG_DEV = st.st_dev;
    SOCK_PATH = sock;
    int s = make_listener();
    if (s < 0) {
        log("no .aos/entry/stdio (" + errstr(errno) + "): the entry cannot hand stdin/stdout/stderr over and refuses");
        return;
    }
    WAKE = eventfd(0, EFD_CLOEXEC | EFD_NONBLOCK);
    // 一條線：收新連線（各條各有 2 秒的期限，互不阻擋：審查 L1）、看著每組等著的那條連線（斷了就丟那組）、看著起了的那隻的連線
    // （斷了就殺那隻：審查 L5）、每秒丟一次等太久的、每秒看一次 socket 節點還在不在（審查 L2）。daemon 結束時整個行程走，不用收這條線
    std::thread(taker, s).detach();
}

std::string entry_take(const std::string& token, std::shared_ptr<StdioFds>& out) {
    std::lock_guard<std::mutex> g(MU);
    expire();
    auto it = HELD.find(token);
    if (it == HELD.end())
        return "StdioUnknown " + shown_word(token) + " (no fds wait under this token: never handed over through "
               ".aos/entry/stdio, used already, or older than " + std::to_string(HELD_SECONDS) + " s)";
    out = std::make_shared<StdioFds>();
    for (int i = 0; i < 3; ++i) out->fd[i] = it->second.fd[i];
    out->conn = it->second.conn;   // start 起得來就交給 entry_watch；不然跟著這組關（經收 fd 的線）
    HELD.erase(it);
    wake_taker();
    return "";
}

void entry_watch(int conn, std::function<void()> on_drop) {
    std::lock_guard<std::mutex> g(MU);
    WATCH[conn] = std::move(on_drop);
    wake_taker();
}

StdioFds::~StdioFds() {
    close3(fd);
    if (conn >= 0) {
        std::lock_guard<std::mutex> g(MU);
        TO_CLOSE.push_back(conn);
        wake_taker();
    }
}

}  // namespace d2
