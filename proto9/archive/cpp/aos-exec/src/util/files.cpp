// util/files.cpp: abspath, dirname, join, read_file, split_hash, and (11-30) Id, Shown, Dir; is_dir dropped 11-30 (trimmed copy of proto8 aos-util src/files.cpp and src/dirs.cpp).
#include "util/files.hpp"

#include <cerrno>
#include <cstring>
#include <filesystem>
#include <sstream>
#include <vector>

#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>

namespace aos {

std::string abspath(const std::string& path) {
    std::string full = path;
    if (!path.starts_with('/')) {
        full = std::filesystem::current_path().string() + "/" + path;
    }
    std::vector<std::string> parts;
    std::istringstream in(full);
    std::string seg;
    while (std::getline(in, seg, '/')) {
        if (seg.empty() || seg == ".") {
            continue;
        }
        if (seg == "..") {
            if (!parts.empty()) {
                parts.pop_back();
            }
            continue;
        }
        parts.push_back(seg);
    }
    std::string out;
    for (const std::string& p : parts) {
        out += "/" + p;
    }
    if (out.empty()) {
        return "/";
    }
    return out;
}

Id id_at(int dirfd, const std::string& path) {
    struct stat st;
    Id out;
    if (fstatat(dirfd, path.c_str(), &st, path.empty() ? AT_EMPTY_PATH : 0) == 0) {
        out.dev = st.st_dev;
        out.ino = st.st_ino;
        out.ok = true;
    }
    return out;
}

std::string Shown::str() const {
    std::string out;
    for (const std::string& p : parts) {
        out += "/" + p;
    }
    return out.empty() ? std::string("/") : out;
}

Shown Shown::parent() const {
    Shown out = *this;
    if (!out.parts.empty()) {
        out.parts.pop_back();
        out.real.pop_back();
    }
    return out;
}

static void push_parts(Shown& out, const std::string& path, bool real) {
    std::istringstream in(path);
    std::string seg;
    while (std::getline(in, seg, '/')) {
        if (!seg.empty()) {
            out.parts.push_back(seg);
            out.real.push_back(real);
        }
    }
}

Shown shown_cwd() {
    std::vector<char> buf(4096);
    while (getcwd(buf.data(), buf.size()) == nullptr) {
        if (errno != ERANGE) {
            throw Error{code::Internal, std::string("cannot get the current directory: ") + std::strerror(errno)};
        }
        buf.resize(buf.size() * 2);
    }
    Shown out;
    push_parts(out, buf.data(), true);
    return out;
}

Shown shown_walk(const Shown& base, int basefd, const std::string& rel) {
    Shown out;
    std::string raw;   // rel 的原字到目前這一段為止（從 basefd 算；絕對的照絕對）
    if (rel.starts_with('/')) {
        raw = "/";
    } else {
        out = base;
    }
    std::istringstream in(rel);
    std::string seg;
    while (std::getline(in, seg, '/')) {
        if (seg.empty() || seg == ".") {
            continue;
        }
        raw += seg;
        if (seg == "..") {
            if (out.parts.empty()) {   // /.. ＝ /
            } else if (out.real.back() && out.parts.back() != "..") {
                out.parts.pop_back();
                out.real.pop_back();
            } else {
                out.parts.push_back("..");
                out.real.push_back(false);
            }
        } else {
            struct stat st;
            bool real = fstatat(basefd, raw.c_str(), &st, AT_SYMLINK_NOFOLLOW) == 0 && S_ISDIR(st.st_mode)
                        && faccessat(basefd, raw.c_str(), X_OK, 0) == 0;
            out.parts.push_back(seg);
            out.real.push_back(real);
        }
        raw += "/";
    }
    return out;
}

// 關 fd 的持有者（最後一份 Dir 不用了就關）
static std::shared_ptr<const int> owned(int fd) {
    return std::shared_ptr<const int>(new int(fd), [](const int* p) {
        close(*p);
        delete p;
    });
}

std::optional<Dir> open_dir(const Dir& base, const std::string& rel) {
    int fd = openat(base.fd, rel.c_str(), O_PATH | O_DIRECTORY | O_CLOEXEC);
    if (fd < 0) {
        return std::nullopt;
    }
    Dir out;
    out.fd = fd;
    out.own = owned(fd);
    out.shown = shown_walk(base.shown, base.fd, rel);
    out.id = id_at(fd, "");
    return out;
}

Dir cwd_dir() {
    Dir out;
    out.shown = shown_cwd();
    out.fd = open(".", O_PATH | O_DIRECTORY | O_CLOEXEC);
    if (out.fd < 0) {
        throw Error{code::Internal, std::string("cannot open the current directory: ") + std::strerror(errno)};
    }
    out.own = owned(out.fd);
    out.id = id_at(out.fd, "");
    return out;
}

std::string dirname(const std::string& path) {
    size_t slash = path.rfind('/');
    if (slash == std::string::npos) {
        return "";
    }
    std::string d = path.substr(0, slash + 1);
    while (d.size() > 1 && d.ends_with('/')) {
        d.pop_back();
    }
    return d;
}

std::string join(const std::string& a, const std::string& b) {
    if (b.starts_with('/') || a.empty()) {
        return b;
    }
    if (a.ends_with('/')) {
        return a + b;
    }
    return a + "/" + b;
}

std::optional<std::string> read_file(const std::string& path, int& errno_out, int dirfd) {
    int fd = openat(dirfd, path.c_str(), O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        errno_out = errno;
        return std::nullopt;
    }
    std::string text;
    char buf[65536];
    while (true) {
        ssize_t n = read(fd, buf, sizeof buf);
        if (n < 0 && errno == EINTR) {
            continue;
        }
        if (n < 0) {
            errno_out = errno;   // 例如它是個資料夾（EISDIR）
            close(fd);
            return std::nullopt;
        }
        if (n == 0) {
            break;
        }
        text.append(buf, (size_t)n);
    }
    close(fd);
    errno_out = 0;
    return text;
}

Spec split_hash(const std::string& spec) {
    size_t hash = spec.find('#');
    if (hash == std::string::npos) {
        return Spec{spec, ""};
    }
    std::string pointer = spec.substr(hash + 1);
    if (!pointer.starts_with('/')) {
        throw Error{code::CfgBad, "address must be FILE#/POINTER (# must be followed by /): " + spec};
    }
    return Spec{spec.substr(0, hash), pointer};
}

}  // namespace aos
