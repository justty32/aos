// entry.c：aos-daemon 擺在自己目錄裡的入口（.aos/kernel/exec、procs/<名>/.aos/kernel/exec；舊名 .aos/exec 這一版還擺）——在呼叫者的天空裡、用呼叫者的身分跑，照旁邊的 ctl 起 CMD、交出 stdin/stdout/stderr、等它結束、傳回退出碼（靜態連結，不靠直譯器與函式庫；T3，11-30）。
//
// Usage: <entry> CMD [ARGS...]
//   In the daemon's directory (K/.aos/kernel/exec, K has ctl): start CMD as a top-level proc
//     (ctl "start -json", config = the daemon's exec_template or the file named by $AOS_EXEC_CONFIG).
//   In procs/NAME/.aos/kernel/exec: start CMD inside proc NAME (ctl "start -in NAME -json"; it takes NAME's ns;
//     $AOS_EXEC_CONFIG, when set, gives the other keys).
//   Foreground: CMD gets this process's stdin, stdout and stderr (handed to the daemon over .aos/entry/stdio);
//   the entry waits for "exit NAME" on events, then "forget -k NAME".
//   Terminals, sockets and /dev/null (zero, full, random, urandom) are handed over as they are. Regular files, pipes,
//   FIFOs, block devices and other character devices are relayed: the daemon makes a pipe, CMD gets one end and the
//   entry copies between the other end and the caller's fd (review M1, 11-30: through /proc/self/fd/N a proc could
//   open the caller's file or pipe again with more access than the fd gives; opened that way the daemon's pipe is only
//   that pipe again. Review 2: a socket pair, used before, broke /dev/stdout and SIGPIPE). When stdin is a regular file,
//   what CMD did not read is given back (the file position is moved back), so `while read` loops keep working.
//   A stream open the wrong way round (stdin write-only, stdout or stderr read-only) is not relayed: CMD gets /dev/full
//   (stdin) or /dev/null (stdout, stderr) opened the same way, so it fails with EBADF only when it reads or writes there.
//   Exit: CMD's code; 128+N when it was killed by signal N, or when the entry got signal N while it was still copying
//   CMD's output (a note says so); 1 when CMD exited 0 but a read or write on the caller's fd failed (a note says which);
//   125 when nothing was started (reason on stderr).
//   SIGINT, SIGTERM, SIGHUP, SIGQUIT are passed on with "kill NAME SIG".
// It finds the daemon's directory from where it lies (the folder of argv[0], or the current folder when argv[0]
// has no "/", which is how aos-exec runs it), so it only ever talks to the ctl next to it. That folder is K/.aos/kernel
// (12-01) or, this version only, the old K/.aos (the daemon serves the same entry as .aos/exec too).
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <linux/kcmp.h>
#include <sys/ioctl.h>
#include <sys/random.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/sysmacros.h>
#include <sys/un.h>
#include <time.h>
#include <unistd.h>

#define NOTHING_STARTED 125
#define MAX_LINE 131072            /* ctl: one write, at most 128 KiB with the newline */
#define SEARCH "/usr/local/bin:/usr/bin:/bin"
#define CTL_DECL ".aos/decl/aos/ctl/file/path"   /* the daemon's ctl declaration (12-01 shape, no kind file) */
/* what the daemon's .aos/decl/aos/ctl/file/{path,busy,error} say ("ctl", "EBUSY", "status aos_ctl_error"), written
   in here, not read from there: the entry test checks these against the daemon's three files (12-01 review L6) */
#define CTL_PATH "ctl"
#define CTL_BUSY EBUSY
#define CTL_ERROR_FILE "status"
#define CTL_ERROR_KEY "aos_ctl_error"

static const char* PROG = "aos-daemon entry";
static int ROOT = -1;              /* the daemon's directory */
static char NAME[96];              /* the proc this run starts */
static volatile sig_atomic_t GOT = 0;
static sigset_t FWD;               /* the signals passed on to CMD: blocked except inside ppoll */
static sigset_t TAKE;              /* FWD less those the caller had blocked when it started us: take_pending takes only
                                      these (ppoll keeps the caller's blocked ones blocked, so they are never passed on) */
