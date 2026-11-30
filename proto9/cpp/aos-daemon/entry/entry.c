// entry.c：aos-daemon 擺在自己目錄裡的入口（.aos/exec、procs/<名>/.aos/exec）——在呼叫者的天空裡、用呼叫者的身分跑，照旁邊的 ctl 起 CMD、交出 stdin/stdout/stderr、等它結束、傳回退出碼（靜態連結，不靠直譯器與函式庫；T3，11-30）。
//
// Usage: <entry> CMD [ARGS...]
//   In the daemon's directory (K/.aos/exec, K has ctl): start CMD as a top-level proc
//     (ctl "start -json", config = the daemon's exec_template or the file named by $AOS_EXEC_CONFIG).
//   In procs/NAME/.aos/exec: start CMD inside proc NAME (ctl "start -in NAME -json"; it takes NAME's ns;
//     $AOS_EXEC_CONFIG, when set, gives the other keys).
//   Foreground: CMD gets this process's stdin, stdout and stderr (handed to the daemon over .aos/entry/stdio);
//   the entry waits for "exit NAME" on events, then "forget -k NAME".
//   Exit: CMD's code; 128+N when it was killed by signal N; 125 when nothing was started (reason on stderr).
//   SIGINT, SIGTERM, SIGHUP, SIGQUIT are passed on with "kill NAME SIG".
// It finds the daemon's directory from where it lies (the folder of argv[0], or the current folder when argv[0]
// has no "/", which is how aos-exec runs it), so it only ever talks to the ctl next to it.
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/random.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/un.h>
#include <time.h>
#include <unistd.h>

#define NOTHING_STARTED 125
#define MAX_LINE 131072            /* ctl: one write, at most 128 KiB with the newline */
#define SEARCH "/usr/local/bin:/usr/bin:/bin"

static const char* PROG = "aos-daemon entry";
static int ROOT = -1;              /* the daemon's directory */
static char NAME[96];              /* the proc this run starts */
static volatile sig_atomic_t GOT = 0;

static void say(const char* kind, const char* fmt, va_list ap) {
    char buf[4096];
    int n = snprintf(buf, sizeof buf, "%s: %s: ", PROG, kind);
    if (n < 0) return;
    vsnprintf(buf + n, sizeof buf - (size_t)n - 1, fmt, ap);
    size_t l = strlen(buf);
    buf[l++] = '\n';
    if (write(2, buf, l) < 0) {}
}

static void die(const char* fmt, ...) {
    va_list ap;
    va_start(ap, fmt);
    say("error", fmt, ap);
    va_end(ap);
    _exit(NOTHING_STARTED);
}

static void note(const char* fmt, ...) {
    va_list ap;
    va_start(ap, fmt);
    say("note", fmt, ap);
    va_end(ap);
}

/* ---------- a growing string ---------- */
typedef struct {
    char* p;
    size_t n, cap;
} Buf;

static void put(Buf* b, const char* s, size_t n) {
    if (b->n + n + 1 > b->cap) {
        size_t c = b->cap ? b->cap : 256;
        while (b->n + n + 1 > c) c *= 2;
        char* q = realloc(b->p, c);
        if (!q) die("out of memory");
        b->p = q;
        b->cap = c;
    }
    memcpy(b->p + b->n, s, n);
    b->n += n;
    b->p[b->n] = 0;
}
static void puts_(Buf* b, const char* s) { put(b, s, strlen(s)); }

/* a JSON string literal; bytes >= 0x80 are copied as they are (the daemon's parser checks UTF-8) */
static void put_json_str(Buf* b, const char* s) {
    puts_(b, "\"");
    for (; *s; ++s) {
        unsigned char c = (unsigned char)*s;
        char e[8];
        if (c == '"' || c == '\\') {
            e[0] = '\\';
            e[1] = (char)c;
            put(b, e, 2);
        } else if (c < 0x20) {
            snprintf(e, sizeof e, "\\u%04x", c);
            puts_(b, e);
        } else {
            put(b, (const char*)&c, 1);
        }
    }
    puts_(b, "\"");
}

/* ---------- small file helpers (all relative to a directory fd) ---------- */
static int exists_at(int dir, const char* rel) { return faccessat(dir, rel, F_OK, AT_SYMLINK_NOFOLLOW) == 0; }

