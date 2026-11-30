// launch.cpp：【launch】開跑（說明見 launch.hpp）。cd 已經在 hop 做完（cwd＝入口檔所在的資料夾）。
//
// 可執行檔、argv 陣列都用 glibc 的 execvp：+x 但沒 #! 的檔 kernel 回 ENOEXEC，execvp 會改用
// `/bin/sh 那個檔 args...` 再跑（ideas § 22，使用者「乙」）。argv[0] 沒 '/' 時照 PATH 找（空的一段＝目前資料夾；
// 沒設 PATH＝/bin:/usr/bin；某段 EACCES 換下一段），可執行檔入口給的是絕對路徑、不找 PATH。
// argv 陣列：開跑前解指示詞（$env／$ref，$ref 從入口檔所在的資料夾算＝cwd），解完要全是字串（10-20 ideas D2、D8）；
// argv[0] 帶 / 又 exec 不了＝前面插 aos-exec（argv0，D3）。
// proto9: no inst sheets, so no run_inst branch.
#include "launch/launch.hpp"

#include "find/find.hpp"
#include "directive/directive.hpp"
#include "util/files.hpp"

#include <cerrno>
#include <cstring>

#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>

namespace aos::exec {

static std::vector<char*> c_argv(const std::vector<std::string>& argv) {
    std::vector<char*> out;
    for (const std::string& a : argv) {
        out.push_back(const_cast<char*>(a.c_str()));
    }
    out.push_back(nullptr);
    return out;
}

static Error launch_failed(const std::string& what, int err) {
    std::string msg = "cannot start: " + what + " (" + std::strerror(err) + ")";
    return Error{code::LaunchFailed, msg};
}

// execvp；成功不回來，失敗丟 LaunchFailed（印 shown，沒給＝prog）。
[[noreturn]] static void exec_vp(const std::string& prog, std::vector<char*>& cargv, const std::string& shown = "") {
    execvp(prog.c_str(), cargv.data());
    throw launch_failed(shown.empty() ? prog : shown, errno);
}

std::vector<std::string> argv0(const std::vector<std::string>& argv, const std::string& cwd) {
    if (argv.empty() || argv[0].find('/') == std::string::npos) {
        return argv;
    }
    std::string p = argv[0];
    if (!p.starts_with('/') && cwd != ".") {
        p = cwd + "/" + p;
    }
    // 能直接 exec＝一般檔、看內容是程式（is_program：+x 且 #!／ELF 或不是 JSON；11-10 /mnt/c 每個檔都 +x，+x 的 JSON 交 aos-exec）
    struct stat st;
    bool runnable = argv[0].find("#/") == std::string::npos && stat(p.c_str(), &st) == 0 && S_ISREG(st.st_mode)
                    && is_program(AT_FDCWD, p);
    if (runnable) {
        return argv;
    }
    std::vector<std::string> out{"aos-exec"};
    out.insert(out.end(), argv.begin(), argv.end());
    return out;
}

// argv 陣列解指示詞、驗全是字串。錯＝EntryBad（入口壞）。指示詞在六個 AOS_* 設好、.env 讀完之後解；$ref 從入口檔所在的資料夾算。
// 11-30 審過一輪後：$ref 從目前目錄（＝入口檔所在的資料夾）照相對路徑找，不接成絕對字串再走（審查 M1、M2）；
// 所以錯誤訊息裡的路徑是相對的，後面補一句從哪算（shown＝AOS_CD 那個照給的路徑）。
static std::vector<std::string> argv_of(const Json& doc, const aos::RefBase& dir, const std::string& shown) {
    Json v;
    try {
        v = aos::resolve(doc, dir);
    } catch (const Error& e) {
        throw Error{code::EntryBad, "bad entry: cannot resolve directives in argv array: " + e.msg + " (relative paths count from " + shown + ")"};
    }
    std::vector<std::string> out;
    for (const Json& a : v) {
        if (!a.is_string()) {
            throw Error{code::EntryBad, "bad entry: resolved argv array must be all strings: " + aos::dumps(v)};
        }
        out.push_back(a.get<std::string>());
    }
    return out;
}

int launch(const Found& found, const std::vector<std::string>& args) {
    // hop 已經 fchdir 到 found.dir：入口就是目前目錄裡的 found.name。argv[0] 一律 "./名字"（ELF 看到的，跟以前一樣）。
    // exec 的路徑（#! 與沒 #! 的腳本拿到的 $0、/proc/<pid>/cmdline 裡那一格）：照給的絕對路徑（found.file，就是 AOS_CF 那個），
    // 只要它現在從這裡走得到、而且跟從資料夾 fd 找到的是同一個檔（st_dev＋st_ino）——一般情形跟 eed3eecd5 之前一樣是絕對路徑。
    // 走不到或是別的檔（經自己的 /proc/self/cwd、呼叫者站在別的 mount namespace 裡給相對的 XXX 這類，審查 M1、M2）才退回 "./名字"
    // （第二輪審查 M-new，11-30）。
    std::vector<std::string> argv;
    std::string here = "./" + found.name;
    if (found.kind == Kind::Executable) {
        std::string prog = here;
        struct stat by_name;
        struct stat by_fd;
        if (found.file.starts_with('/') && stat(found.file.c_str(), &by_name) == 0
            && fstatat(found.dir.fd, found.name.c_str(), &by_fd, 0) == 0 && by_name.st_dev == by_fd.st_dev
            && by_name.st_ino == by_fd.st_ino) {
            prog = found.file;
        }
        argv.push_back(here);
        argv.insert(argv.end(), args.begin(), args.end());
        std::vector<char*> cargv = c_argv(argv);
        exec_vp(prog, cargv, found.file);
    }
    argv = argv_of(found.doc, aos::RefBase{".", found.name}, found.dir.shown.str());
    argv.insert(argv.end(), args.begin(), args.end());
    argv = argv0(argv, ".");
    std::vector<char*> cargv = c_argv(argv);
    exec_vp(argv[0], cargv);
}

}  // namespace aos::exec