static struct stat ME;             /* the running file (/proc/self/exe); ME_OK = 0 when there is no /proc */
static int ME_OK = 0;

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
    if (read_all(ROOT, CTL_ERROR_FILE, &b, 1 << 20) != 0 || !b.p) return;
    const char* k = "\n" CTL_ERROR_KEY ": ";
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
        int fd = openat(ROOT, CTL_PATH, O_WRONLY | O_CLOEXEC);
        int e = 0;
        if (fd < 0) {
            e = errno;
        } else {
            ssize_t w = write(fd, line, len);
            if (w < 0) e = errno;
            else if ((size_t)w != len) e = EIO;
            close(fd);
        }
        if (e != CTL_BUSY || i >= 400) return e;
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
    struct stat there;
    /* not following a symlink: a folder of someone else's whose .aos/kernel/exec points at the real entry is not the daemon's
       (review L4, 11-30) */
    if (fstatat(d, "exec", &there, AT_SYMLINK_NOFOLLOW) != 0)
        die("there is no exec in %s, the folder of argv[0] (%s); run me by my path, or through aos-exec", dir, a0);
    if (S_ISLNK(there.st_mode))
        die("%s/exec is a symlink; run the daemon's entry by its own path (in the daemon's directory), or through aos-exec", dir);
    /* when /proc is there, make sure that exec is me (argv[0] can be anything); without /proc trust argv[0] */
    ME_OK = stat("/proc/self/exe", &ME) == 0;
    if (ME_OK && (ME.st_dev != there.st_dev || ME.st_ino != there.st_ino))
        die("%s/exec is not the file that is running (argv[0] %s); run me by my path, or through aos-exec", dir, a0);
    return d;
}

/* d = the folder I lie in: K/.aos/kernel (12-01), or the old K/.aos (kept for this version only; the daemon serves
   the same entry as .aos/exec too). Which one is told by the folder itself, not by argv[0]: d is the "kernel" in the
   folder above it, or the ".aos". Returns K (O_PATH) */
static int above_kernel_dir(int d) {
    struct stat me, x, u, a;
    if (fstat(d, &me) != 0) die("cannot stat the folder I was run from: %s", strerror(errno));
    int up = openat(d, "..", O_PATH | O_DIRECTORY | O_CLOEXEC);
    if (up < 0) die("cannot open the folder above my own: %s", strerror(errno));
    if (fstatat(up, "kernel", &x, AT_SYMLINK_NOFOLLOW) == 0 && x.st_dev == me.st_dev && x.st_ino == me.st_ino) {
        int k = openat(up, "..", O_PATH | O_DIRECTORY | O_CLOEXEC);
        if (k < 0) die("cannot open the folder above .aos: %s", strerror(errno));
        /* and the folder above "kernel" is the ".aos" in K (not K/<any name>/kernel/exec), like the old place below */
        if (fstat(up, &u) != 0 || fstatat(k, ".aos", &a, AT_SYMLINK_NOFOLLOW) != 0 || a.st_dev != u.st_dev ||
            a.st_ino != u.st_ino)
            die("I am not at K/.aos/kernel/exec (nor at the old K/.aos/exec); nothing started");
        close(up);
        return k;
    }
    /* the old place K/.aos/exec: only this version (README, "the old names") */
    if (fstatat(up, ".aos", &x, AT_SYMLINK_NOFOLLOW) == 0 && x.st_dev == me.st_dev && x.st_ino == me.st_ino) return up;
    die("I am not at K/.aos/kernel/exec (nor at the old K/.aos/exec); nothing started");
    return -1;
}

/* "ns: N" from a procs/<name>/uid file; -1 when unreadable */
static int read_ns_uid(int k) {
    Buf b = {0};
    int uid = -1;
    if (read_all(k, "uid", &b, 4096) == 0 && b.p && strncmp(b.p, "ns: ", 4) == 0) uid = atoi(b.p + 4);
    free(b.p);
    return uid;
}