/* the whole file into b (at most max bytes); 0 ok, else errno */
static int read_all(int dir, const char* rel, Buf* b, size_t max) {
    int fd = openat(dir, rel, O_RDONLY | O_CLOEXEC);
    if (fd < 0) return errno;
    char tmp[8192];
    for (;;) {
        ssize_t r = read(fd, tmp, sizeof tmp);
        if (r < 0 && errno == EINTR) continue;
        if (r < 0) {
            int e = errno;
            close(fd);
            return e;
        }
        if (r == 0) break;
        put(b, tmp, (size_t)r);
        if (b->n > max) {
            close(fd);
            return EFBIG;
        }
    }
    close(fd);
    return 0;
}

/* JSON text without the white space outside strings (a template written over several lines is fine; ctl takes one line) */
static void squeeze(const Buf* in, Buf* out) {
    int str = 0, esc = 0;
    for (size_t i = 0; i < in->n; ++i) {
        char c = in->p[i];
        if (str) {
            put(out, &c, 1);
            if (esc) esc = 0;
            else if (c == '\\') esc = 1;
            else if (c == '"') str = 0;
        } else if (c == ' ' || c == '\t' || c == '\n' || c == '\r') {
            continue;
        } else {
            if (c == '"') str = 1;
            put(out, &c, 1);
        }
    }
}

/* ---------- ctl ---------- */
static void sleep_ms(long ms) {
    struct timespec t = {ms / 1000, (ms % 1000) * 1000000L};
    while (nanosleep(&t, &t) != 0 && errno == EINTR) {}
}

/* the daemon's aos_ctl_error line from status (after a refused write), or "?" */
static void ctl_error(char* out, size_t n) {
    Buf b = {0};
    snprintf(out, n, "?");
    if (read_all(ROOT, "status", &b, 1 << 20) != 0 || !b.p) return;
    const char* k = "\naos_ctl_error: ";
    char* p = strstr(b.p, k);
    if (p) {
        p += strlen(k);
        char* e = strchr(p, '\n');
        if (e) *e = 0;
        snprintf(out, n, "%s", p);
    }
    free(b.p);
}

/* one command, one write; EBUSY (another writer holds ctl) is tried again for up to 2 s. 0 or errno */
static int ctl(const char* line, size_t len) {
    for (int i = 0;; ++i) {
        int fd = openat(ROOT, "ctl", O_WRONLY | O_CLOEXEC);
        int e = 0;
        if (fd < 0) {
            e = errno;
        } else {
            ssize_t w = write(fd, line, len);
            if (w < 0) e = errno;
            else if ((size_t)w != len) e = EIO;
            close(fd);
        }
        if (e != EBUSY || i >= 400) return e;
        sleep_ms(5);
    }
}

static int ctl_str(const char* fmt, ...) {
    char line[256];
    va_list ap;
    va_start(ap, fmt);
    int n = vsnprintf(line, sizeof line, fmt, ap);
    va_end(ap);
    if (n < 0 || (size_t)n >= sizeof line) return EINVAL;
    return ctl(line, (size_t)n);
}

/* ---------- where am I ---------- */
static int open_dir_of(const char* a0) {
    const char* slash = strrchr(a0, '/');
    char dir[4096];
    if (!slash) snprintf(dir, sizeof dir, ".");
    else if (slash == a0) snprintf(dir, sizeof dir, "/");
    else snprintf(dir, sizeof dir, "%.*s", (int)(slash - a0), a0);
    int d = open(dir, O_PATH | O_DIRECTORY | O_CLOEXEC);
    if (d < 0) die("cannot open the folder I was run from (%s): %s", dir, strerror(errno));
    struct stat me, there;
    if (fstatat(d, "exec", &there, 0) != 0)
        die("there is no exec in %s, the folder of argv[0] (%s); run me by my path, or through aos-exec", dir, a0);
    /* when /proc is there, make sure that exec is me (argv[0] can be anything); without /proc trust argv[0] */
    if (stat("/proc/self/exe", &me) == 0 && (me.st_dev != there.st_dev || me.st_ino != there.st_ino))
        die("%s/exec is not the file that is running (argv[0] %s); run me by my path, or through aos-exec", dir, a0);
    return d;
}

/* "ns: N" from a procs/<name>/uid file; -1 when unreadable */
static int read_ns_uid(int k) {
    Buf b = {0};
    int uid = -1;
    if (read_all(k, "uid", &b, 4096) == 0 && b.p && strncmp(b.p, "ns: ", 4) == 0) uid = atoi(b.p + 4);
    free(b.p);
    return uid;
}

