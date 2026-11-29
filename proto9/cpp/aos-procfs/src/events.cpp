// events.cpp：事件流——擁有者推一行一則、讀的人沒有新事件就等（回答的線不等：那次 READ 的回覆留著，有事件時由推的那條線回）、
// 每個開檔的人各自讀到哪、滿了丟最舊的（落後的人讀到一行 lost）、INTERRUPT 放開、end／卸載時回 EOF、poll。只碰記憶體。
#include "internal.hpp"

#include <cerrno>
#include <fcntl.h>
#include <poll.h>
#include <stdexcept>
#include <sys/uio.h>
#include <unistd.h>

namespace aos::procfs {

namespace {

// 一則的文字：換行與控制字元換成空白，太長截掉（往回退到 UTF-8 一個字的開頭，不切半個字）
std::string clean(std::string_view text, size_t max) {
    std::string t(text.substr(0, std::min(text.size(), max)));
    if (t.size() < text.size())
        while (!t.empty() && (static_cast<unsigned char>(text[t.size()]) & 0xC0) == 0x80) t.pop_back();
    for (char& c : t)
        if (static_cast<unsigned char>(c) < 0x20 || c == 0x7f) c = ' ';
    return t;
}

}  // namespace

// ---------- 擁有者這一邊 ----------

Events::Events(std::unique_ptr<Impl> impl) : impl_(std::move(impl)) {}
Events::~Events() = default;

uint64_t Events::push(std::string_view text) {
    Impl& m = *impl_;
    std::string t = clean(text, m.lim.max_line);
    uint64_t seq;
    std::vector<uint64_t> kh;
    std::function<void(uint64_t)> w;
    {
        std::lock_guard<std::mutex> g(m.mu);
        if (m.ended) return 0;
        seq = m.next_seq++;
        std::string line = std::to_string(seq) + " " + t + "\n";
        m.bytes += line.size();
        m.ring.push_back(std::move(line));
        while (m.ring.size() > m.lim.max_events || (m.bytes > m.lim.max_bytes && m.ring.size() > 1)) {
            m.bytes -= m.ring.front().size();
            m.ring.pop_front();
            ++m.first;
            ++m.dropped;
        }
        m.serve(kh, w);
    }
    // 通知 poll 的人在放開 mu 之後：通知要拿 Fs 的鎖，拿著 mu 等它，回答的線一要 mu 就跟著等
    Impl::wake_all(kh, w);
    return seq;
}

void Events::end() { impl_->finish(); }

EventStats Events::stats() const {
    const Impl& m = *impl_;
    std::lock_guard<std::mutex> g(m.mu);
    EventStats s;
    s.last_seq = m.next_seq - 1;
    s.first_kept = m.ring.empty() ? 0 : m.first;
    s.kept = m.ring.size();
    s.bytes = m.bytes;
    s.readers = m.readers.size();
    s.waiting = m.held.size();
    s.dropped = m.dropped;
    s.ended = m.ended;
    return s;
}

Events& Fs::add_events(const std::string& path, EventLimits limits) {
    if (impl_->is_mounted) throw std::runtime_error("add_events after mount");
    if (limits.max_events < 1) limits.max_events = 1;
    if (limits.max_readers < 1) limits.max_readers = 1;
    // 一行要放得進核心一次送來的 READ（至少約 124 KiB），不然大的讀會被拆開、後面那段可能在這裡等
    if (limits.max_line > 64u << 10) limits.max_line = 64u << 10;
    auto ev = std::make_unique<Events>(std::make_unique<Events::Impl>());
    ev->impl().lim = limits;
    Node n;
    n.kind = Kind::Events;
    n.mode = 0444;
    n.ev = &ev->impl();
    impl_->add_node(path, std::move(n));
    impl_->events.push_back(std::move(ev));
    return *impl_->events.back();
}

// ---------- 讀的人這一邊（拿著 mu） ----------

bool Events::Impl::take(Reader& r, uint32_t size, std::string& out) {
    out.clear();
    for (;;) {
        if (r.part_off >= r.part.size()) {
            r.part.clear();
            r.part_off = 0;
            if (r.next < first) {
                // 落後到被丟掉的那幾則：先給一行 lost（序號照樣看得出跳號）
                r.part = "lost " + std::to_string(r.next) + ".." + std::to_string(first - 1) + "\n";
                r.next = first;
            } else if (r.next < next_seq) {
                r.part = ring[r.next - first];
                ++r.next;
            } else {
                break;
            }
        }
        size_t left = r.part.size() - r.part_off;
        // 整行裝得下才裝，而且總是留至少 1 byte 不填滿：核心把一次大的讀拆成幾個 READ 時，
        // 前一個被填滿才會送下一個，送了就可能在這裡等（讀的人明明已經拿到東西）
        if (out.size() + left < size) {
            out.append(r.part, r.part_off, left);
            r.part_off = r.part.size();
            continue;
        }
        if (out.empty()) {
            // 緩衝放不下一整行（或剛好放滿）：給一段，下次接著給（不丟）。一樣留 1 byte 不填滿——
            // 剛好填滿而那行也剛好給完時，核心送來的下一段 READ 會在這裡等（readv 很多小段時一段才幾十 byte）。
            // 只有 1 byte 的 READ 沒辦法留，照給
            size_t n = size > 1 ? size - 1 : 1;
            out.append(r.part, r.part_off, n);
            r.part_off += n;
        }
        break;
    }
    return !out.empty();
}

void Events::Impl::serve(std::vector<uint64_t>& kh, std::function<void(uint64_t)>& w) {
    std::string out;
    for (auto it = held.begin(); it != held.end();) {
        auto rd = readers.find(it->fh);
        if (rd == readers.end()) {
            if (answer) answer(it->unique, EBADF, nullptr, 0);
            it = held.erase(it);
        } else if (take(rd->second, it->size, out)) {
            if (answer) answer(it->unique, 0, out.data(), out.size());
            it = held.erase(it);
        } else if (ended) {
            if (answer) answer(it->unique, 0, nullptr, 0);   // EOF
            it = held.erase(it);
        } else {
            ++it;
        }
    }
    for (auto& [fh, r] : readers)
        if (r.armed && ready(r)) {
            r.armed = false;
            kh.push_back(r.kh);
        }
    if (!kh.empty()) w = wake;
}

void Events::Impl::wake_all(const std::vector<uint64_t>& kh, const std::function<void(uint64_t)>& w) {
    if (w)
        for (uint64_t k : kh) w(k);
}

int Events::Impl::open(uint64_t fh) {
    std::lock_guard<std::mutex> g(mu);
    if (readers.size() >= lim.max_readers) return EBUSY;
    Reader r;
    // 從現在：只看開檔之後的（要不漏：先開 events、再讀現況、再開始讀）；from_oldest：從還留著最舊的
    r.next = lim.from_oldest ? first : next_seq;
    readers.emplace(fh, std::move(r));
    return 0;
}

void Events::Impl::release(uint64_t fh) {
    std::lock_guard<std::mutex> g(mu);
    readers.erase(fh);
    // 核心在讀還沒回時不會送 RELEASE（讀的人拿著檔）；萬一有，那次讀回 EBADF，不留著
    for (auto it = held.begin(); it != held.end();)
        if (it->fh == fh) {
            if (answer) answer(it->unique, EBADF, nullptr, 0);
            it = held.erase(it);
        } else {
            ++it;
        }
}

void Events::Impl::read(uint64_t unique, uint64_t fh, uint32_t size, bool nonblock) {
    std::lock_guard<std::mutex> g(mu);
    if (!answer) return;   // 已經 detach：不再往 /dev/fuse 寫（連線也快沒了）
    auto rd = readers.find(fh);
    if (rd == readers.end()) return answer(unique, EBADF, nullptr, 0);
    std::string out;
    if (size == 0) return answer(unique, 0, nullptr, 0);
    if (take(rd->second, size, out)) return answer(unique, 0, out.data(), out.size());
    if (ended) return answer(unique, 0, nullptr, 0);
    if (nonblock) return answer(unique, EAGAIN, nullptr, 0);
    if (held.size() >= lim.max_readers) return answer(unique, EBUSY, nullptr, 0);
    held.push_back({unique, fh, size});   // 回覆留著：push、end、INTERRUPT、卸載時回
}

bool Events::Impl::interrupt(uint64_t unique) {
    std::lock_guard<std::mutex> g(mu);
    for (auto it = held.begin(); it != held.end(); ++it)
        if (it->unique == unique) {
            if (answer) answer(unique, EINTR, nullptr, 0);
            held.erase(it);
            return true;
        }
    return false;
}

uint32_t Events::Impl::poll(uint64_t fh, uint64_t kh) {
    std::lock_guard<std::mutex> g(mu);
    auto rd = readers.find(fh);
    if (rd == readers.end()) return POLLERR;
    // 每次問都記下 kh、等下一則（現在就有東西也記）：EPOLLET 的人拿到可讀之後核心不會再來問，
    // 要等我們通知才再問；只在「沒東西」時記，第一次之後的事件就都沒通知。協議准伺服器不管 SCHEDULE_NOTIFY
    // 一律通知、多通知也無妨；通知一次就清，核心被叫醒會再來問、再記
    rd->second.kh = kh;
    rd->second.armed = true;
    return ready(rd->second) ? POLLIN | POLLRDNORM : 0;
}

void Events::Impl::finish() {
    std::vector<uint64_t> kh;
    std::function<void(uint64_t)> w;
    {
        std::lock_guard<std::mutex> g(mu);
        ended = true;
        serve(kh, w);
    }
    wake_all(kh, w);
}

void Events::Impl::detach() {
    std::lock_guard<std::mutex> g(mu);
    answer = nullptr;
    wake = nullptr;
    held.clear();
}

// ---------- 回答的線上的入口（Fs::Impl） ----------

bool Fs::Impl::ev_read(const Req& r, Lock& lk) {
    fuse_read_in ri;
    r.in(ri);
    auto e = evfh.find(ri.fh);
    if (e == evfh.end()) return false;
    Events::Impl* ev = e->second;
    lk.unlock();
    ev->read(r.h.unique, ri.fh, ri.size, (ri.flags & O_NONBLOCK) != 0);
    return true;
}

void Fs::Impl::release_fh(uint64_t fh) {
    fhs.erase(fh);
    ctl_split.erase(fh);
    auto e = evfh.find(fh);
    if (e == evfh.end()) return;
    Events::Impl* ev = e->second;
    evfh.erase(e);
    ev->release(fh);   // 順序：Fs::mu 之內拿 ev->mu（反過來從不）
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