/* ---------- relaying files and pipes (review M1; review 2, 11-30: through pipes the daemon makes) ---------- */
#define RBUF 65536
typedef struct {
    int on;          /* this stream is relayed */
    int in;          /* 1: stdin (caller's fd 0 -> pipe), 0: stdout/stderr (pipe -> caller's fd) */
    int src, dst;    /* read from / write to (-1 once closed) */
    int peer;        /* stdin from a regular file: a copy of the pipe's read end (FIONREAD: what CMD has not read); else -1 */
    int dst_whole;   /* dst is a regular file or a block device: write all at once (it does not block on space) */
    int done;
    long long total; /* stdin: bytes read from the caller so far */
    long long owed;  /* stdout/stderr when CMD has exited: bytes that were in the pipe then (copied with no time limit) */
    char* buf;
    size_t off, len;
} Relay;
static Relay RL[3];
static int SPEC[3];          /* per stream: 0 = hand the fd over as it is, 1 = relay through a pipe, 2 = stderr on stdout's pipe */
static int HAND[3] = {0, 1, 2}; /* per stream given as fd: the fd sent to the daemon (the caller's, or a stand-in: review 3, L2) */
static int IOERR = 0;        /* a read or a write on the caller's fd failed (review 2, L-a) */
static const char* const STREAM[3] = {"stdin", "stdout", "stderr"};

/* 1 = relay this fd; 0 = hand it over as it is (terminals, sockets, /dev/null and its kin; also what the daemon
   refuses anyway, such as directories and O_PATH, so that its reason is the one shown) */
static int to_relay(int fd) {
    struct stat st;
    if (fstat(fd, &st) != 0) return 0;
    int fl = fcntl(fd, F_GETFL);
    if (fl >= 0 && (fl & O_PATH)) return 0;
    if (S_ISSOCK(st.st_mode)) return 0;
    if (S_ISCHR(st.st_mode)) {
        if (isatty(fd)) return 0;
        unsigned ma = major(st.st_rdev), mi = minor(st.st_rdev);
        return !(ma == 1 && (mi == 3 || mi == 5 || mi == 7 || mi == 8 || mi == 9));
    }
    return S_ISREG(st.st_mode) || S_ISFIFO(st.st_mode) || S_ISBLK(st.st_mode);
}

static int is_reg(int fd) {
    struct stat st;
    return fstat(fd, &st) == 0 && S_ISREG(st.st_mode);
}

static int whole_writes(int fd) {
    struct stat st;
    return fstat(fd, &st) == 0 && (S_ISREG(st.st_mode) || S_ISBLK(st.st_mode));
}

/* `>> f 2>> f`: stdout and stderr are two opens of the same regular file, both appending, with the same flags. Every
   write goes to the end of the file through either, so one pipe for both keeps CMD's order and writes the same bytes
   (review 2, L-c; only fd 2's own file position is not moved, which appending writes do not use) */
static int same_append(void) {
    struct stat a, b;
    int fa = fcntl(1, F_GETFL), fb = fcntl(2, F_GETFL);
    return fa >= 0 && fa == fb && (fa & O_APPEND) && fstat(1, &a) == 0 && fstat(2, &b) == 0 && S_ISREG(a.st_mode) &&
           S_ISREG(b.st_mode) && a.st_dev == b.st_dev && a.st_ino == b.st_ino;
}

/* review 3, L2: a stream the caller opened the wrong way round (stdin write-only, `0>f`; stdout or stderr read-only,
   `1<f`) is not relayed: CMD gets a stand-in opened the same way, so a read on its stdin or a write on its stdout fails with
   EBADF as it does natively, and only when CMD tries (`true 0>f` exits 0, `cat 0>f` gets EBADF and exits 1). Stand-ins:
   stdin /dev/full write-only (a write on fd 0 fails with ENOSPC; natively it would go into the file), stdout and stderr
   /dev/null read-only (a read gets EOF; natively it would read the file). Returns the stand-in, or -1 to go on as usual */
