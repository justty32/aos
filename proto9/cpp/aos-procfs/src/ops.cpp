// ops.cpp：回答的線上一般節點的幾個較長的操作——MKNOD／UNLINK（只給 socket）、OPEN／READ／WRITE、OPENDIR／READDIR，
// 與 POLL（事件流照它自己的、其他的檔一律可讀可寫）和送 poll 通知。
#include "internal.hpp"

#include <cerrno>
#include <fcntl.h>
#include <poll.h>
#include <sys/stat.h>
#include <sys/uio.h>
#include <unistd.h>

namespace aos::procfs {

void Fs::Impl::op_mknod(const Req& r, Lock& lk, uint64_t nid, Node& node) {
    fuse_mknod_in mi;
    r.in(mi);
    std::string name = r.name_at(sizeof mi);
    if (node.kind != Kind::Dir || !node.sockets || (mi.mode & S_IFMT) != S_IFSOCK || name.empty()) {
        lk.unlock();
        reply(r.h.unique, EPERM);
        return;
    }
    if (kid(node, name)) {
        lk.unlock();
        reply(r.h.unique, EEXIST);
        return;
    }
    Node s;
    s.kind = Kind::Sock;
    s.mode = mi.mode & ~mi.umask & 07777;
    s.parent = nid;
    s.name = name;
    uint64_t sid = next_nid++;
    nodes[sid] = std::move(s);
    nodes.at(nid).kids.push_back(sid);
    fuse_entry_out e = entry_of(sid, nodes.at(sid));
    lk.unlock();
    reply(r.h.unique, 0, &e, sizeof e);
}

void Fs::Impl::op_unlink(const Req& r, Lock& lk, Node& node) {
    // 只有 bind 出來的 socket 可以被 rm；其餘的節點歸程式管
    uint64_t c = kid(node, r.name_at(0));
    if (c && nodes.at(c).kind == Kind::Sock) {
        std::erase(node.kids, c);
        nodes.erase(c);
        lk.unlock();
        reply(r.h.unique, 0);
        return;
    }
    bool dir = node.kind == Kind::Dir;
    lk.unlock();
    reply(r.h.unique, dir ? EPERM : ENOTDIR);
}

void Fs::Impl::op_open(const Req& r, Lock& lk, Node& node) {
    fuse_open_in oi;
    r.in(oi);
    fuse_open_out o{};
    Kind k = node.kind;
    if (k == Kind::Text && (oi.flags & O_ACCMODE) == O_RDONLY) {
        Producer p = node.produce;
        lk.unlock();
        // 開檔那一刻產生一份，整次讀都讀這份（跟 /proc/<PID>/status 一樣），不在拿著表鎖時叫使用者的回呼
        std::shared_ptr<const std::string> snap;
        try {
            snap = std::make_shared<const std::string>(p ? p() : std::string());
        } catch (...) {
            reply(r.h.unique, EIO);   // 使用者的回呼丟例外不該弄死回答的線
            return;
        }
        lk.lock();
        o.fh = next_fh++;
        fhs[o.fh] = std::move(snap);
        lk.unlock();
        o.open_flags = FOPEN_DIRECT_IO;
        reply(r.h.unique, 0, &o, sizeof o);
        return;
    }
    if (k == Kind::Json) {
        o.fh = next_fh++;
        fhs[o.fh] = node.data;
        lk.unlock();
        o.open_flags = FOPEN_KEEP_CACHE;
        reply(r.h.unique, 0, &o, sizeof o);
        return;
    }
    if (k == Kind::Events && (oi.flags & O_ACCMODE) == O_RDONLY) {
        uint64_t fh = next_fh++;
        int err = node.ev->open(fh);   // 拿著 mu 拿事件流的鎖（反過來從不）
        if (!err) evfh[fh] = node.ev;
        lk.unlock();
        if (err) {
            reply(r.h.unique, err);   // 開著的人到上限：EBUSY
            return;
        }
        o.fh = fh;
        // 沒有檔案位置（STREAM）：同一個 fd 幾條線一起讀也不在核心的位置鎖上排隊；直接到這裡、不走頁快取
        o.open_flags = FOPEN_DIRECT_IO | FOPEN_STREAM | FOPEN_NONSEEKABLE;
        reply(r.h.unique, 0, &o, sizeof o);
        return;
    }
    if (k == Kind::Ctl) {
        Ctl* c = node.ctl;
        lk.unlock();
        // 開檔也擋：殼裡的錯誤字才是「ctl: Device or resource busy」；真正上鎖在 WRITE
        if (!c->impl()->open_ok()) {
            reply(r.h.unique, EBUSY);
            return;
        }
        // O_APPEND（`>>`）不給開：附加寫的位置是核心記的大小，每寫一次核心就把它記大（寫過了檔尾），
        // 下一次的位置跟「被切開的後段」分不出來（見 op_write）；與其有時成有時拒，不如一律拒
        if (oi.flags & O_APPEND) {
            reply(r.h.unique, EINVAL);
            return;
        }
        lk.lock();
        o.fh = next_fh++;   // 自己的 fh：切開過的那個開著的檔記在 ctl_split，RELEASE 時丟（release_fh）
        lk.unlock();
        // 串流（沒有檔案位置）：每次 write() 都從位置 0 寫起，核心把一次 write() 切成幾次 WRITE 時
        // 後段的位置是前面幾段的長度，op_write 認得出來、拒；pwrite 由核心當場回 ESPIPE
        o.open_flags = FOPEN_DIRECT_IO | FOPEN_STREAM | FOPEN_NONSEEKABLE;
        // 做完才回的寫入會在核心裡拿著這個檔的鎖等；先開好檔的第二個人要能當場拿到 EBUSY，不是排在鎖後面
        //（核心只在「不寫過檔尾」時給並行寫，所以這種 ctl 的大小報得很大，見 WAIT_CTL_SIZE）
        if (c->impl()->wait_done) o.open_flags |= FOPEN_PARALLEL_DIRECT_WRITES;
        reply(r.h.unique, 0, &o, sizeof o);
        return;
    }
    lk.unlock();
    reply(r.h.unique, EACCES);
}

void Fs::Impl::op_read(const Req& r, Lock& lk) {
    if (ev_read(r, lk)) return;   // 事件流：有東西就回，沒有就留著
    fuse_read_in ri;
    r.in(ri);
    auto f = fhs.find(ri.fh);
    std::shared_ptr<const std::string> d = f == fhs.end() ? nullptr : f->second;
    lk.unlock();
    if (!d) {
        reply(r.h.unique, EBADF);
        return;
    }
    size_t off = ri.offset < d->size() ? static_cast<size_t>(ri.offset) : d->size();
    size_t n = std::min<size_t>(ri.size, d->size() - off);
    reply(r.h.unique, 0, d->data() + off, n);
}

void Fs::Impl::op_write(const Req& r, Lock& lk, Node& node) {
    fuse_write_in wi;
    r.in(wi);
    if (node.kind != Kind::Ctl) {
        lk.unlock();
        reply(r.h.unique, EACCES);
        return;
    }
    Ctl* c = node.ctl;
    // 一次 write() 不能變成兩道指令。ctl 開成串流，write() 的第一段位置一定是 0（附加寫是核心記的大小，第一次是報的大小）；
    // 核心切開時（例：writev 的緩衝多過 max_pages、每個至少佔一頁）後段的位置是前面的長度 → 拒，
    // 這個開著的檔之後也一律拒：照短寫把剩下的重送的人，送來的是新的 write()、位置 0，分不出來
    std::string refuse;
    if (ctl_split.count(wi.fh)) {
        refuse = "WriteSplit an earlier write on this open file was refused as a piece; open ctl again";
    } else if (ctl_stream && wi.offset != 0 && wi.offset != (c->impl()->wait_done ? WAIT_CTL_SIZE : 0)) {
        ctl_split.insert(wi.fh);
        // 也會是：RWF_APPEND／fcntl 加的 O_APPEND（第一次之後核心記的大小變了）、aio／io_uring 給了位置——一樣拒，寧可拒
        refuse = "WriteSplit write at offset " + std::to_string(wi.offset) +
                 ", not at the start: the rest of one write() the kernel cut in pieces (too many buffers in one writev?) "
                 "or an append; refused, and so is every later write on this open file (a first piece, if any, was taken "
                 "as a command); write the line from one buffer with plain write()";
    }
    lk.unlock();
    size_t off = sizeof wi;
    size_t n = off < r.blen ? std::min<size_t>(wi.size, r.blen - off) : 0;
    int err = c->impl()->write(std::string_view(r.body + off, n), r.h.unique, wi.size, ctl_limit, refuse);
    if (err == Ctl::Impl::HELD) return;   // 做完才回：做事的線做完時回
    if (err) {
        reply(r.h.unique, err);
        return;
    }
    fuse_write_out o{};
    o.size = wi.size;
    reply(r.h.unique, 0, &o, sizeof o);
}

void Fs::Impl::op_opendir(const Req& r, Lock& lk, uint64_t nid, Node& node) {
    if (node.kind != Kind::Dir && node.kind != Kind::MailDir) {
        lk.unlock();
        reply(r.h.unique, ENOTDIR);
        return;
    }
    if (node.mb) node.mb->sweep(wall_now());   // ls tmp/ 時順手丟掉過期的
    // 開夾那刻拍一張名單：procs/ 的連結、信箱的信隨時會變，分段讀才不會漏或重複
    auto list = std::make_shared<std::vector<DirEnt>>();
    list->push_back({".", nid, S_IFDIR >> 12});
    list->push_back({"..", node.parent, S_IFDIR >> 12});
    for (uint64_t c : node.kids) {
        const Node& k = nodes.at(c);
        uint32_t t = k.kind == Kind::Dir || k.kind == Kind::MailDir ? S_IFDIR : k.kind == Kind::Link ? S_IFLNK
                     : k.kind == Kind::Sock ? S_IFSOCK : S_IFREG;
        list->push_back({k.name, c, t >> 12});
    }
    fuse_open_out o{};
    o.fh = next_fh++;
    dirs[o.fh] = std::move(list);
    lk.unlock();
    reply(r.h.unique, 0, &o, sizeof o);
}

void Fs::Impl::op_readdir(const Req& r, Lock& lk) {
    fuse_read_in ri;
    r.in(ri);
    auto d = dirs.find(ri.fh);
    auto list = d == dirs.end() ? nullptr : d->second;
    lk.unlock();
    if (!list) {
        reply(r.h.unique, EBADF);
        return;
    }
    std::string out;
    for (size_t i = ri.offset; i < list->size(); ++i) {
        const DirEnt& e = (*list)[i];
        size_t rec = FUSE_DIRENT_ALIGN(FUSE_NAME_OFFSET + e.name.size());
        if (out.size() + rec > ri.size) break;
        fuse_dirent de{};
        de.ino = e.nid;
        de.off = i + 1;   // 下一次從第幾項讀
        de.namelen = static_cast<uint32_t>(e.name.size());
        de.type = e.type;
        size_t start = out.size();
        out.resize(start + rec, '\0');
        std::memcpy(&out[start], &de, FUSE_NAME_OFFSET);
        std::memcpy(&out[start + FUSE_NAME_OFFSET], e.name.data(), e.name.size());
    }
    reply(r.h.unique, 0, out.data(), out.size());
}

void Fs::Impl::op_poll(const Req& r) {
    fuse_poll_in pi;
    r.in(pi);
    Events::Impl* ev = nullptr;
    {
        std::lock_guard<std::mutex> g(mu);
        auto e = evfh.find(pi.fh);
        if (e != evfh.end()) ev = e->second;
    }
    fuse_poll_out o{};
    // 其他的檔：跟核心不支援 poll 時一樣，一律可讀可寫（內容都在記憶體裡，讀寫不會等；做完才回的 ctl 例外，照舊）
    o.revents = ev ? ev->poll(pi.fh, pi.kh) : (POLLIN | POLLOUT | POLLRDNORM | POLLWRNORM);
    reply(r.h.unique, 0, &o, sizeof o);
}

void Fs::Impl::notify_poll(uint64_t kh) {
    // pmu、不是 nmu：notify_gone 可能在核心裡等（見 internal.hpp），poll 的通知不排在它後面。FUSE_NOTIFY_POLL
    // 在核心裡只叫醒等的人、不等任何東西
    std::lock_guard<std::mutex> g(pmu);
    if (fd < 0) return;
    fuse_notify_poll_wakeup_out o{};
    o.kh = kh;
    fuse_out_header h{};
    h.len = static_cast<uint32_t>(sizeof h + sizeof o);
    h.error = FUSE_NOTIFY_POLL;
    h.unique = 0;
    iovec iov[2] = {{&h, sizeof h}, {&o, sizeof o}};
    while (writev(fd, iov, 2) < 0 && errno == EINTR) {}   // ENOENT＝核心已經不在等這個 kh，不管
}

}  // namespace aos::procfs
