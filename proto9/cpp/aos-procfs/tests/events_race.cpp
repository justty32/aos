// events_race.cpp：events_race.py 用的小伺服器——照 aos-daemon 的樣子，兩條擁有者的線同時動：
// A 一直在 procs/ 底下加夾、拿掉整棵（daemon 的 forget：remove_tree 會送 FUSE_NOTIFY_INVAL_ENTRY），
// B 一直推事件（daemon 收屍推 exit）；B 推的時候拿著鎖 L，status 檔產生內容時也要 L（daemon 拿著 S.mu 推 kill、
// status 也要 S.mu）。每 0.2 秒印一行兩邊做了幾次；跑完 SECONDS 秒停兩條線、卸載、印 done、退 0。
// 卡住時（以前的庫：通知拿著事件流的鎖等 notify_gone、回答的線等事件流的鎖、那個 LOOKUP 永遠沒人回）兩個數字不再動。
// 用法：events-race MOUNTPOINT THREADS SECONDS
#include "aos/procfs.hpp"

#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <mutex>
#include <string>
#include <thread>
#include <unistd.h>

namespace pf = aos::procfs;

int main(int argc, char** argv) {
    if (argc != 4) {
        fprintf(stderr, "usage: events-race MOUNTPOINT THREADS SECONDS\n");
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