static int stand_in(int i) {
    int fl = fcntl(i, F_GETFL);
    if (fl < 0 || !to_relay(i)) return -1;
    int mode = fl & O_ACCMODE;
    if (i == 0 ? mode != O_WRONLY : mode != O_RDONLY) return -1;
    int fd = open(i == 0 ? "/dev/full" : "/dev/null", (i == 0 ? O_WRONLY : O_RDONLY) | O_CLOEXEC);
    if (fd < 0) die("%s is open the wrong way round (%s) and %s cannot take its place: %s", STREAM[i],
                    i == 0 ? "write-only" : "read-only", i == 0 ? "/dev/full" : "/dev/null", strerror(errno));
    return fd;
}

/* which streams are relayed; stdout and stderr the same open file (`> f 2>&1`, by kcmp) or two appending opens of one
   file: one pipe for both, so their order stays as CMD wrote it */
static void relay_plan(void) {
    for (int i = 0; i < 3; ++i) {
        int s = stand_in(i);
        if (s >= 0) HAND[i] = s;
        SPEC[i] = s < 0 && to_relay(i);
    }
    if (SPEC[1] && SPEC[2] && (syscall(SYS_kcmp, getpid(), getpid(), KCMP_FILE, 1, 2) == 0 || same_append())) SPEC[2] = 2;
}

/* the daemon's pipe ends (in stream order: stdin's write end and a copy of its read end, stdout's read end, stderr's
   read end) */
static void relay_take(const int* got) {
    int k = 0;
    for (int i = 0; i < 3; ++i) {
        if (SPEC[i] != 1) continue;
        Relay* x = &RL[i];
        x->on = 1;
        x->in = i == 0;
        x->peer = -1;
        x->buf = malloc(RBUF);
        if (!x->buf) die("out of memory");
        if (x->in) {
            x->src = 0;
            x->dst = got[k++];
            int rd = got[k++];
            if (is_reg(0)) x->peer = rd;
            else close(rd);
            fcntl(x->dst, F_SETFL, O_NONBLOCK);   /* our end only; the caller's fd keeps its flags (others may share it) */
        } else {
            x->src = got[k++];
            x->dst = i;
            x->dst_whole = whole_writes(i);
            fcntl(x->src, F_SETFL, O_NONBLOCK);
        }
    }
}

static void relay_finish(Relay* x) {
    x->done = 1;
    if (x->in) {
        /* CMD reads EOF (len is kept: what was not sent is given back) */
        if (x->dst >= 0) close(x->dst);
        x->dst = -1;
    } else {
        /* no reader left: CMD's next write gets SIGPIPE (EPIPE when it ignores it), as with the caller's own pipe */
        x->len = 0;
        if (x->src >= 0) close(x->src);
        x->src = -1;
    }
}

/* one step after poll said the side we wait on is ready */
static void relay_step(int i) {
    Relay* x = &RL[i];
    if (x->len == 0) {
        ssize_t k = read(x->src, x->buf, RBUF);
        if (k > 0) {
            x->off = 0;
            x->len = (size_t)k;
            if (x->in) x->total += k;
            else if (x->owed > 0) x->owed -= k;
        } else if (k == 0) {
            relay_finish(x);
        } else if (errno != EAGAIN && errno != EINTR) {
            /* EBADF: stdin cannot be read at all (stand_in() catches the usual case): CMD sees an empty input, no note */
            if (x->in && errno != EBADF) {
                note("reading the caller's stdin failed: %s; CMD sees the end of its input there", strerror(errno));
                IOERR = 1;
            }
            relay_finish(x);
        }
        return;
    }
    /* to a pipe: at most PIPE_BUF after POLLOUT, so a blocking pipe of the caller's does not block the entry */
    size_t n = x->in || x->dst_whole ? x->len : (x->len < 4096 ? x->len : 4096);
    ssize_t k = write(x->dst, x->buf + x->off, n);
    if (k > 0) {
        x->off += (size_t)k;
        x->len -= (size_t)k;
    } else if (k < 0 && errno != EAGAIN && errno != EINTR) {
        /* stdin: CMD closed it or ended (EPIPE). stdout/stderr: EPIPE = the caller's reader went away (as in a pipeline,
           nothing to say); any other error (ENOSPC, EFBIG, EIO) loses output, so say so and fail the run (review 2, L-a) */
        if (!x->in && errno != EPIPE) {
            note("writing %s of %s to the caller's fd failed: %s; the rest of it is dropped (CMD gets SIGPIPE or EPIPE when it "
                 "writes more)", STREAM[i], NAME, strerror(errno));
            IOERR = 1;
        }
        relay_finish(x);
    }
}

