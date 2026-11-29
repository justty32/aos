// answer.cpp：回答的線——讀 /dev/fuse 一次一個請求、照 linux/fuse.h 分派與回覆；只碰記憶體，不碰任何檔案系統路徑。
#include "internal.hpp"

#include <cerrno>
#include <fcntl.h>
#include <sys/stat.h>
#include <sys/uio.h>
#include <unistd.h>

namespace aos::procfs {

namespace {

// 比指令檔一次寫入的上限（Ctl::MAX_LINE，128 KiB）大一頁：剛好 128 KiB 的寫入一次到，再大的第一段就超過上限、整次拒
constexpr uint32_t MAX_WRITE = Ctl::MAX_LINE + 4096;
// 核心要求讀的緩衝至少放得下 header＋write_in＋max_write
constexpr size_t BUF_SIZE = MAX_WRITE + 64 * 1024;

uint32_t type_bits(Kind k) {
    switch (k) {
    case Kind::Dir:
    case Kind::MailDir: return S_IFDIR;
    case Kind::Link: return S_IFLNK;
    case Kind::Sock: return S_IFSOCK;
    default: return S_IFREG;
    }
}

// 隨時會變的節點：名字與屬性都不快取（symlink、socket、信箱裡的一切）
bool volatile_node(const Node& n) { return n.kind == Kind::Link || n.kind == Kind::Sock || n.mb; }

}  // namespace

void Fs::Impl::reply(uint64_t unique, int err, const void* data, size_t len) {
    fuse_out_header h{};
    h.len = static_cast<uint32_t>(sizeof h + (err ? 0 : len));
    h.error = -err;
    h.unique = unique;
    iovec iov[2] = {{&h, sizeof h}, {const_cast<void*>(data), err ? 0 : len}};
    // ENOENT＝那個請求已被中斷（INTERRUPT），照協議忽略
    while (writev(fd, iov, (err || !len) ? 1 : 2) < 0 && errno == EINTR) {}
}

void Fs::Impl::loop() {
    mark_answer_thread();
    std::vector<char> buf(BUF_SIZE);
    for (;;) {
        ssize_t n = read(fd, buf.data(), buf.size());
        if (n < 0) {
            if (errno == EINTR || errno == EAGAIN || errno == ENOENT) continue;
            break;   // ENODEV＝被卸或被 abort；其他錯也沒辦法再答
        }
        if (n < static_cast<ssize_t>(sizeof(fuse_in_header))) continue;
        dispatch(buf.data(), static_cast<size_t>(n));
    }
    bool last;
    {
        std::lock_guard<std::mutex> g(tmu);
        last = --live_threads == 0;
    }
    tcv.notify_all();
    if (last && opt.on_gone) opt.on_gone();
}

void Fs::Impl::fill_attr(uint64_t nid, const Node& n, fuse_attr& a) const {
    std::memset(&a, 0, sizeof a);
    a.ino = nid;
    a.mode = type_bits(n.kind) | n.mode;
    a.nlink = (n.kind == Kind::Dir || n.kind == Kind::MailDir) ? 2 : 1;
    a.uid = uid;
    a.gid = gid;
    a.blksize = 4096;
    a.atime = a.mtime = a.ctime = static_cast<uint64_t>(t0);
    if (n.mb && n.mtime > 0) {
        a.atime = a.mtime = a.ctime = static_cast<uint64_t>(n.mtime);
        a.atimensec = a.mtimensec = a.ctimensec = static_cast<uint32_t>((n.mtime - static_cast<double>(a.mtime)) * 1e9);
    }
    // 純文字檔報 0、靠 direct_io 讀；報真長度就得每次 stat 都產生一次，而且 stat 與讀之間會對不上
    if (n.kind == Kind::Json || n.kind == Kind::Link) a.size = n.data->size();
    if (n.kind == Kind::MailFile) a.size = n.body->size();
    if (n.kind == Kind::Ctl && n.ctl->impl()->wait_done) a.size = WAIT_CTL_SIZE;
    a.blocks = (a.size + 511) / 512;
}

fuse_entry_out Fs::Impl::entry_of(uint64_t nid, const Node& n) const {
    fuse_entry_out e{};
    e.nodeid = nid;
    // kid 死了、信被拿走之後才不會還看到舊的一秒
    bool vol = volatile_node(n);
    e.entry_valid = vol ? 0 : 1;
    e.attr_valid = vol ? 0 : 1;
    fill_attr(nid, n, e.attr);
    return e;
}

uint64_t Fs::Impl::kid(const Node& dir, const std::string& name) const {
    if (dir.kind != Kind::Dir && dir.kind != Kind::MailDir) return 0;
    for (uint64_t c : dir.kids)
        if (nodes.at(c).name == name) return c;
    return 0;
}

bool Fs::Impl::gone_op(const Req& r, Lock& lk) {
    switch (r.h.opcode) {
    case FUSE_READ:
    case FUSE_READDIR: {
        // 開檔那刻拍的那份、開夾那刻拍的名單都還在：照舊讀完（信箱的檔不走 fh，找不到就照舊 ENOENT）
        fuse_read_in ri;
        r.in(ri);
        bool have = r.h.opcode == FUSE_READ ? fhs.count(ri.fh) + evfh.count(ri.fh) != 0 : dirs.count(ri.fh) != 0;
        if (!have) return false;
        if (r.h.opcode == FUSE_READ) op_read(r, lk);
        else op_readdir(r, lk);
        return true;
    }
    case FUSE_RELEASE:
    case FUSE_RELEASEDIR: {
        fuse_release_in ri;
        r.in(ri);
        if (r.h.opcode == FUSE_RELEASE) release_fh(ri.fh);
        else dirs.erase(ri.fh);
        lk.unlock();
        reply(r.h.unique, 0);
        return true;
    }
    case FUSE_FLUSH:
        lk.unlock();
        reply(r.h.unique, 0);   // close() 不因為節點已經拿掉而失敗
        return true;
    default:
        return false;
    }
}

void Fs::Impl::dispatch(const char* buf, size_t len) {
    Req r;
    std::memcpy(&r.h, buf, sizeof r.h);
    if (r.h.len > len) r.h.len = static_cast<uint32_t>(len);
    r.body = buf + sizeof r.h;
    r.blen = r.h.len - sizeof r.h;
    const fuse_in_header& h = r.h;

    switch (h.opcode) {
    case FUSE_INIT: {
        fuse_init_in ii;
        r.in(ii);
        fuse_init_out o{};
        o.major = FUSE_KERNEL_VERSION;
        o.minor = std::min<uint32_t>(ii.minor, FUSE_KERNEL_MINOR_VERSION);
        if (ii.major != FUSE_KERNEL_VERSION) {
            // 核心比我們新的大版號：照協議回我們的版號，它會重送
            reply(h.unique, 0, &o, FUSE_COMPAT_INIT_OUT_SIZE);
            return;
        }
        o.max_readahead = ii.max_readahead;
        o.flags = 0;   // 不談選用功能（除了下面的 MAX_PAGES）：O_TRUNC 改走 SETATTR、沒有 writeback cache
        // 一次請求最多幾頁：預設 32 頁，緩衝不對齊頁時 128 KiB 的寫入會被切成兩次；談 FUSE_MAX_PAGES（4.20 起）到 max_write 加一頁。
        // 沒談到（舊核心、opt.max_pages=false）ctl 一次寫入降成 31 頁：單一緩衝最多佔 32 頁、一次到，更大的第一段就超過、整次拒
        long pg = sysconf(_SC_PAGESIZE) > 0 ? sysconf(_SC_PAGESIZE) : 4096;
        bool mp = (ii.flags & FUSE_MAX_PAGES) && opt.max_pages;
        if (mp) o.flags |= FUSE_MAX_PAGES;
        if (mp) o.max_pages = static_cast<uint16_t>((MAX_WRITE + pg - 1) / pg + 1);
        ctl_limit = mp ? Ctl::MAX_LINE : std::min<size_t>(Ctl::MAX_LINE, static_cast<size_t>(31 * pg));
        // 7.31 起的核心一定認得 FOPEN_STREAM（Linux 5.2 加的）：ctl 開成串流，write() 被切開的後段位置大於 0，認得出來（op_write）；
        // 更舊的不認得，同一個 fd 的第二次寫本來就從後面的位置寫，不能這樣分
        ctl_stream = o.minor >= 31;
        o.max_background = 16;
        o.congestion_threshold = 12;
        o.max_write = MAX_WRITE;
        o.time_gran = 1;
        reply(h.unique, 0, &o, o.minor < 23 ? FUSE_COMPAT_22_INIT_OUT_SIZE : sizeof o);
        return;
    }
    case FUSE_FORGET:
    case FUSE_BATCH_FORGET:
        return;   // 協議規定這兩種不回；nodeid 不回收，所以不必記 lookup 次數
    case FUSE_INTERRUPT: {
        // 沒有「做完才回」的 ctl、也沒有事件流：照舊不理（其他請求都當場回完）
        if (!any_wait) return;
        fuse_interrupt_in ii;
        r.in(ii);
        for (auto& c : ctls)
            if (c->impl()->interrupt(ii.unique)) return;   // 還留著的那次寫入：回了 EINTR
        for (auto& e : events)
            if (e->impl().interrupt(ii.unique)) return;   // 還留著的那次讀：回了 EINTR
        // 找不到：已經回了（核心會回 ENOENT、不再送），或那次 WRITE 還在別條回答的線上沒登記（核心會再送一次）
        reply(h.unique, EAGAIN);
        return;
    }
    case FUSE_DESTROY:
        reply(h.unique, 0);
        return;
    case FUSE_POLL:
        op_poll(r);   // 只看 fh（事件流會等；其他的一律可讀可寫）
        return;
    default:
        break;
    }

    Lock lk(mu);
    auto it = nodes.find(h.nodeid);
    if (it == nodes.end()) {
        if (gone_op(r, lk)) return;
        lk.unlock();
        reply(h.unique, ENOENT);
        return;
    }
    uint64_t nid = it->first;
    Node& node = it->second;
    if (node.mb && mail_op(r, lk, nid, node)) return;

    switch (h.opcode) {
    case FUSE_LOOKUP: {
        uint64_t c = kid(node, r.name_at(0));
        if (c) {
            fuse_entry_out e = entry_of(c, nodes.at(c));
            lk.unlock();
            reply(h.unique, 0, &e, sizeof e);
            return;
        }
        lk.unlock();
        reply(h.unique, ENOENT);
        return;
    }
    case FUSE_GETATTR:
    case FUSE_SETATTR: {
        // SETATTR：`echo x > ctl` 的 O_TRUNC 會變成 SETATTR size=0；回個屬性當成功，什麼都不動（鎖著時也一樣）
        fuse_attr_out o{};
        o.attr_valid = volatile_node(node) ? 0 : 1;
        fill_attr(nid, node, o.attr);
        lk.unlock();
        reply(h.unique, 0, &o, sizeof o);
        return;
    }
    case FUSE_READLINK: {
        if (node.kind != Kind::Link) break;
        auto target = node.data;
        lk.unlock();
        reply(h.unique, 0, target->data(), target->size());
        return;
    }
    case FUSE_MKNOD: return op_mknod(r, lk, nid, node);
    case FUSE_UNLINK: return op_unlink(r, lk, node);
    case FUSE_MKDIR:
    case FUSE_SYMLINK:
    case FUSE_LINK:
    case FUSE_RENAME:
    case FUSE_RENAME2:
    case FUSE_RMDIR:
    case FUSE_CREATE:
        lk.unlock();
        reply(h.unique, EPERM);
        return;
    case FUSE_OPEN: return op_open(r, lk, node);
    case FUSE_READ: return op_read(r, lk);
    case FUSE_WRITE: return op_write(r, lk, node);
    case FUSE_RELEASE: {
        fuse_release_in ri;
        r.in(ri);
        release_fh(ri.fh);
        lk.unlock();
        reply(h.unique, 0);
        return;
    }
    case FUSE_OPENDIR: return op_opendir(r, lk, nid, node);
    case FUSE_READDIR: return op_readdir(r, lk);
    case FUSE_RELEASEDIR: {
        fuse_release_in ri;
        r.in(ri);
        dirs.erase(ri.fh);
        lk.unlock();
        reply(h.unique, 0);
        return;
    }
    case FUSE_FLUSH:
    case FUSE_FSYNC:
    case FUSE_FSYNCDIR:
        // fsync 一律成功：內容都在記憶體裡，沒有東西可以再往下寫（信的寄件人照 Maildir 會 fsync）
        lk.unlock();
        reply(h.unique, 0);
        return;
    case FUSE_STATFS: {
        lk.unlock();
        fuse_statfs_out o{};
        o.st.bsize = o.st.frsize = 4096;
        o.st.namelen = 255;
        reply(h.unique, 0, &o, sizeof o);
        return;
    }
    default:
        // 其餘（ACCESS、GETXATTR、LISTXATTR…）回 ENOSYS，核心多半就記住不再問
        lk.unlock();
        reply(h.unique, ENOSYS);
        return;
    }
    lk.unlock();
    reply(h.unique, EACCES);
}

}  // namespace aos::procfs
