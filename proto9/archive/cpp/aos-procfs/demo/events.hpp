// events.hpp：aos-procfs-demo 的事件流部分（--events）——擺出 events 與 events_stats、ctl 的 event、burst、endevents、--events-* 旗標。
#pragma once

#include "aos/procfs.hpp"

#include <string>

// --help 的最後一段
inline const char* DEMO_EVENTS_HELP = R"(
event stream (--events...):
  --events         add "events" (a read waits for the next event; lines "SEQ TEXT", or "lost A..B"
                   when this reader fell behind) and "events_stats"; ctl words: event TEXT (push
                   one), burst N (push "burst 1".."burst N"), endevents (end the stream: readers
                   get the rest, then EOF)
  --events-oldest  a new reader starts at the oldest kept event (default: only newer ones)
  --events-max N   keep at most N events (default 1024; the oldest are dropped)
  --events-bytes N keep at most N bytes of events (default 262144)
  --events-line N  cut the text of one event at N bytes (default 4096)
  --events-readers N  at most N open readers (default 16; one more open fails EBUSY)
)";

struct DemoEvents {
    bool on = false;
    aos::procfs::EventLimits limits;
    aos::procfs::Events* ev = nullptr;
};

// --events（沒有值）與 --events-max N、--events-bytes N、--events-line N、--events-readers N、--events-oldest：認得就吃掉、回 true
bool demo_events_wants_value(const std::string& flag);
bool demo_events_flag(const std::string& flag, const std::string& value, DemoEvents& de);
// de.on 時擺出 events、events_stats，在 ctl 註冊 event、burst、endevents（要在 mount 之前叫）
void demo_events_setup(aos::procfs::Fs& fs, aos::procfs::Ctl& ctl, DemoEvents& de);