/* adds the relays' poll entries; which[] = the stream of each */
static int relay_poll(struct pollfd* pf, int* which, int only_out) {
    int n = 0;
    for (int i = 0; i < 3; ++i) {
        Relay* x = &RL[i];
        if (!x->on || x->done || (only_out && x->in)) continue;
        pf[n].fd = x->len ? x->dst : x->src;
        pf[n].events = x->len ? POLLOUT : POLLIN;
        pf[n].revents = 0;
        which[n++] = i;
    }
    return n;
}

/* CMD is gone: stdin stops; what it did not read of a regular file is given back (the file position moves back by what
   the entry still holds plus what is in the pipe, never by more than the entry read: CMD can write into its own stdin
   pipe through /proc/self/fd/0) */
static void relay_stop_stdin(void) {
    Relay* x = &RL[0];
    if (!x->on) return;
    if (x->peer >= 0) {
        int q = 0;
        long long back = (long long)x->len;
        if (ioctl(x->peer, FIONREAD, &q) == 0 && q > 0) back += q;
        if (back > x->total) back = x->total;
        if (back > 0 && lseek(0, (off_t)-back, SEEK_CUR) < 0)
            note("could not give back %lld unread bytes of stdin: %s", back, strerror(errno));
        close(x->peer);
        x->peer = -1;
    }
    if (!x->done) relay_finish(x);
}

static long ms_left(const struct timespec* end) {
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    return (long)(end->tv_sec - now.tv_sec) * 1000 + (end->tv_nsec - now.tv_nsec) / 1000000;
}

/* when ppoll returns ready fds it puts the old mask back without running the handler, even for a signal that came while
   it waited: the signal stays pending, and as long as some fd is ready at every ppoll it is never handled (12-01, seen on
   Linux 6.6; the same on every Linux). So the loops around ppoll take a pending one themselves, as the handler would:
   only after a ppoll that did not return EINTR (and once before the first), since a signal can be left pending only
   then -- one that comes while the signals are blocked is handled by the next ppoll, or left pending by it in turn
   (12-01 review L3: no extra system call on every round). Only TAKE, not FWD: a signal the caller had blocked stays
   pending and is never passed on, as before (12-01 review L2) */
static void take_pending(int* due) {
    if (!*due) return;
    *due = 0;
    if (GOT) return;
    struct timespec zero = {0, 0};
    int sig = sigtimedwait(&TAKE, NULL, &zero);
    if (sig > 0) GOT = sig;
}

/* CMD is gone (forget -k has killed what it left, when the proc has a cgroup): copy what is left of stdout/stderr until
   their pipes end. What was in the pipes when CMD had exited is copied with no time limit (the caller's reader may be
   slow, `| less`); anything more can only come from processes CMD left (no cgroup), and is copied for 2 s in all
   (review 2, L-d), then cut off with a note. Stops at once on a forwarded signal: returns that signal when output was
   still left to copy (review 3, L3), else 0 */
