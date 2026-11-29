// events.cpp：aos-procfs-demo 的事件流部分——events（讀的時候會等）、events_stats、ctl 的 event TEXT、burst N、endevents。
#include "events.hpp"

#include <stdexcept>

namespace pf = aos::procfs;

bool demo_events_wants_value(const std::string& f) {
    return f == "--events-max" || f == "--events-bytes" || f == "--events-line" || f == "--events-readers";
}

bool demo_events_flag(const std::string& f, const std::string& v, DemoEvents& de) {
    if (f == "--events") {
        de.on = true;
        return true;
    }
    if (f == "--events-oldest") {
        de.on = true;
        de.limits.from_oldest = true;
        return true;
    }
    if (!demo_events_wants_value(f)) return false;
    long long n = std::stoll(v);
    if (n < 1) throw std::invalid_argument(f + " must be >= 1");
    size_t c = static_cast<size_t>(n);
    if (f == "--events-max") de.limits.max_events = c;
    else if (f == "--events-bytes") de.limits.max_bytes = c;
    else if (f == "--events-line") de.limits.max_line = c;
    else de.limits.max_readers = c;
    de.on = true;
    return true;
}

void demo_events_setup(pf::Fs& fs, pf::Ctl& ctl, DemoEvents& de) {
    if (!de.on) return;
    de.ev = &fs.add_events("events", de.limits);
    pf::Events* ev = de.ev;
    fs.add_text("events_stats", [ev] {
        pf::EventStats s = ev->stats();
        return "last_seq: " + std::to_string(s.last_seq) + "\nfirst_kept: " + std::to_string(s.first_kept) +
               "\nkept: " + std::to_string(s.kept) + "\nbytes: " + std::to_string(s.bytes) +
               "\nreaders: " + std::to_string(s.readers) + "\nwaiting: " + std::to_string(s.waiting) +
               "\ndropped: " + std::to_string(s.dropped) + "\nended: " + (s.ended ? "yes" : "no") + "\n";
    });
    // event TEXT：推一則，文字是 event 之後的整段（原樣，含多個空白）
    ctl.on("event", [ev](const pf::Command& c) {
        size_t at = c.line.find("event") + 5;
        while (at < c.line.size() && (c.line[at] == ' ' || c.line[at] == '\t')) ++at;
        if (!ev->push(c.line.substr(at))) return pf::Result::failed("EventsEnded the stream has ended");
        return pf::Result::done();
    }, [](const pf::Command& c) -> std::string { return c.words.size() >= 2 ? "" : "ArgumentsBad event TEXT"; });
    // burst N：一口氣推 N 則 "burst 1" … "burst N"
    ctl.on("burst", [ev](const pf::Command& c) {
        long long n = std::stoll(c.words[1]);
        for (long long i = 1; i <= n; ++i)
            if (!ev->push("burst " + std::to_string(i))) return pf::Result::failed("EventsEnded the stream has ended");
        return pf::Result::done();
    }, [](const pf::Command& c) -> std::string {
        try {
            if (c.words.size() == 2 && std::stoll(c.words[1]) >= 1) return "";
        } catch (...) {
        }
        return "ArgumentsBad burst N";
    });
    ctl.on("endevents", [ev](const pf::Command&) {
        ev->end();
        return pf::Result::done();
    });
}
