// config.cpp：讀 start 的設定檔（json）與天空的每一行，展開成預定的掛載表。
#include "common.hpp"

#include "nlohmann/json.hpp"

#include <set>
#include <sstream>
#include <stdexcept>

namespace d2 {

const char* const DEV_NODES[5] = {"null", "zero", "full", "random", "urandom"};
const char* const DEFAULT_DAEMON_PATH = "/aos";

namespace {

[[noreturn]] void bad(const std::string& why) { throw std::runtime_error("ConfigBad " + why); }

// 錯誤字裡講設定的值：字串不照抄（只說多長）、數字與 true／false 照寫（審查 L2，11-29：設定整份放在 ctl 指令裡時，錯誤字會進
// status；值可能就是密碼）
std::string what_is(const nlohmann::json& v) {
    if (v.is_string()) return "a string of " + std::to_string(v.get_ref<const std::string&>().size()) + " bytes";
    if (v.is_array()) return "an array";
    if (v.is_object()) return "an object";
    std::string d = v.dump();
    return d.size() <= 24 ? d : "a number";
}

// 絕對路徑、沒有 . 與 ..、沒有空的段；尾巴的 / 拿掉
std::string clean_path(const std::string& p, const std::string& what) {
    if (p.empty() || p[0] != '/') bad(what + " must be an absolute path: " + shown_word(p, 256));
    std::string out;
    std::istringstream in(p);
    for (std::string part; std::getline(in, part, '/');) {
        if (part.empty()) continue;
        if (part == "." || part == "..") bad(what + " must not contain . or ..: " + shown_word(p, 256));
        for (char c : part)
            if (c == '\n' || c == '\0') bad(what + " has a control character");
        out += "/" + part;
    }
    return out.empty() ? "/" : out;
}

// tmpfs 的大小：字串「數字＋可選的 k／m／g」（大小寫都行），或正整數（位元組）；0 拒（tmpfs 的 size=0 是不限，跟「不寫」意思不同，免得看錯）
std::string size_value(const nlohmann::json& v, const std::string& what) {
    std::string s;
    if (v.is_number_unsigned() || (v.is_number_integer() && v.get<long long>() > 0)) s = std::to_string(v.get<unsigned long long>());
    else if (v.is_string()) s = v.get<std::string>();
    else bad(what + " must be a size like \"64m\" (digits with an optional k, m or g) or a number of bytes, not " + what_is(v));
    size_t n = 0;
    while (n < s.size() && isdigit(static_cast<unsigned char>(s[n]))) ++n;
    bool ok = n > 0 && n <= 18 && (n == s.size() || (n + 1 == s.size() && std::string("kmgKMG").find(s[n]) != std::string::npos));
    if (!ok) bad(what + " must be a size like \"64m\" (digits with an optional k, m or g) or a number of bytes, not " + what_is(v));
    if (s.find_first_not_of("0kmgKMG") == std::string::npos)
        bad(what + " must not be 0 (leave it out for no size option)");
    return s;
}

bool name_ok(const std::string& n) {
    if (n.empty() || n.size() > 64 || n[0] == '.') return false;
    for (char c : n)
        if (!isalnum(static_cast<unsigned char>(c)) && c != '_' && c != '-' && c != '.') return false;
    return true;
}

}  // namespace

bool json_depth_ok(const std::string& text) {
    int depth = 0;
    bool in_str = false, esc = false;
    for (char c : text) {
        if (in_str) {
            if (esc) esc = false;
            else if (c == '\\') esc = true;
            else if (c == '"') in_str = false;
            continue;
        }
        if (c == '"') in_str = true;
        else if (c == '[' || c == '{') {
            if (++depth > JSON_MAX_DEPTH) return false;
        } else if (c == ']' || c == '}') {
            --depth;
        }
    }
    return true;
}

namespace {

// nlohmann 的解析錯誤字尾巴帶「last read: '…'」＝出錯那一段的原文（例：沒關的字串整段，可能就是 env 的值）。拿掉那段，
// 只留哪一行哪一欄、錯在哪（設定整份放在 ctl 指令裡時，錯誤字會進 status）
std::string drop_last_read(std::string s) {
    // 數字太大：nlohmann 寫 number overflow parsing '<原文>'，原文也拿掉（審查 L2）
    const std::string ov = "number overflow parsing '";
    size_t o = s.find(ov);
    if (o != std::string::npos) return s.substr(0, o) + "number overflow (a number too big)";
    const std::string mark = "; last read: '";
    size_t b = s.find(mark);
    if (b == std::string::npos) return s;
    size_t e = s.rfind("'; expected ");
    return s.substr(0, b) + (e != std::string::npos && e > b ? s.substr(e + 1) : std::string());
}

}  // namespace

std::string json_problem(const std::string& text) {
    if (!json_depth_ok(text)) return "nested deeper than " + std::to_string(JSON_MAX_DEPTH) + " levels of [ ] or { }";
    // 重複的鍵：nlohmann 預設留後面那個、不說話；設定裡寫兩次多半是錯（兩次 "env"、兩次 "ns" 只有一個算），一律拒
    std::vector<std::set<std::string>> keys;   // 一層物件一組（深度上面已經限了 64）
    std::string dup;
    using E = nlohmann::json::parse_event_t;
    auto cb = [&](int, E ev, nlohmann::json& parsed) {
        if (ev == E::object_start) keys.emplace_back();
        else if (ev == E::object_end && !keys.empty()) keys.pop_back();
        else if (ev == E::key && !keys.empty() && parsed.is_string() && !keys.back().insert(parsed.get<std::string>()).second && dup.empty())
            dup = parsed.get<std::string>();
        return true;
    };
    try {
        nlohmann::json all = nlohmann::json::parse(text, cb);   // 只為了跑一次 cb；查過了 parse_config 再解析一次
        (void)all;
    } catch (const nlohmann::json::parse_error& e) {
        return std::string("not json: ") + drop_last_read(e.what());
    } catch (const std::exception& e) {
        return std::string("not json: ") + drop_last_read(e.what());
    }
    if (!dup.empty()) {
        std::string shown = shown_key(dup);   // 像名字的鍵才照抄（審查 L2）
        if (shown == dup) shown = "\"" + dup + "\"";
        return "duplicate key " + shown + " (a key may appear only once in an object)";
    }
    return "";
}

bool abs_path_ok(const std::string& p) {
    try {
        return clean_path(p, "path") == p;
    } catch (...) {
        return false;
    }
}

// 設定的 ns 每條是一個 json 物件：{"type": "bind", "src", "dst", "rw"?, "beneath"?}、{"type": "tmpfs", "dst", "size"?}、
// {"type": "proc"|"dev", "dst"}、
// {"type": "symlink", "target", "dst"}、{"type": "overlay", "lower": [...], "dst"}。不認得的鍵、缺的鍵、型別不對、不認得的 type 都拒。
NsEntry parse_ns_entry(const nlohmann::json& j, size_t idx) {
    // 錯誤字指出是第幾條、不照抄那條的內容（審查 L2）
    const std::string at = "entry " + std::to_string(idx) + " of ns, counting from 0";
    if (!j.is_object()) bad("ns entry must be an object like {\"type\": \"bind\", \"src\": \"/usr\", \"dst\": \"/usr\"}, not " + at);
    auto it = j.find("type");
    if (it == j.end()) bad("ns entry has no \"type\" (bind, tmpfs, proc, dev, symlink, overlay): " + at);
    if (!it->is_string()) bad("ns entry \"type\" must be a string: " + at);
    NsEntry e;
    e.kind = it->get<std::string>();
    std::vector<std::string> allowed{"type", "dst"};
    if (e.kind == "bind") {
        allowed.push_back("src");
        allowed.push_back("rw");
        allowed.push_back("beneath");
    } else if (e.kind == "tmpfs") {
        allowed.push_back("size");
    } else if (e.kind == "symlink") {
        allowed.push_back("target");
    } else if (e.kind == "overlay") {
        allowed.push_back("lower");
    } else if (e.kind == "dev") {
        allowed.push_back("tun");
    } else if (e.kind != "proc" && e.kind != "dev") {
        bad("unknown ns entry type " + shown_key(e.kind) + " (bind, tmpfs, proc, dev, symlink, overlay)");
    }
    for (const auto& [k, v] : j.items()) {
        (void)v;
        bool ok = false;
        for (const auto& a : allowed) ok = ok || a == k;
        if (!ok) bad("unknown key \"" + shown_key(k) + "\" in ns entry of type " + e.kind + " (allowed: " + [&] {
            std::string l;
            for (const auto& a : allowed) l += (l.empty() ? "" : ", ") + a;
            return l;
        }() + ")");
    }
    auto need = [&](const char* key) {
        auto f = j.find(key);
        if (f == j.end()) bad(std::string("ns entry of type ") + e.kind + " needs \"" + key + "\": " + at);
        if (!f->is_string()) bad(std::string("ns entry \"") + key + "\" must be a string: " + at);
        return f->get<std::string>();
    };
    e.dst = clean_path(need("dst"), e.kind + " dst");
    if (e.kind == "bind") {
        e.src = clean_path(need("src"), "bind src");
        auto f = j.find("rw");
        if (f != j.end()) {
            if (!f->is_boolean()) bad("ns entry \"rw\" must be true or false: " + at);
            e.rw = f->get<bool>();
        }
        // beneath：src 從這個夾往下開（RESOLVE_BENEATH）；src 要是它本身或它底下（照字串比，兩個都是乾淨的絕對路徑）
        if (j.find("beneath") != j.end()) {
            e.beneath = clean_path(need("beneath"), "bind beneath");
            bool inside = e.beneath == "/" || e.src == e.beneath || e.src.rfind(e.beneath + "/", 0) == 0;
            if (!inside) bad("bind src " + e.src + " is not under its \"beneath\" " + e.beneath);
        }
    } else if (e.kind == "tmpfs") {
        auto f = j.find("size");
        if (f != j.end()) e.size = size_value(*f, "tmpfs \"size\"");
    } else if (e.kind == "symlink") {
        e.src = need("target");
        if (e.src.empty()) bad("symlink \"target\" must not be empty");
    } else if (e.kind == "overlay") {
        // 唯讀的 overlay（沒有 upper）：Linux 要至少兩層 lower、最多 500 層；起動時疊好，之後不能加層
        auto f = j.find("lower");
        if (f == j.end()) bad("ns entry of type overlay needs \"lower\" (an array of at least 2 absolute paths, top first): " + at);
        if (!f->is_array() || f->size() < 2)
            bad("overlay \"lower\" must be an array of at least 2 absolute paths (a read-only overlay needs 2 layers), top first: " + at);
        for (const auto& l : *f) {
            if (!l.is_string()) bad("overlay \"lower\" items must be strings: " + at);
            e.lower.push_back(clean_path(l.get<std::string>(), "overlay lower"));
        }
        if (e.lower.size() > 500) bad("overlay \"lower\" takes at most 500 layers (the Linux limit), got " + std::to_string(e.lower.size()));
    } else if (e.kind == "dev") {
        auto f = j.find("tun");
        if (f != j.end()) {
            if (!f->is_boolean()) bad("ns entry \"tun\" must be true or false: " + at);
            e.tun = f->get<bool>();
        }
    }
    if (e.dst == "/") bad("the root is always a fresh tmpfs; an entry with dst / is not allowed");
    return e;
}

std::vector<Mount> plan_mounts(const ProcConfig& c) {
    const std::vector<NsEntry>& ns = c.ns;
    std::vector<Mount> out{{"tmpfs", "-", "/", false}};
    out[0].size = c.root_size;
    for (const auto& e : ns) {
        size_t first = out.size();
        if (e.kind == "bind") {
            Mount m{"bind", e.src, e.dst, e.rw};
            m.beneath = e.beneath;
            m.in_src = e.in_src;
            if (!e.in_src.empty()) m.real = e.real;
            out.push_back(m);
        } else if (e.kind == "tmpfs") {
            Mount m{"tmpfs", "-", e.dst, true};
            m.size = e.size;
            out.push_back(m);
        } else if (e.kind == "proc") out.push_back({e.kind, "-", e.dst, true});
        else if (e.kind == "overlay") {
            std::string joined;
            for (const auto& l : e.lower) joined += (joined.empty() ? "" : ":") + l;
            Mount m{"overlay", joined, e.dst, false};
            m.lower = e.lower;
            m.in_lower = e.in_lower;
            if (!e.in_lower.empty()) m.real_lower = e.real_lower;
            out.push_back(m);
        }
        else if (e.kind == "dev") {
            out.push_back({"dev", "-", e.dst, false});
            for (const char* n : DEV_NODES) out.push_back({"bind", std::string("/dev/") + n, e.dst + "/" + n, true});
            if (e.tun) out.push_back({"bind", "/dev/net/tun", e.dst + "/net/tun", true});
        }
        if (!e.by.empty())
            for (size_t i = first; i < out.size(); ++i) out[i].by = e.by;
    }
    return out;
}

std::string init_daemon_path(const ProcConfig& c) { return c.daemon_path.empty() ? DEFAULT_DAEMON_PATH : c.daemon_path; }

std::string init_cgroup_path(const ProcConfig& c) {
    std::string dp = init_daemon_path(c);
    std::string up = dp.substr(0, dp.rfind('/'));
    return up + "/cgroup";
}

std::string init_ns_conflict(const ProcConfig& c, bool cgroup_on) {
    std::string dp = init_daemon_path(c), cp = init_cgroup_path(c);
    auto under = [](const std::string& p, const std::string& top) { return p == top || p.rfind(top + "/", 0) == 0; };
    for (const auto& e : c.ns) {
        if (under(e.dst, dp) || (cgroup_on && under(e.dst, cp)))
            return "ConfigBad ns entry for " + e.dst + ": " + dp + (cgroup_on ? " and " + cp : std::string()) +
                   " are where the daemon puts its directory in init's ns (choose another \"daemon_path\")";
    }
    return "";
}

ProcConfig parse_config(const std::string& text, const std::string& path) {
    // 深度、重複的鍵、語法都在 json_problem 查（錯誤字不帶設定的原文）；查過了才真的解析
    std::string why = json_problem(text);
    if (!why.empty()) bad(why);
    nlohmann::json j = nlohmann::json::parse(text);
    if (!j.is_object()) bad("top level must be an object");
    ProcConfig c;
    c.path = path;
    auto str = [&](const nlohmann::json& v, const std::string& what) {
        if (!v.is_string()) bad(what + " must be a string");
        return v.get<std::string>();
    };
    for (const auto& [k, v] : j.items()) {
        if (k == "name") {
            c.name = str(v, "name");
            if (!name_ok(c.name)) bad("name must be 1-64 of letters, digits, _ - . and not start with .");
        } else if (k == "argv") {
            if (!v.is_array() || v.empty()) bad("argv must be a non-empty array of strings");
            for (const auto& a : v) c.argv.push_back(str(a, "argv item"));
            if (c.argv[0].empty() || c.argv[0][0] != '/') bad("argv[0] must be an absolute path inside the ns");
        } else if (k == "env") {
            if (!v.is_object()) bad("env must be an object of strings");
            for (const auto& [ek, ev] : v.items()) {
                if (ek.empty()) bad("env name is empty");
                if (ek.find('=') != std::string::npos)   // 等號後面不照抄（"TOKEN=值" 這種寫錯，值就是密碼）
                    bad("env name " + shown_key(ek.substr(0, ek.find('='))) + "=... has an = in it (a name must not contain =)");
                c.env.push_back(ek + "=" + str(ev, "env value"));
            }
        } else if (k == "cwd") {
            c.cwd = clean_path(str(v, "cwd"), "cwd");
        } else if (k == "ns") {
            if (!v.is_array()) bad("ns must be an array of objects");
            for (const auto& l : v) c.ns.push_back(parse_ns_entry(l, c.ns.size()));
        } else if (k == "root_size") {
            c.root_size = size_value(v, "root_size");
        } else if (k == "uid") {
            if (!v.is_number_integer() || v.get<long long>() < 0 || v.get<long long>() > 65535)
                bad("uid must be an integer 0..65535");
            c.uid = v.get<int>();
        } else if (k == "locks") {
            if (!v.is_object()) bad("locks must be an object");
            for (const auto& [lk, lv] : v.items()) {
                if (lk == "landlock") {
                    if (lv == "scoped") {
                        c.landlock = c.landlock_scoped = true;
                        continue;
                    }
                    if (lv != true) bad("locks.landlock must be true or \"scoped\" (for a net proc); it cannot be turned off (only init runs without it, and init only when it does not ask for it)");
                    c.landlock = true;
                } else if (lk == "cgroup") {
                    if (!lv.is_object()) bad("locks.cgroup must be an object of file -> value");
                    for (const auto& [ck, cv] : lv.items()) {
                        bool ok = ck.find('/') == std::string::npos && ck.find('.') != std::string::npos &&
                                  ck.rfind("cgroup.", 0) != 0 && ck[0] != '.';
                        if (!ok) bad("locks.cgroup key " + shown_key(ck) + " (a limit file like memory.max; not cgroup.*)");
                        std::string val = cv.is_string() ? cv.get<std::string>() : cv.dump();
                        if (val.find('\n') != std::string::npos) bad("locks.cgroup value has a newline");
                        c.cgroup.emplace_back(ck, val);
                    }
                } else if (lk == "seccomp") {
                    // 不寫＝內建的擋單；"off"＝不上；絕對路徑＝外面的名單檔（讀檔在 load_seccomp_list）
                    if (!lv.is_string()) bad("locks.seccomp must be \"off\", \"builtin\" or an absolute path to a list file");
                    c.seccomp = lv.get<std::string>();
                    if (c.seccomp != "off" && c.seccomp != "builtin" && !abs_path_ok(c.seccomp))
                        bad("locks.seccomp must be \"off\", \"builtin\" or a clean absolute path to a list file (seen where the daemon was started), not " + shown_word(c.seccomp, 256));
                } else {
                    bad("unknown lock " + shown_key(lk) + " (landlock, cgroup, seccomp)");
                }
            }
        } else if (k == "daemon_access") {
            c.daemon_access = str(v, "daemon_access");
            if (c.daemon_access == "ptrace")
                bad("daemon_access \"ptrace\" was removed (11-26): init reaches the daemon's directory only where it is mounted in its ns "
                    "(\"daemon_path\", default /aos); leave \"daemon_access\" out");
            if (c.daemon_access != "mount") bad("daemon_access must be \"mount\" (the only way left; or leave it out)");
        } else if (k == "daemon_path") {
            c.daemon_path = str(v, "daemon_path");
            if (!abs_path_ok(c.daemon_path) || c.daemon_path == "/")
                bad("daemon_path must be a clean absolute path other than / (no . or .., no empty part, no trailing /): " + shown_word(c.daemon_path, 256));
            if (init_cgroup_path(c) == c.daemon_path)
                bad("daemon_path " + c.daemon_path + " is where the cgroup directory goes (dirname(daemon_path)/cgroup); choose another");
        } else if (k == "net") {
            const char* what = "net must be \"none\" (own network namespace, loopback only), \"host\" or {\"proc\": NAME} (a network namespace from that net proc)";
            if (v.is_object()) {
                c.net = "proc";
                c.net_socket = "/run/aos-net/ctl";
                for (const auto& [nk, nv] : v.items()) {
                    if (nk == "proc") {
                        c.net_proc = str(nv, "net.proc");
                        if (!name_ok(c.net_proc)) bad("net.proc must be a proc name");
                    } else if (nk == "socket") {
                        c.net_socket = str(nv, "net.socket");
                        if (!abs_path_ok(c.net_socket) || c.net_socket == "/")
                            bad("net.socket must be a clean absolute path in the net proc's ns: " + shown_word(c.net_socket, 256));
                    } else {
                        bad("unknown key " + shown_key(nk) + " in net (proc, socket)");
                    }
                }
                if (c.net_proc.empty()) bad(what);
            } else {
                c.net = str(v, "net");
                if (c.net != "none" && c.net != "host") bad(what);
            }
        } else if (k == "role") {
            // 審查 F3（使用者 11-29：scoped 的 Landlock 只給網路 proc）：放寬（scoped、dev tun）要設定明寫自己是網路 proc
            if (!v.is_string() || v.get<std::string>() != "net")
                bad("role must be \"net\" (a net proc; the only role) or left out, not " + what_is(v));
            c.role = "net";
        } else if (k == "stdout" || k == "stderr") {
            (k == "stdout" ? c.stdout_path : c.stderr_path) = clean_path(str(v, k), k);
        } else if (k == "stdio") {
            // 入口（.aos/kernel/exec）用：stdin/stdout/stderr 是經 .aos/entry/stdio 交來的那三個 fd（T3，11-30【擬】）
            c.stdio = str(v, "stdio");
            if (c.stdio.empty()) bad("stdio must be a token from .aos/entry/stdio (a non-empty string)");
        } else {
            bad("unknown key " + shown_key(k) + " (name, argv, env, cwd, ns, root_size, uid, locks, net, role, stdout, stderr, stdio, daemon_access, daemon_path)");
        }
    }
    if (c.name.empty()) bad("name is missing");
    if (!c.stdio.empty() && (!c.stdout_path.empty() || !c.stderr_path.empty()))
        bad("stdio (the fds handed over through .aos/entry/stdio) and stdout/stderr cannot both be given");
    if (c.landlock_scoped && c.role != "net")
        bad("locks.landlock \"scoped\" is only for a net proc (\"role\": \"net\" in its config)");
    for (const auto& e : c.ns)
        if (e.tun && c.role != "net") bad("dev \"tun\" is only for a net proc (\"role\": \"net\" in its config, with locks.landlock \"scoped\")");
    if (c.role == "net" && c.uid < 1)
        bad("\"role\": \"net\" needs a uid of 1 or more (a net proc maps its own uid in its user namespace; uid 0 cannot)");
    for (const auto& e : c.ns)
        if (e.tun && !c.landlock_scoped) bad("dev \"tun\" is only for a proc with locks.landlock \"scoped\" (a net proc)");
    if (c.net == "proc" && c.net_proc == c.name) bad("net.proc names the proc itself");
    if (c.argv.empty()) bad("argv is missing");
    return c;
}

}  // namespace d2
