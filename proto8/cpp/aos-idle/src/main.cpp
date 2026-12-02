// main.cpp：aos-idle 命令列——閘（loop.json／daemon.json 的 gate）：0＝這拍要跑、10＝確定沒事跳過、1＝自己的錯（判斷見 aos/idle.hpp）。
#include "aos/idle.hpp"
#include "aos/util/cli.hpp"
#include "aos/util/clock.hpp"
#include "aos/util/files.hpp"
#include "aos/util/proc.hpp"

#include <cstdlib>
#include <exception>
#include <iostream>
#include <map>
#include <unistd.h>

namespace {

const char* USAGE = "aos-idle eca|fsm [--max-skip-ms N] [--idle STAGE] [--explain]";

const char* HELP = R"(aos-idle - Tell an aos loop whether this round can be skipped (a gate).

usage: aos-idle eca [--max-skip-ms N] [--explain]
       aos-idle fsm [--idle STAGE] [--max-skip-ms N] [--explain]

Put it in loop.json as "gate": {"argv": ["aos-idle", "eca"]} (or "fsm"); aos-loop asks it
before each round of the body. It reads $AOS_STACK only (stat, folder names, small JSON files)
and skips a round only when it is sure Python would do nothing:
  run  the first round of this loop run, letters in queue/new or queue/cur, a queue folder
       missing, an on_clock hook due or a hook list changed (from on_clock_next.json,
       written by the agent's own clock check), eca: retry.json there, fsm: stage.txt is not
       the idle stage, the files it watches changed since the last run (eca: the cooldown
       state, goal.json, history.jsonl, retry.json; fsm: goal.json, history.jsonl,
       compact.json), or --max-skip-ms passed since the last run;
  skip otherwise; eca also skips while cooldown.json says it is cooling down (as Python does).
Anything it cannot read means run. Before answering run it writes $AOS_STACK/idle_gate.json
(what it saw, compared next round); a skipped round writes nothing.
AOS_IDLE_DRY=1: decide as usual, but always answer run and append "would skip: WHY" lines to
$AOS_STACK/idle_gate.log (to watch a live agent before letting the gate skip).

flags:
  --max-skip-ms N  run at least once every N ms whatever it sees (default 60000; 0 = never)
  --idle STAGE     fsm: the name of the idle stage in fsm.json (default idle)
  --explain        print why on stdout (one line)
  -h, --help       show this help

exit codes: 0 run this round; 10 skip it; 1 error (one line "aos-idle: error: CODE reason").
more: aos-idle/README.md
)";

int fail(const std::string& code, const std::string& msg) {
    return aos::fail("aos-idle", code, msg);
}

}  // namespace

int main(int argc, char** argv) {
    namespace i = aos::idle;
    std::vector<std::string> args(argv + 1, argv + argc);
    try {
        aos::Cli cli = aos::parse_cli(args, {{"--max-skip-ms", "max_skip_ms"}, {"--idle", "idle"}}, {{"--explain", "explain"}}, HELP);
        if (cli.rest.size() != 1 || (cli.rest[0] != "eca" && cli.rest[0] != "fsm")) {
            throw aos::usage_error(aos::code::ArgumentsBad, "give one kind: eca or fsm", USAGE);
        }
        i::Options o;
        o.kind = cli.rest[0] == "eca" ? i::Kind::eca : i::Kind::fsm;
        if (cli.opts.count("idle")) {
            if (o.kind != i::Kind::fsm || cli.opts["idle"].empty()) {
                throw aos::usage_error(aos::code::ArgumentsBad, "--idle is for fsm and needs a stage name", USAGE);
            }
            o.idle_stage = cli.opts["idle"];
        }
        if (cli.opts.count("max_skip_ms")) {
            const std::string& v = cli.opts["max_skip_ms"];
            if (v.empty() || v.size() > 15 || v.find_first_not_of("0123456789") != std::string::npos) {
                throw aos::usage_error(aos::code::ArgumentsBad, "--max-skip-ms needs a whole number of milliseconds (0 = never)", USAGE);
            }
            o.max_skip_ms = std::stoll(v);
        }
        const char* stack = std::getenv("AOS_STACK");
        if (!stack || !*stack) {
            return fail(aos::code::StackMissing, "AOS_STACK is not set");
        }
        o.stack = aos::abspath(stack);
        o.now_ms = aos::utc_now_epoch_ms();
        i::Verdict v = i::decide(o);
        const char* dry = std::getenv("AOS_IDLE_DRY");
        bool dry_run = dry && std::string(dry) == "1";
        if (v.skip && dry_run) {
            std::string line = aos::utc_now_ms() + " would skip: " + v.why + "\n";
            std::string log = aos::join(o.stack, "idle_gate.log");
            int err = 0;
            auto old = aos::read_file(log, err);
            aos::write_text(log, (old ? *old : "") + line, aos::join(o.stack, ".idle_gate.log." + std::to_string(getpid()) + ".tmp"));
            v.skip = false;   // 照放行：寫記號、回 0（不是真的跳過）
        }
        if (cli.opts.count("explain")) {
            std::cout << (v.skip ? "skip: " : "run: ") << v.why << std::endl;
        }
        if (v.skip) {
            return 10;
        }
        if (v.memo.is_object() && !v.memo.empty()) {
            std::string bad = i::write_memo(o, v.memo);
            if (!bad.empty()) {
                aos::warn("aos-idle", bad + " (the next round runs again)");
            }
        }
        return 0;
    } catch (const aos::Error& e) {
        return fail(e.code, e.msg);
    } catch (const std::exception& e) {
        return fail(aos::code::Internal, e.what());
    }
}