static int relay_drain(const sigset_t* open_mask) {
    for (int i = 1; i < 3; ++i) {
        Relay* x = &RL[i];
        int q = 0;
        if (x->on && !x->done && ioctl(x->src, FIONREAD, &q) == 0 && q > 0) x->owed = q;
    }
    struct timespec end;
    clock_gettime(CLOCK_MONOTONIC, &end);
    end.tv_sec += 2;
    int due = 1;   /* take_pending: wait_exit's last ppoll may have left one */
    for (;;) {
        int open_ = 0;
        for (int i = 1; i < 3; ++i) open_ |= RL[i].on && !RL[i].done;
        if (!open_) return 0;
        take_pending(&due);
        if (GOT) return GOT;
        long left = ms_left(&end);
        struct pollfd pf[3];
        int which[3], n = 0, timed = 0;
        for (int i = 1; i < 3; ++i) {
            Relay* x = &RL[i];
            if (!x->on || x->done) continue;
            if (x->len == 0 && x->owed <= 0) {
                if (left <= 0) {
                    note("%s of %s: something it left (no cgroup to end it) still held it 2 s after %s exited; cut off (its "
                         "next write gets SIGPIPE or EPIPE)", STREAM[i], NAME, NAME);
                    relay_finish(x);
                    continue;
                }
                timed = 1;
            }
            pf[n].fd = x->len ? x->dst : x->src;
            pf[n].events = x->len ? POLLOUT : POLLIN;
            pf[n].revents = 0;
            which[n++] = i;
        }
        if (n == 0) return 0;
        struct timespec t = {left > 0 ? left / 1000 : 0, left > 0 ? (left % 1000) * 1000000L : 0};
        int r = ppoll(pf, (nfds_t)n, timed ? &t : NULL, open_mask);
        due = r >= 0;
        if (r < 0 && errno == EINTR) continue;
        if (r < 0) return 0;
        for (int j = 0; j < n; ++j)
            if (pf[j].revents) relay_step(which[j]);
    }
}

/* ---------- handing stdin/stdout/stderr to the daemon ---------- */
/* one reply from .aos/entry/stdio (fds in got[], *ng of them); the length or -1 with errno. ECONNRESET means the
   daemon closed with our message unread (it refused us at once); the reply is still queued, so read once more (review 2,
   L-e) */
static ssize_t get_reply(int s, char* rep, size_t n, int* got, int* ng, int flags) {
    for (int tries = 0;; ++tries) {
        char cbuf[CMSG_SPACE(sizeof(int) * 4)];
        struct iovec io = {rep, n - 1};
        struct msghdr m;
        memset(&m, 0, sizeof m);
        m.msg_iov = &io;
        m.msg_iovlen = 1;
        m.msg_control = cbuf;
        m.msg_controllen = sizeof cbuf;
        ssize_t r = recvmsg(s, &m, MSG_CMSG_CLOEXEC | flags);
        if (r < 0 && errno == EINTR) continue;
        if (r < 0 && errno == ECONNRESET && tries < 2) continue;
        if (r < 0) return r;
        *ng = 0;
        for (struct cmsghdr* h = CMSG_FIRSTHDR(&m); h; h = CMSG_NXTHDR(&m, h))
            if (h->cmsg_level == SOL_SOCKET && h->cmsg_type == SCM_RIGHTS) {
                int k = (int)((h->cmsg_len - CMSG_LEN(0)) / sizeof(int));
                for (int i = 0; i < k; ++i) {
                    int fd;
                    memcpy(&fd, CMSG_DATA(h) + (size_t)i * sizeof(int), sizeof fd);
                    if (*ng < 4) got[(*ng)++] = fd;
                    else close(fd);
                }
            }
        rep[r] = 0;
        char* nl = strchr(rep, '\n');
        if (nl) *nl = 0;
        return r;
    }
}

