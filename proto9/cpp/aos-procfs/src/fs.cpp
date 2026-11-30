// fs.cpp：Fs 的節點表（加夾、加檔、加連結、拿掉單一節點或整棵）、叫核心丟快取的通知與掛上／卸下的流程。
#include "internal.hpp"

#include <cerrno>
#include <chrono>
#include <climits>
#include <cstring>
#include <stdexcept>
#include <sys/stat.h>
#include <sys/uio.h>
#include <unistd.h>

namespace aos::procfs {

Fs::Fs(Options opt) : impl_(std::make_unique<Impl>()) {
    impl_->opt = std::move(opt);
    if (impl_->opt.threads < 1) impl_->opt.threads = 1;
    impl_->uid = getuid();
    impl_->gid = getgid();
    impl_->t0 = static_cast<long long>(time(nullptr));
    Node root;
    root.kind = Kind::Dir;
    root.mode = impl_->opt.root_sockets ? 0755 : 0555;
    root.sockets = impl_->opt.root_sockets;
    impl_->nodes[1] = std::move(root);
}

Fs::~Fs() {
    try {
        unmount();
    } catch (...) {
    }
}

uint64_t Fs::Impl::lookup_path(const std::string& path, std::string* leaf, bool want_parent) const {
    std::vector<std::string> parts;
    size_t i = 0;
    while (i <= path.size()) {
        size_t j = path.find('/', i);
        if (j == std::string::npos) j = path.size();
        if (j > i) parts.push_back(path.substr(i, j - i));
        i = j + 1;
    }
    if (parts.empty()) throw std::runtime_error("empty path");
    size_t stop = want_parent ? parts.size() - 1 : parts.size();
    uint64_t cur = 1;
    for (size_t k = 0; k < stop; ++k) {
        const Node& n = nodes.at(cur);
        uint64_t next = 0;
        for (uint64_t c : n.kids)
            if (nodes.at(c).name == parts[k]) next = c;
        if (!next) return 0;
        cur = next;
    }
    if (leaf) *leaf = parts.back();
    return cur;
}

uint64_t Fs::Impl::add_node(const std::string& path, Node n) {
    std::lock_guard<std::mutex> g(mu);
    std::string leaf;
    uint64_t parent = lookup_path(path, &leaf, true);
    // 信箱的夾底下只放信箱自己的節點（add_mailbox 擺的 tmp/ new/ cur/）
    if (!parent || !(nodes.at(parent).kind == Kind::Dir || (nodes.at(parent).kind == Kind::MailDir && n.mb)))
        throw std::runtime_error("no parent dir for " + path);
    if (leaf == "." || leaf == "..") throw std::runtime_error("bad name " + path);
    for (uint64_t c : nodes.at(parent).kids)
        if (nodes.at(c).name == leaf) throw std::runtime_error("already exists: " + path);
    n.parent = parent;
    n.name = leaf;
    uint64_t nid = next_nid++;
    nodes[nid] = std::move(n);
    nodes.at(parent).kids.push_back(nid);
    return nid;
}

void Fs::add_dir(const std::string& path, bool sockets) {
    Node n;
    n.kind = Kind::Dir;
    // 能放 socket 的夾要有寫的權限，default_permissions 才放 bind 過去
    n.mode = sockets ? 0755 : 0555;
    n.sockets = sockets;
    impl_->add_node(path, std::move(n));
}

void Fs::add_text(const std::string& path, Producer produce) {
    Node n;
    n.kind = Kind::Text;
    n.mode = 0444;
    n.produce = std::move(produce);
    impl_->add_node(path, std::move(n));
}

void Fs::add_json(const std::string& path, std::string content) {
    Node n;
    n.kind = Kind::Json;
    n.mode = 0444;
    n.data = std::make_shared<const std::string>(std::move(content));
    impl_->add_node(path, std::move(n));
}

void Fs::add_file(const std::string& path, std::shared_ptr<const std::string> content, uint32_t mode) {
    if (mode != 0444 && mode != 0555) throw std::runtime_error("add_file mode must be 0444 or 0555: " + path);
    if (!content) throw std::runtime_error("add_file without content: " + path);
    Node n;
    n.kind = Kind::Json;   // 同一種節點：內容不變、報真長度、FOPEN_KEEP_CACHE
    n.mode = mode;
    n.data = std::move(content);
    impl_->add_node(path, std::move(n));
}

Ctl& Fs::add_ctl(const std::string& path, std::string prefix) {
    if (impl_->is_mounted) throw std::runtime_error("add_ctl after mount");
    auto ctl = std::make_unique<Ctl>(std::move(prefix));
    Node n;
    n.kind = Kind::Ctl;
    n.mode = 0200;
    n.ctl = ctl.get();
    impl_->add_node(path, std::move(n));
    impl_->ctls.push_back(std::move(ctl));
    return *impl_->ctls.back();
}

void Fs::add_symlink(const std::string& path, std::string target) {
    Node n;
    n.kind = Kind::Link;
    n.mode = 0777;
    n.data = std::make_shared<const std::string>(std::move(target));
    impl_->add_node(path, std::move(n));
}

bool Fs::remove(const std::string& path) {
    std::lock_guard<std::mutex> g(impl_->mu);
    uint64_t nid = impl_->lookup_path(path, nullptr, false);
    if (!nid || nid == 1) return false;
    Node& n = impl_->nodes.at(nid);
    if (n.kind != Kind::Link && n.kind != Kind::Sock) return false;
    auto& kids = impl_->nodes.at(n.parent).kids;
    std::erase(kids, nid);
    impl_->nodes.erase(nid);
    return true;
}

bool Fs::remove_tree(const std::string& path) {
    forbid_on_answer_thread("Fs::remove_tree");
    Impl& m = *impl_;
    std::vector<Node> dead;   // 拿到鎖外面才解構：Producer 抓著的東西是使用者的，拿著 mu 時不碰
    uint64_t parent;
    std::string name;
    {
        std::lock_guard<std::mutex> g(m.mu);
        uint64_t nid = m.lookup_path(path, nullptr, false);
        if (!nid || nid == 1) return false;
        std::vector<uint64_t> all{nid};
        for (size_t i = 0; i < all.size(); ++i) {
            const Node& n = m.nodes.at(all[i]);
            // ctl 有自己的做事的線、信箱有收信的那一邊，跟著 Fs 活到底，不給拿
            if (n.kind == Kind::Ctl || n.kind == Kind::Events || n.kind == Kind::MailDir || n.kind == Kind::MailFile || n.mb)
                return false;
            for (uint64_t k : n.kids) all.push_back(k);
        }
        const Node& top = m.nodes.at(nid);
        parent = top.parent;
        name = top.name;
        std::erase(m.nodes.at(parent).kids, nid);
        dead.reserve(all.size());
        for (uint64_t id : all) {
            auto it = m.nodes.find(id);
            dead.push_back(std::move(it->second));
            m.nodes.erase(it);
        }
    }
    // 節點編號不回收：核心手上舊的編號再來，只會拿到 ENOENT（開著的檔除外，見 gone_op），不會認錯人
    m.notify_gone(parent, name);
    return true;
}

void Fs::Impl::notify_gone(uint64_t parent_nid, const std::string& leaf) {
    // 這個 writev 可能在核心裡等到那夾還沒回的 LOOKUP 回了才回來：拿著 nmu 時別的通知都不用 nmu（poll 用 pmu）
    std::lock_guard<std::mutex> g(nmu);
    if (fd < 0) return;   // 沒掛、或 unmount 已經關掉
    fuse_notify_inval_entry_out o{};
    o.parent = parent_nid;
    o.namelen = static_cast<uint32_t>(leaf.size());
    fuse_out_header h{};
    h.len = static_cast<uint32_t>(sizeof h + sizeof o + leaf.size() + 1);
    h.error = FUSE_NOTIFY_INVAL_ENTRY;   // unique 0＋error 放通知的種類＝伺服器主動通知
    h.unique = 0;
    char nul = 0;
    iovec iov[4] = {{&h, sizeof h}, {&o, sizeof o}, {const_cast<char*>(leaf.data()), leaf.size()}, {&nul, 1}};
    // 失敗不管：ENOENT＝核心本來就沒快取這個名字（沒人走過），其他錯也只是少丟一份最多 1 秒的快取
    while (writev(fd, iov, 4) < 0 && errno == EINTR) {}
}

void Fs::mount(const std::string& mountpoint) {
    forbid_on_answer_thread("Fs::mount");
    Impl& m = *impl_;
    if (m.is_mounted) throw std::runtime_error("already mounted");
    struct stat st;
    if (stat(mountpoint.c_str(), &st) != 0) {
        if (mkdir(mountpoint.c_str(), 0700) != 0)
            throw std::runtime_error("mkdir " + mountpoint + ": " + std::strerror(errno));
        m.created_dir = true;
    }
    char buf[PATH_MAX];
    if (!realpath(mountpoint.c_str(), buf)) throw std::runtime_error("realpath " + mountpoint + ": " + std::strerror(errno));
    m.mnt = buf;
    std::string opts = "fsname=" + m.opt.fsname + ":" + std::to_string(getpid()) + ",subtype=aosproc,default_permissions";
    try {
        m.fd = fuse_mount(m.mnt, opts);
    } catch (...) {
        if (m.created_dir) rmdir(m.mnt.c_str());
        m.created_dir = false;
        throw;
    }
    m.is_mounted = true;
    for (auto& c : m.ctls) {
        // 做完才回的回覆由做事的線寫進 /dev/fuse；拿著 ctl 的鎖寫，unmount 先 detach 再關 fd
        c->impl()->answer = [&m](uint64_t unique, int err, uint32_t size) {
            fuse_write_out o{};
            o.size = size;
            m.reply(unique, err, &o, sizeof o);
        };
        if (c->impl()->wait_done) m.any_wait = true;
        c->impl()->start();
    }
    for (auto& e : m.events) {
        // 事件流的讀由推事件的那條線回；拿著事件流的鎖寫，unmount 先 detach 再關 fd
        // 推事件的線放開事件流的鎖之後才叫 wake
        e->impl().attach([&m](uint64_t unique, int err, const void* data, size_t len) { m.reply(unique, err, data, len); },
                         [&m](uint64_t kh) { m.notify_poll(kh); });
        m.any_wait = true;
    }
    m.live_threads = m.opt.threads;
    for (int i = 0; i < m.opt.threads; ++i) m.threads.emplace_back([&m] { m.loop(); });
}

void Fs::unmount() {
    forbid_on_answer_thread("Fs::unmount");
    Impl& m = *impl_;
    if (!m.is_mounted) return;
    m.is_mounted = false;
    // 還在等「做完才回」的人：先放開（不然他拿著開著的檔，fusermount3 -u 會失敗）
    for (auto& c : m.ctls) c->impl()->cancel_pending(ECONNABORTED);
    // 事件流：不再有事件，等著的讀當場拿到 EOF（cat 結束、退 0），之後的讀讀完留著的也是 EOF
    for (auto& e : m.events) e->impl().finish();
    // 自己站在掛載點裡 umount 會 EBUSY，先離開
    char cwd[PATH_MAX];
    if (getcwd(cwd, sizeof cwd)) {
        std::string c = cwd;
        if (c == m.mnt || c.rfind(m.mnt + "/", 0) == 0) {
            if (chdir("/") != 0) {}
        }
    }
    if (run_fusermount({"-u", m.mnt}, true) != 0) {
        // 別人還站在裡面：lazy 卸，再 abort 連線，不然回答的線要等到那人離開才醒
        long id = connection_id(m.mnt);
        run_fusermount({"-u", "-z", m.mnt}, false);
        if (id >= 0) {
            FILE* f = fopen(("/sys/fs/fuse/connections/" + std::to_string(id) + "/abort").c_str(), "w");
            if (f) {
                fputs("1", f);
                fclose(f);
            }
        }
    }
    bool all_gone;
    {
        std::unique_lock<std::mutex> lk(m.tmu);
        all_gone = m.tcv.wait_for(lk, std::chrono::seconds(2), [&] { return m.live_threads == 0; });
    }
    for (auto& t : m.threads) {
        if (all_gone) t.join();
        else t.detach();   // 醒不來就不等，行程結束時一起收；fd 也不關，免得它讀到別人的 fd
    }
    m.threads.clear();
    for (auto& c : m.ctls) c->impl()->detach();   // 之後做完的指令不再往這個 fd 回
    for (auto& e : m.events) e->impl().detach();
    {
        // 舊連線的開檔：核心不會再送 RELEASE，清掉（再掛上時 fh 也不會跟它們撞）
        std::lock_guard<std::mutex> g(m.mu);
        m.fhs.clear();
        m.dirs.clear();
        m.evfh.clear();
        m.ctl_split.clear();
    }
    {
        // 兩種通知的鎖都拿，之後誰都不再往這個 fd 寫。先 nmu 再 pmu：拿著 pmu 的人不等別的鎖，不會反過來等
        std::lock_guard<std::mutex> g(m.nmu);
        std::lock_guard<std::mutex> g2(m.pmu);
        if (all_gone) close(m.fd);
        m.fd = -1;
    }
    for (auto& c : m.ctls) c->impl()->stop();
    if (m.created_dir) rmdir(m.mnt.c_str());
    m.created_dir = false;
}

bool Fs::mounted() const { return impl_->is_mounted; }

size_t Fs::ctl_max_write() const { return impl_->ctl_limit; }

const std::string& Fs::mountpoint() const { return impl_->mnt; }

}  // namespace aos::procfs