/* ---------- handing stdin/stdout/stderr to the daemon ---------- */
/* returns the connection: it stays open until the start is answered (the daemon drops the fds when it closes) */
static int hand_over(char* token, size_t tn) {
    int s = socket(AF_UNIX, SOCK_SEQPACKET | SOCK_CLOEXEC, 0);
    if (s < 0) die("socket: %s", strerror(errno));
    struct sockaddr_un a;
    memset(&a, 0, sizeof a);
    a.sun_family = AF_UNIX;
    /* relative to the daemon's directory (the current folder now): short, and the same in every sky */
    snprintf(a.sun_path, sizeof a.sun_path, ".aos/entry/stdio");
    if (connect(s, (struct sockaddr*)&a, sizeof a) != 0)
        die("cannot reach the daemon's .aos/entry/stdio: %s", strerror(errno));
    struct timeval tv = {5, 0};
    setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof tv);
    int fds[3] = {0, 1, 2};
    char cbuf[CMSG_SPACE(sizeof fds)];
    memset(cbuf, 0, sizeof cbuf);
    struct iovec io = {(void*)"stdio", 5};
    struct msghdr m;
    memset(&m, 0, sizeof m);
    m.msg_iov = &io;
    m.msg_iovlen = 1;
    m.msg_control = cbuf;
    m.msg_controllen = sizeof cbuf;
    struct cmsghdr* c = CMSG_FIRSTHDR(&m);
    c->cmsg_level = SOL_SOCKET;
    c->cmsg_type = SCM_RIGHTS;
    c->cmsg_len = CMSG_LEN(sizeof fds);
    memcpy(CMSG_DATA(c), fds, sizeof fds);
    if (sendmsg(s, &m, MSG_NOSIGNAL) < 0) die("cannot hand stdin/stdout/stderr to the daemon: %s", strerror(errno));
    char rep[256];
    ssize_t r;
    do r = recv(s, rep, sizeof rep - 1, 0);
    while (r < 0 && errno == EINTR);
    if (r <= 0) die("no answer from the daemon's .aos/entry/stdio: %s", r == 0 ? "closed" : strerror(errno));
    rep[r] = 0;
    char* nl = strchr(rep, '\n');
    if (nl) *nl = 0;
    if (strncmp(rep, "ok ", 3) != 0) die("the daemon did not take stdin/stdout/stderr: %s", strncmp(rep, "error ", 6) == 0 ? rep + 6 : rep);
    const char* t = rep + 3;
    size_t tl = strspn(t, "0123456789abcdef");
    if (tl != 32 || t[tl] || tn <= tl) die("the daemon's .aos/entry/stdio gave a token that is not 32 hex digits");
    memcpy(token, t, tl + 1);
    return s;
}

/* ---------- waiting ---------- */
static void on_signal(int sig) { GOT = sig; }

/* "code N" / "signal N SIG" -> exit code of this run; -1 when not one of those */
static int code_of(const char* s) {
    if (strncmp(s, "code ", 5) == 0) return atoi(s + 5) & 0xff;
    if (strncmp(s, "signal ", 7) == 0) return 128 + atoi(s + 7);
    return -1;
}

/* procs/NAME/exit when NAME is dead (after a "lost" line); -1 when still alive */
static int code_from_files(void) {
    char rel[160];
    Buf b = {0};
    snprintf(rel, sizeof rel, "procs/%s/state", NAME);
    if (read_all(ROOT, rel, &b, 4096) != 0 || !b.p) die("lost events, and cannot read %s: the daemon forgot %s?", rel, NAME);
    int dead = strncmp(b.p, "dead", 4) == 0;
    free(b.p);
    if (!dead) return -1;
    b = (Buf){0};
    snprintf(rel, sizeof rel, "procs/%s/exit", NAME);
    if (read_all(ROOT, rel, &b, 4096) != 0 || !b.p) die("cannot read %s", rel);
    int c = code_of(b.p);
    free(b.p);
    return c < 0 ? NOTHING_STARTED : c;
}

/* reads events until "exit NAME ..."; returns the exit code. The forwarded signals stay blocked except inside ppoll,
   so one that comes between the check and the wait is not left waiting for the next event */