/* asks per stream for "fd" (sends that fd: terminals, sockets, /dev/null) or "pipe" (the daemon makes a pipe, keeps the
   proc's end and sends ours back; "pipe1" = stderr on stdout's pipe). Returns the connection: it stays open until the
   entry exits (the daemon drops the fds when it closes before the start; after the start, the daemon kills the proc
   when it closes while the proc is alive: review L5) */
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
    static const char* const W[3] = {"fd", "pipe", "pipe1"};
    char req[64];
    snprintf(req, sizeof req, "stdio %s %s %s", W[SPEC[0]], W[SPEC[1]], W[SPEC[2]]);
    int fds[3], nf = 0;
    for (int i = 0; i < 3; ++i)
        if (SPEC[i] == 0) fds[nf++] = HAND[i];
    char cbuf[CMSG_SPACE(sizeof fds)];
    memset(cbuf, 0, sizeof cbuf);
    struct iovec io = {req, strlen(req)};
    struct msghdr m;
    memset(&m, 0, sizeof m);
    m.msg_iov = &io;
    m.msg_iovlen = 1;
    if (nf) {
        m.msg_control = cbuf;
        m.msg_controllen = CMSG_SPACE(sizeof(int) * (size_t)nf);
        struct cmsghdr* c = CMSG_FIRSTHDR(&m);
        c->cmsg_level = SOL_SOCKET;
        c->cmsg_type = SCM_RIGHTS;
        c->cmsg_len = CMSG_LEN(sizeof(int) * (size_t)nf);
        memcpy(CMSG_DATA(c), fds, sizeof(int) * (size_t)nf);
    }
    char rep[256];
    int got[4], ng = 0;
    if (sendmsg(s, &m, MSG_NOSIGNAL) < 0) {
        /* the daemon may have answered and closed already (it refused us at once): show its answer */
        int e = errno;
        if ((e == EPIPE || e == ECONNRESET) && get_reply(s, rep, sizeof rep, got, &ng, MSG_DONTWAIT) > 0 && !strncmp(rep, "error ", 6))
            die("the daemon did not take stdin/stdout/stderr: %s", rep + 6);
        die("cannot hand stdin/stdout/stderr to the daemon: %s", strerror(e));
    }
    ssize_t r = get_reply(s, rep, sizeof rep, got, &ng, 0);
    if (r <= 0) die("no answer from the daemon's .aos/entry/stdio: %s", r == 0 ? "closed" : strerror(errno));
    if (strncmp(rep, "ok ", 3) != 0) die("the daemon did not take stdin/stdout/stderr: %s", strncmp(rep, "error ", 6) == 0 ? rep + 6 : rep);
    const char* t = rep + 3;
    size_t tl = strspn(t, "0123456789abcdef");
    if (tl != 32 || t[tl] || tn <= tl) die("the daemon's .aos/entry/stdio gave a token that is not 32 hex digits");
    int want = (SPEC[0] == 1 ? 2 : 0) + (SPEC[1] == 1) + (SPEC[2] == 1);
    if (ng != want) die("the daemon's .aos/entry/stdio sent %d fds back, not %d", ng, want);
    for (int i = 0; i < ng; ++i) {
        struct stat st;
        if (fstat(got[i], &st) != 0 || !S_ISFIFO(st.st_mode)) die("the daemon's .aos/entry/stdio sent back something that is not a pipe");
    }
    relay_take(got);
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
   so one that comes between the check and the wait is not left waiting for the next event; one left pending by a ppoll
   that returned ready fds is taken at the top of the next round (take_pending) */
