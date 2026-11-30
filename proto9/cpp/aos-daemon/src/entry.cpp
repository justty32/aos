// entry.cpp：daemon 自己擺的入口（T3，11-30【擬】）——.aos/exec 與 procs/<名>/.aos/exec（靜態的 aos-daemon-entry）、宣告、範本（exec_template）、收呼叫者 stdin/stdout/stderr 的 socket（.aos/entry/stdio）與等著被 start 拿走的 fd。
#include "common.hpp"
#include "entry.hpp"

#include "aos/procfs.hpp"

#include "nlohmann/json.hpp"

#include <cerrno>
#include <chrono>
#include <cstring>
#include <fcntl.h>
#include <map>
#include <poll.h>
#include <sys/eventfd.h>
#include <mutex>
#include <sys/random.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/un.h>
#include <thread>
#include <unistd.h>

namespace d2 {

namespace {

std::shared_ptr<const std::string> BYTES;   // aos-daemon-entry 的內容（全部節點共用一份）；空＝沒擺入口

// 等著被 start 拿走的 stdin/stdout/stderr：token → fd（daemon 這邊的複本，close-on-exec）與交來的那條連線。
// 入口把連線開著直到 start 回來；連線一斷（入口結束、被殺、start 被當場拒）那組就丟掉，呼叫者的管子不會被 daemon 多拿著
struct Held {
    int fd[3];
    int conn;
    std::chrono::steady_clock::time_point at;
};
std::mutex MU;
std::map<std::string, Held> HELD;
std::vector<int> TO_CLOSE;            // 拿走或丟掉的那幾組的連線：只由收 fd 的線在兩次 poll 之間關（號碼不會在 poll 時被重用）
int WAKE = -1;                        // eventfd：叫收 fd 的線重排 poll
const size_t HELD_MAX = 64;           // 【擬】同時最多 64 組在等
const int HELD_SECONDS = 60;          // 【擬】60 秒沒被 start 拿走就關掉（連線還開著也一樣）
dev_t AOS_DEV = 0, CG_DEV = 0;        // daemon 的目錄、cgroup 夾所在的檔案系統：這兩處的 fd 不收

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

// 一個交來的 fd 收不收：夾、O_PATH、daemon 自己的目錄與 cgroup 夾上的檔不收（交給 proc 的是它的 stdin/stdout/stderr，
// 不是一條通到別處的路；daemon 目錄裡的檔（ctl）交出去就等於把 ctl 交給那隻 proc）
std::string fd_problem(int fd, const char* what) {
    struct stat st;
    if (fstat(fd, &st) != 0) return std::string(what) + ": fstat: " + errstr(errno);
    int fl = fcntl(fd, F_GETFL);
    if (fl >= 0 && (fl & O_PATH)) return std::string(what) + " is an O_PATH fd";
    if (S_ISDIR(st.st_mode)) return std::string(what) + " is a directory (a proc gets no directory fd from outside its ns)";
    if ((AOS_DEV && st.st_dev == AOS_DEV) || (CG_DEV && st.st_dev == CG_DEV))
        return std::string(what) + " is a file of the daemon's directory or its cgroup folder (that would hand ctl or the "
                                   "cgroup switches to the proc)";
    return "";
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

// 一個連線：收一則（3 個 fd），回 "ok <token>\n" 或 "error <原因>\n"
void serve(int c) {
    timeval tv{2, 0};
    setsockopt(c, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof tv);
    setsockopt(c, SOL_SOCKET, SO_SNDTIMEO, &tv, sizeof tv);
    char data[64];
    alignas(cmsghdr) char cbuf[CMSG_SPACE(sizeof(int) * 8)];
    iovec io{data, sizeof data};
    msghdr m{};
    m.msg_iov = &io;
    m.msg_iovlen = 1;
    m.msg_control = cbuf;
    m.msg_controllen = sizeof cbuf;
    ssize_t n = recvmsg(c, &m, MSG_CMSG_CLOEXEC);
    std::vector<int> fds;
    if (n >= 0)
        for (cmsghdr* h = CMSG_FIRSTHDR(&m); h; h = CMSG_NXTHDR(&m, h))
            if (h->cmsg_level == SOL_SOCKET && h->cmsg_type == SCM_RIGHTS) {
                size_t k = (h->cmsg_len - CMSG_LEN(0)) / sizeof(int);
                for (size_t i = 0; i < k; ++i) {
                    int fd;
                    memcpy(&fd, CMSG_DATA(h) + i * sizeof(int), sizeof fd);
                    fds.push_back(fd);
                }
            }
    std::string reply;
    if (n < 0) reply = "error nothing received: " + errstr(errno);
    else if ((m.msg_flags & MSG_CTRUNC) || fds.size() != 3) reply = "error send exactly 3 fds (stdin, stdout, stderr)";
    else {
        const char* what[3] = {"stdin", "stdout", "stderr"};
        for (int i = 0; i < 3 && reply.empty(); ++i) {
            std::string p = fd_problem(fds[i], what[i]);
            if (!p.empty()) reply = "error " + p;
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
                HELD[t] = Held{{fds[0], fds[1], fds[2]}, c, std::chrono::steady_clock::now()};
        }
        if (reply.empty()) {
            std::string ok = "ok " + t + "\n";
            if (send(c, ok.data(), ok.size(), MSG_NOSIGNAL) != static_cast<ssize_t>(ok.size())) {
                std::lock_guard<std::mutex> g(MU);
                auto it = HELD.find(t);
                if (it != HELD.end()) drop(it);   // 連線由這條線下一圈關
            }
            return;
        }
    }
    for (int fd : fds) close(fd);
    reply += "\n";
    if (send(c, reply.data(), reply.size(), MSG_NOSIGNAL) < 0) {}
    close(c);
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

void entry_nodes(aos::procfs::Fs& fs, const Options& o) {
    // 宣告與說明照擺（有沒有入口都一樣說清楚）；入口檔只在讀得到 aos-daemon-entry 時擺
    fs.add_dir(".aos/interfaces/aos/exec");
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
                " (build it with make); .aos/exec and procs/<name>/.aos/exec are left out");
        else BYTES = std::make_shared<const std::string>(std::move(s));
    }
    if (BYTES) fs.add_file(".aos/exec", BYTES, 0555);
    fs.add_text(".aos/interfaces/aos/exec/path", [] { return std::string(".aos/exec\n"); });
    fs.add_text(".aos/interfaces/aos/description", [] { return std::string(ROOT_DESCRIPTION); });
    fs.add_dir(".aos/entry", true);   // sockets: daemon 在這裡 bind stdio（夾 0755；別人也能 bind，但建不了普通檔）
    if (!o.exec_template.empty()) fs.add_json(".aos/entry/template.json", o.exec_template + "\n");
}

void entry_proc_nodes(aos::procfs::Fs& fs, const std::string& d) {
    if (BYTES) fs.add_file(d + "/.aos/exec", BYTES, 0555);
    fs.add_dir(d + "/.aos/interfaces/aos/exec");
    fs.add_text(d + "/.aos/interfaces/aos/exec/path", [] { return std::string(".aos/exec\n"); });
    fs.add_text(d + "/.aos/interfaces/aos/description", [] { return std::string(PROC_DESCRIPTION); });
}

void entry_listen(const std::string& sock, int cgfd) {
    struct stat st;
    if (stat(".", &st) == 0) AOS_DEV = st.st_dev;
    if (cgfd >= 0 && fstat(cgfd, &st) == 0) CG_DEV = st.st_dev;
    int s = socket(AF_UNIX, SOCK_SEQPACKET | SOCK_CLOEXEC, 0);
    sockaddr_un a{};
    a.sun_family = AF_UNIX;
    snprintf(a.sun_path, sizeof a.sun_path, "%s", sock.c_str());
    if (s < 0 || bind(s, reinterpret_cast<sockaddr*>(&a), sizeof a) != 0 || listen(s, 16) != 0) {
        log("no .aos/entry/stdio (" + errstr(errno) + "): the entry cannot hand stdin/stdout/stderr over and refuses");
        if (s >= 0) close(s);
        return;
    }
    WAKE = eventfd(0, EFD_CLOEXEC | EFD_NONBLOCK);
    // 一條線：收新連線（一個一個，一個最多等 2 秒），看著每組等著的那條連線（斷了就丟那組），每秒丟一次等太久的。
    // daemon 結束時整個行程走，不用收這條線
    std::thread([s] {
        for (;;) {
            std::vector<pollfd> pf{{s, POLLIN, 0}, {WAKE, POLLIN, 0}};
            {
                std::lock_guard<std::mutex> g(MU);
                for (int c : TO_CLOSE) close(c);
                TO_CLOSE.clear();
                expire();
                for (int c : TO_CLOSE) close(c);
                TO_CLOSE.clear();
                for (const auto& [t, h] : HELD) pf.push_back({h.conn, POLLIN, 0});
            }
            if (poll(pf.data(), pf.size(), 1000) < 0) {
                if (errno == EINTR) continue;
                log(".aos/entry/stdio: poll: " + errstr(errno) + "; stops taking fds");
                return;
            }
            if (pf[1].revents) {
                uint64_t n;
                if (read(WAKE, &n, sizeof n) < 0) {}
            }
            for (size_t i = 2; i < pf.size(); ++i) {
                if (!pf[i].revents) continue;
                std::lock_guard<std::mutex> g(MU);
                for (auto it = HELD.begin(); it != HELD.end(); ++it)
                    if (it->second.conn == pf[i].fd) {   // 還在表上（沒被 start 拿走）：入口那頭斷了或亂寫，丟掉
                        drop(it);
                        break;
                    }
            }
            if (pf[0].revents) {
                int c = accept4(s, nullptr, nullptr, SOCK_CLOEXEC);
                if (c < 0) {
                    if (errno == EINTR || errno == ECONNABORTED || errno == EAGAIN) continue;
                    log(".aos/entry/stdio: accept: " + errstr(errno) + "; stops taking fds");
                    return;
                }
                serve(c);
            }
        }
    }).detach();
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
    TO_CLOSE.push_back(it->second.conn);
    HELD.erase(it);
    wake_taker();
    return "";
}

StdioFds::~StdioFds() { close3(fd); }

}  // namespace d2