static int wait_exit(int ev, const sigset_t* open_mask) {
    char key[160];
    snprintf(key, sizeof key, "exit %s pid ", NAME);
    Buf line = {0};
    char buf[8192];
    for (;;) {
        if (GOT) {
            int sig = GOT;
            GOT = 0;
            int e = ctl_str("kill %s %d\n", NAME, sig);
            if (e && e != EINVAL) note("could not pass signal %d on to %s: %s", sig, NAME, strerror(e));
        }
        struct pollfd pf = {ev, POLLIN, 0};
        if (ppoll(&pf, 1, NULL, open_mask) < 0) {
            if (errno == EINTR) continue;
            die("waiting on the daemon's events: %s (%s may still be running)", strerror(errno), NAME);
        }
        ssize_t r = read(ev, buf, sizeof buf);
        if (r < 0 && errno == EINTR) continue;
        if (r < 0) die("reading the daemon's events: %s (%s may still be running)", strerror(errno), NAME);
        if (r == 0) die("the daemon's events ended (the daemon is exiting) while %s was running", NAME);
        for (ssize_t i = 0; i < r; ++i) {
            if (buf[i] != '\n') {
                put(&line, &buf[i], 1);
                continue;
            }
            /* "<seq> <time> <event>" or "lost A..B" */
            char* p = line.p ? line.p : (char*)"";
            if (strncmp(p, "lost ", 5) == 0) {
                int c = code_from_files();
                if (c >= 0) return c;
            } else {
                char* sp = strchr(p, ' ');
                sp = sp ? strchr(sp + 1, ' ') : NULL;
                if (sp && strncmp(sp + 1, key, strlen(key)) == 0) {
                    char* rest = strchr(sp + 1 + strlen(key), ' ');
                    int c = rest ? code_of(rest + 1) : -1;
                    return c < 0 ? NOTHING_STARTED : c;
                }
            }
            line.n = 0;
            if (line.p) line.p[0] = 0;
        }
    }
}

static const char* const USAGE =
    "usage: <this entry> CMD [ARGS...]\n"
    "aos-daemon's entry: in the daemon's directory it starts CMD as a top-level proc (config: the daemon's\n"
    "exec_template, or the file named by $AOS_EXEC_CONFIG); in procs/NAME/ it starts CMD inside NAME.\n"
    "Foreground: CMD gets your stdin, stdout and stderr; exit = CMD's code, 128+N for signal N,\n"
    "125 = nothing was started. CMD: an absolute path in the proc's ns, or a bare name looked up in\n" SEARCH " here.\n";