static int wait_exit(int ev, const sigset_t* open_mask) {
    char key[160];
    snprintf(key, sizeof key, "exit %s pid ", NAME);
    Buf line = {0};
    char buf[8192];
    int due = 1;   /* take_pending: once before the first ppoll, then after each one that did not return EINTR */
    for (;;) {
        take_pending(&due);
        if (GOT) {
            int sig = GOT;
            GOT = 0;
            int e = ctl_str("kill %s %d\n", NAME, sig);
            if (e && e != EINVAL) note("could not pass signal %d on to %s: %s", sig, NAME, strerror(e));
        }
        struct pollfd pf[4] = {{ev, POLLIN, 0}};
        int which[3];
        int n = 1 + relay_poll(pf + 1, which, 0);
        int pr = ppoll(pf, (nfds_t)n, NULL, open_mask);
        due = pr >= 0;
        if (pr < 0) {
            if (errno == EINTR) continue;
            die("waiting on the daemon's events: %s (%s may still be running)", strerror(errno), NAME);
        }
        for (int j = 1; j < n; ++j)
            if (pf[j].revents) relay_step(which[j - 1]);
        if (!pf[0].revents) continue;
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
    "Foreground: CMD gets your stdin, stdout and stderr (for files and pipes the daemon makes a pipe and the\n"
    "entry copies; terminals, sockets and /dev/null are handed over); exit = CMD's code, 128+N for signal N\n"
    "(also when the entry gets signal N while it still copies CMD's output),\n"
    "1 when CMD exited 0 but its output could not be written (a note says why), 125 = nothing was started. CMD: an absolute path in the proc's ns, or a bare name looked up in\n" SEARCH " here.\n";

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
    int k = above_kernel_dir(d);
    close(d);
    char parent[80] = "";
    int parent_uid = -1;
    /* a daemon's directory: ctl plus its declaration .aos/decl/aos/ctl/file/path (12-01: no kind file any more) */
    if (exists_at(k, CTL_PATH) && exists_at(k, CTL_DECL)) {
        ROOT = k;
    } else if (exists_at(k, ".aos/decl/aos/proc") && exists_at(k, "name")) {
        Buf b = {0};
        if (read_all(k, "name", &b, 128) != 0 || !b.p) die("cannot read the name of the proc I belong to");
        char* nl = strchr(b.p, '\n');
        if (nl) *nl = 0;
        snprintf(parent, sizeof parent, "%s", b.p);
        free(b.p);
        parent_uid = read_ns_uid(k);
        ROOT = openat(k, "../..", O_PATH | O_DIRECTORY | O_CLOEXEC);
        if (ROOT < 0 || !exists_at(ROOT, CTL_PATH) || !exists_at(ROOT, CTL_DECL))
            die("procs/%s/ is not inside a daemon's directory (no ctl, no " CTL_DECL " two levels up); nothing started",
                parent);
        close(k);
    } else {
        die("the folder above me is neither a daemon's directory (no ctl, no " CTL_DECL ") nor one of its "
            "procs/<name>/ folders; nothing started");
    }

    /* the daemon's ctl lies on the same file system as the running entry (both are nodes of the daemon's directory) */
    struct stat cs;
    if (ME_OK && (fstatat(ROOT, CTL_PATH, &cs, AT_SYMLINK_NOFOLLOW) != 0 || cs.st_dev != ME.st_dev))
        die("the ctl next to me is not on the file system I am running from (not the daemon's directory); nothing started");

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
    signal(SIGPIPE, SIG_IGN);
    signal(SIGXFSZ, SIG_IGN);   /* a file size limit on the caller's output file: EFBIG and a note (review 2, L-a) */
    relay_plan();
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
    sigset_t old;
    sigemptyset(&FWD);
    int fw[] = {SIGINT, SIGTERM, SIGHUP, SIGQUIT};
    for (size_t i = 0; i < sizeof fw / sizeof fw[0]; ++i) sigaddset(&FWD, fw[i]);
    sigprocmask(SIG_BLOCK, &FWD, &old);   /* a signal during the start is passed on after it */
    TAKE = FWD;
    for (size_t i = 0; i < sizeof fw / sizeof fw[0]; ++i)
        if (sigismember(&old, fw[i]) == 1) sigdelset(&TAKE, fw[i]);
    struct sigaction sa;
    memset(&sa, 0, sizeof sa);
    sa.sa_handler = on_signal;   /* no SA_RESTART: the read on events wakes up */
    for (size_t i = 0; i < sizeof fw / sizeof fw[0]; ++i) sigaction(fw[i], &sa, NULL);
    int e = ctl(line.p, line.n);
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
    /* CMD and what it left are gone: give back unread stdin, copy the rest of its output, then exit with its code
       (the connection to .aos/entry/stdio closes with the entry; the proc is forgotten by then) */
    relay_stop_stdin();
    int cut = relay_drain(&old);
    close(held);
    /* a signal came while CMD's output was still being copied: the caller got only part of it, so not CMD's code but
       128+N, as if the entry had been killed by it (review 3, L3) */
    if (cut) {
        note("signal %d while copying what %s wrote to the caller; the rest of its output is dropped", cut, NAME);
        return 128 + cut;
    }
    /* output or input was lost on the caller's side while CMD itself succeeded: do not report success (review 2, L-a) */
    if (IOERR && code == 0) code = 1;
    return code;
}
