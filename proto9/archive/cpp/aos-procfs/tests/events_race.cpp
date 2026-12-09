// events_race.cpp：events_race.py 用的小伺服器——照 aos-daemon 的樣子，兩條擁有者的線同時動：
// A 一直在 procs/ 底下加夾、拿掉整棵（daemon 的 forget：remove_tree 會送 FUSE_NOTIFY_INVAL_ENTRY），
// B 一直推事件（daemon 收屍推 exit）；B 推的時候拿著鎖 L，status 檔產生內容時也要 L（daemon 拿著 S.mu 推 kill、
// status 也要 S.mu）。每 0.2 秒印一行兩邊做了幾次；跑完 SECONDS 秒停兩條線、卸載、印 done、退 0。
// 卡住時（以前的庫：通知拿著事件流的鎖等 notify_gone、回答的線等事件流的鎖、那個 LOOKUP 永遠沒人回）兩個數字不再動。
// slots（11-29 晚第 2 輪審查 N-1、N-2）：一個 fd 16 條線一起讀、別人的 fd 還能不能等；卸載時開著 3 個、再掛上能不能開、
// 讀（不是 EOF）、開滿 16 個；擁有者 end() 過的再掛上照樣 EOF。每項印一行「名字 值」，events_race.py 對。
// 用法：events-race MOUNTPOINT THREADS SECONDS ｜ events-race MOUNTPOINT slots
#include "aos/procfs.hpp"

#include <atomic>
#include <cerrno>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <mutex>
#include <string>
#include <thread>
#include <unistd.h>
#include <vector>

namespace pf = aos::procfs;

namespace {

// 讀一次，回 "data:<內容>"、"eof" 或 errno 的名字
std::string read_once(int fd) {
    char b[256];
    ssize_t n = read(fd, b, sizeof b);
    if (n > 0) return "data:" + std::string(b, static_cast<size_t>(n) - (b[n - 1] == '\n'));
    if (n == 0) return "eof";
    return errno == EBUSY ? "EBUSY" : errno == EAGAIN ? "EAGAIN" : strerror(errno);
}

int slots(const char* mnt) {
    pf::Options opt;
    opt.fsname = "evslots";
    opt.threads = 2;
    pf::Fs fs(opt);
    pf::Events& ev = fs.add_events("events", {});
    fs.mount(mnt);
    std::string p = std::string(mnt) + "/events";
    auto say = [](const char* k, const std::string& v) {
        printf("%s %s\n", k, v.c_str());
        fflush(stdout);
    };
    // N-1：一個 fd、16 條線一起讀
    int fd = open(p.c_str(), O_RDONLY);
    std::atomic<int> busy{0}, got{0};
    std::vector<std::thread> th;
    for (int i = 0; i < 16; ++i)
        th.emplace_back([&] {
            std::string r = read_once(fd);
            if (r == "EBUSY") ++busy;
            else if (r.rfind("data:", 0) == 0) ++got;
        });
    usleep(300000);
    say("same_fd_busy", std::to_string(busy.load()));
    say("same_fd_waiting", std::to_string(ev.stats().waiting));
    int fd2 = open(p.c_str(), O_RDONLY);
    std::string r2;
    std::thread t2([&] { r2 = read_once(fd2); });
    usleep(300000);
    say("other_fd_waiting", std::to_string(ev.stats().waiting));
    for (int i = 0; i < 16; ++i) ev.push("a" + std::to_string(i));
    t2.join();
    for (auto& t : th) t.join();
    say("other_fd_read", r2);
    say("same_fd_got", std::to_string(got.load()));
    close(fd);
    close(fd2);
    // N-2：卸載時開著 3 個，再掛上
    std::vector<int> fds;
    for (int i = 0; i < 3; ++i) fds.push_back(open(p.c_str(), O_RDONLY));
    usleep(100000);
    fs.unmount();
    say("after_unmount_readers", std::to_string(ev.stats().readers));
    for (int f : fds) close(f);
    fs.mount(mnt);
    int f3 = open(p.c_str(), O_RDONLY | O_NONBLOCK);
    say("remount_open", f3 >= 0 ? "ok" : strerror(errno));
    say("remount_read_empty", f3 >= 0 ? read_once(f3) : "-");
    ev.push("again");
    std::string r3 = f3 >= 0 ? read_once(f3) : "-";
    say("remount_read", r3.size() > 5 && r3.compare(r3.size() - 5, 5, "again") == 0 ? "again" : r3);
    if (f3 >= 0) close(f3);
    std::vector<int> many;
    for (int i = 0; i < 16; ++i) {
        int f = open(p.c_str(), O_RDONLY);
        if (f < 0) break;
        many.push_back(f);
    }
    say("remount_opened", std::to_string(many.size()));
    for (int f : many) close(f);
    // 擁有者 end() 過：再掛上照樣結束
    ev.end();
    fs.unmount();
    fs.mount(mnt);
    int f4 = open(p.c_str(), O_RDONLY);
    say("ended_remount_read", f4 >= 0 ? read_once(f4) : strerror(errno));
    if (f4 >= 0) close(f4);
    fs.unmount();
    say("done", "0");
    return 0;
}

}  // namespace

int main(int argc, char** argv) {
    if (argc == 3 && std::string(argv[2]) == "slots") return slots(argv[1]);
    if (argc != 4) {
        fprintf(stderr, "usage: events-race MOUNTPOINT THREADS SECONDS | events-race MOUNTPOINT slots\n");
        return 2;
    }
    pf::Options opt;
    opt.fsname = "evrace";
    opt.threads = atoi(argv[2]);
    double secs = atof(argv[3]);
    pf::Fs fs(opt);
    pf::Events& ev = fs.add_events("events", {});
    std::mutex L;
    std::atomic<unsigned long> a{0}, b{0}, st{0};
    fs.add_text("status", [&] {
        std::lock_guard<std::mutex> g(L);
        ++st;
        return std::string("pushes: ") + std::to_string(b.load()) + "\n";
    });
    fs.add_dir("procs");
    fs.mount(argv[1]);
    printf("mounted\n");
    fflush(stdout);
    std::atomic<bool> stop{false};
    std::thread A([&] {
        for (unsigned long i = 0; !stop; ++i) {
            std::string d = "procs/p" + std::to_string(i % 8);
            try {
                fs.add_dir(d);
            } catch (...) {
            }
            fs.remove_tree(d);
            ++a;
            usleep(200);
        }
    });
    std::thread B([&] {
        while (!stop) {
            {
                std::lock_guard<std::mutex> g(L);
                ev.push("exit x pid 1 code 0");
            }
            ++b;
            usleep(200);
        }
    });
    auto t0 = std::chrono::steady_clock::now();
    for (;;) {
        usleep(200000);
        double t = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
        printf("t=%.1f rmtree=%lu push=%lu status=%lu\n", t, a.load(), b.load(), st.load());
        fflush(stdout);
        if (t >= secs) break;
    }
    stop = true;
    A.join();
    B.join();
    fs.unmount();
    printf("done rmtree=%lu push=%lu status=%lu\n", a.load(), b.load(), st.load());
    fflush(stdout);
    return 0;
}