int main(int argc, char** argv) {
    if (argc < 2) die("no CMD\n%s", USAGE);
    if (!strcmp(argv[1], "-h") || !strcmp(argv[1], "--help")) {
        if (write(1, USAGE, strlen(USAGE)) < 0) {}
        return 0;
    }
    /* stdin/stdout/stderr must be open to be handed over */
    for (int fd = 0; fd < 3; ++fd)
        if (fcntl(fd, F_GETFD) < 0) {
            int n = open("/dev/null", O_RDWR);
            if (n != fd) die("fd %d is closed and /dev/null cannot take its place", fd);
        }

    /* 1. where: the daemon's directory, or procs/<name>/ in it */
    int d = open_dir_of(argv[0]);
    int k = openat(d, "..", O_PATH | O_DIRECTORY | O_CLOEXEC);
    if (k < 0) die("cannot open the folder above my own: %s", strerror(errno));
    close(d);
    char parent[80] = "";
    int parent_uid = -1;
    if (exists_at(k, "ctl") && exists_at(k, ".aos/interfaces/aos/ctl/kind")) {
        ROOT = k;
    } else if (exists_at(k, ".aos/interfaces/aos/proc") && exists_at(k, "name")) {
        Buf b = {0};
        if (read_all(k, "name", &b, 128) != 0 || !b.p) die("cannot read the name of the proc I belong to");
        char* nl = strchr(b.p, '\n');
        if (nl) *nl = 0;
        snprintf(parent, sizeof parent, "%s", b.p);
        free(b.p);
        parent_uid = read_ns_uid(k);
        ROOT = openat(k, "../..", O_PATH | O_DIRECTORY | O_CLOEXEC);
        if (ROOT < 0 || !exists_at(ROOT, "ctl") || !exists_at(ROOT, ".aos/interfaces/aos/ctl/kind"))
            die("procs/%s/ is not inside a daemon's directory (no ctl two levels up); nothing started", parent);
        close(k);
    } else {
        die("the folder above me is neither a daemon's directory (no ctl, no .aos/interfaces/aos/ctl) nor one of its "
            "procs/<name>/ folders; nothing started");
    }

    /* 2. CMD */
    const char* cmd = argv[1];
    char found[4096];
    if (strchr(cmd, '/')) {
        if (cmd[0] != '/') die("CMD %s: give an absolute path (as seen inside the proc) or a bare name", cmd);
    } else {
        const char* p = SEARCH;
        int ok = 0;
        while (*p && !ok) {
            const char* e = strchr(p, ':');
            size_t l = e ? (size_t)(e - p) : strlen(p);
            snprintf(found, sizeof found, "%.*s/%s", (int)l, p, cmd);
            ok = access(found, X_OK) == 0;
            p += l + (e ? 1 : 0);
        }
        if (!ok) die("CMD %s is not in " SEARCH " (looked up here, where the entry runs); give an absolute path", cmd);
        cmd = found;
    }

    /* 3. the config around CMD */
    Buf raw = {0}, tpl = {0};
    const char* cf = getenv("AOS_EXEC_CONFIG");
    if (cf && *cf) {
        int e = read_all(AT_FDCWD, cf, &raw, MAX_LINE);
        if (e) die("AOS_EXEC_CONFIG %s: %s", cf, e == EFBIG ? "more than 128 KiB" : strerror(e));
    } else if (!parent[0]) {
        int e = read_all(ROOT, ".aos/entry/template.json", &raw, MAX_LINE);
        if (e == ENOENT)
            die("this daemon has no template for top-level procs (\"exec_template\" in its daemon config) and "
                "AOS_EXEC_CONFIG is not set; nothing started");
        if (e) die("cannot read the daemon's .aos/entry/template.json: %s", strerror(e));
    } else {
        puts_(&raw, "{}");
    }
    squeeze(&raw, &tpl);
    if (tpl.n < 2 || tpl.p[0] != '{' || tpl.p[tpl.n - 1] != '}')
        die("%s is not one JSON object", cf && *cf ? cf : "the template");

    unsigned int rnd = 0;
    if (getrandom(&rnd, sizeof rnd, 0) != (ssize_t)sizeof rnd) rnd = (unsigned int)time(NULL) ^ (unsigned int)getpid();
    snprintf(NAME, sizeof NAME, "exec-%d-%08x", (int)getpid(), rnd);

    /* 4. hand stdin/stdout/stderr over, get a token (the socket path is relative to the daemon's directory) */
    if (fchdir(ROOT) != 0) die("cannot enter the daemon's directory: %s", strerror(errno));
    char token[80];
    int held = hand_over(token, sizeof token);

    Buf line = {0};
    puts_(&line, "start ");
    if (parent[0]) {
        puts_(&line, "-in ");
        puts_(&line, parent);
        puts_(&line, " ");
    }
    puts_(&line, "-json {\"name\":");
    put_json_str(&line, NAME);
    puts_(&line, ",\"argv\":[");
    put_json_str(&line, cmd);
    for (int i = 2; i < argc; ++i) {
        puts_(&line, ",");
        put_json_str(&line, argv[i]);
    }
    puts_(&line, "],\"stdio\":");
    put_json_str(&line, token);
    if (parent[0] && !(cf && *cf) && parent_uid > 0) {   /* inside a proc that runs as uid N: the child too */
        char u[32];
        snprintf(u, sizeof u, ",\"uid\":%d", parent_uid);
        puts_(&line, u);
    }
    if (tpl.n > 2) puts_(&line, ",");
    put(&line, tpl.p + 1, tpl.n - 1);   /* the template's keys and its closing brace */
    puts_(&line, "\n");
    if (line.n > MAX_LINE) die("the start command would be %zu bytes (ctl takes at most %d in one write)", line.n, MAX_LINE);

    /* 5. events first (so the exit line cannot be missed), then start */
    int ev = openat(ROOT, "events", O_RDONLY | O_CLOEXEC);
    if (ev < 0)
        die("cannot open the daemon's events: %s%s", strerror(errno),
            errno == EBUSY ? " (16 readers already; try again later)" : "");
    sigset_t all, old;
    sigemptyset(&all);
    int fw[] = {SIGINT, SIGTERM, SIGHUP, SIGQUIT};
    for (size_t i = 0; i < sizeof fw / sizeof fw[0]; ++i) sigaddset(&all, fw[i]);
    sigprocmask(SIG_BLOCK, &all, &old);   /* a signal during the start is passed on after it */
    struct sigaction sa;
    memset(&sa, 0, sizeof sa);
    sa.sa_handler = on_signal;   /* no SA_RESTART: the read on events wakes up */
    for (size_t i = 0; i < sizeof fw / sizeof fw[0]; ++i) sigaction(fw[i], &sa, NULL);
    signal(SIGPIPE, SIG_IGN);
    int e = ctl(line.p, line.n);
    close(held);   /* the start took the fds, or was refused: either way the daemon need not keep them */
    if (e) {
        char why[2048];
        ctl_error(why, sizeof why);
        die("the daemon refused (%s): %s", strerror(e), why);
    }

    /* 6. wait (signals open only inside ppoll), clean up */
    int code = wait_exit(ev, &old);
    close(ev);
    e = ctl_str("forget -k %s\n", NAME);
    if (e) {
        char why[2048];
        ctl_error(why, sizeof why);
        note("forget -k %s: %s: %s", NAME, strerror(e), why);
    }
    return code;
}
