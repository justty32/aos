// entry.hpp：daemon 自己擺的入口（entry.cpp）給 daemon.cpp、main.cpp、spawn.cpp 用的那幾個函式與說明文字。
#pragma once

#include "common.hpp"

#include <functional>
#include <memory>
#include <string>

namespace aos::procfs {
class Fs;
}

namespace d2 {

// start 時從 .aos/entry/stdio 拿到的 stdin/stdout/stderr（daemon 這邊的複本，close-on-exec）；最後一個放手時關掉
struct StdioFds {
    int fd[3] = {-1, -1, -1};
    int conn = -1;   // 交來的那條連線（start 起得來就交給 entry_watch；沒交出去的跟著這組一起關）
    StdioFds() = default;
    StdioFds(const StdioFds&) = delete;
    StdioFds& operator=(const StdioFds&) = delete;
    ~StdioFds();
};

// daemon 設定的 exec_template：回 "" 或原因（起不來，退出碼 2）；compact＝一行的 json（.aos/entry/template.json 的內容）
std::string exec_template_problem(const std::string& text, std::string& compact);
// 舊名（12-01 改名、搬家以前的位置）：只留這一版，之後拿掉（README「舊名 .aos/interfaces 與 .aos/exec」）。
// OLD_DECL＝指到 decl 的 symlink（daemon.cpp 擺）；OLD_EXEC＝入口的另一個節點，內容跟 .aos/kernel/exec 同一份（entry.cpp 擺）
inline const char* const OLD_DECL = ".aos/interfaces";
inline const char* const OLD_EXEC = ".aos/exec";

// mount 之前：.aos/kernel/、.aos/kernel/exec 與舊名 .aos/exec（讀得到 o.entry_path 才擺）、.aos/decl/aos/description、
// .aos/entry/（可以 bind socket 的夾）、.aos/entry/template.json（有範本才擺）。要在 .aos/decl/aos 擺好之後叫
void entry_nodes(aos::procfs::Fs& fs, const Options& o);
// procs/<名>/ 的 .aos/kernel/、.aos/kernel/exec 與舊名 .aos/exec、.aos/decl/aos/description（.aos/decl/aos 要先在）
void entry_proc_nodes(aos::procfs::Fs& fs, const std::string& dir);
// 掛好、站進目錄之後：在 sock（相對路徑，例 .aos/entry/stdio）bind、起收 fd 的線。cgfd：cgroup 夾（-1＝沒有）
void entry_listen(const std::string& sock, int cgfd);
// start 的設定寫了 "stdio": token：拿走那一組（用過就沒了）。回 "" 或 "StdioUnknown …"
std::string entry_take(const std::string& token, std::shared_ptr<StdioFds>& out);
// 審查 L5（11-30【擬】）：start 起得來之後，交 fd 的那條連線由收 fd 的線看著；連線一斷（入口結束、被 SIGKILL）就叫 on_drop 一次
// （在那條線上、不拿任何鎖叫）。conn 從此歸那條線關
void entry_watch(int conn, std::function<void()> on_drop);

inline const char* const ROOT_DESCRIPTION =
    "aos-daemon: a daemon's directory (status, ctl, events, procs/). Entry: .aos/kernel/exec CMD [ARGS...] starts CMD as a "
    "top-level proc of this daemon, in the foreground: CMD gets the caller's stdin, stdout and stderr (terminals, sockets "
    "and /dev/null are handed to the daemon over .aos/entry/stdio; for regular files and pipes the daemon makes a pipe "
    "and the entry copies between it and the caller's fd), the entry waits for it and exits with its code (128+N when killed by signal N, or when the entry gets signal N while it still copies CMD's output; "
    "125 = nothing was started, the reason on stderr), then forgets it (forget -k). SIGINT, SIGTERM, SIGHUP, SIGQUIT "
    "are passed on (ctl kill). The proc's config is the daemon's exec_template (daemon config; served as "
    ".aos/entry/template.json) or the file named by AOS_EXEC_CONFIG, plus name, argv and stdio. CMD is an absolute "
    "path inside the proc's ns, or a bare name looked up in /usr/local/bin:/usr/bin:/bin where the entry runs. The "
    "entry runs as the caller and only writes the ctl next to it: whoever cannot write ctl cannot use it. The old names "
    ".aos/exec (the same entry) and .aos/interfaces (a symlink to .aos/decl) are kept for this version only.\n";
inline const char* const PROC_DESCRIPTION =
    "aos-daemon: one proc of the daemon (procs/<name>/). Entry: .aos/kernel/exec CMD [ARGS...] starts CMD inside this proc "
    "(ctl start -in <name>): it takes this proc's ns, cgroup, network and seccomp, and its uid. Foreground, the "
    "caller's stdin, stdout and stderr, exit code as for the daemon's own entry (125 = nothing was started). "
    "AOS_EXEC_CONFIG, when set, names a file with the other keys of the config. The old names .aos/exec and "
    ".aos/interfaces are kept for this version only.\n";

}  // namespace d2
