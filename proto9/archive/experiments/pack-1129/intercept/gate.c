/* gate: the small launcher that sits at a program's normal path (/usr/bin/git, /usr/local/bin/work, ...).
 *
 * It is reached through a symlink; the name it was started as (AT_EXECFN, else argv[0]) picks the real program,
 * /usr/local/libexec/aos-gate/real/<name>. Before running it, gate asks the scheduler over a path unix socket:
 *
 *   gate -> sched   "run <name> <pid>\n"          (pid as seen inside the proc)
 *   sched -> gate   "wait <pos>\n"                 (queued; repeated every beat while waiting = heartbeat)
 *                   "go\n"                         (a slot is ours: run now)
 *                   "deny <reason>\n"              (refused by policy)
 *   gate -> sched   "done <wait status>\n", close  (after the real program ended; closing alone also frees the slot)
 *
 * gate forks, the child execs the real program with the same argv and env (+ AOS_GATE_HELD=1), the parent keeps the
 * connection open, forwards TERM/INT/HUP/QUIT to the child, waits, says done, and exits with the child's code
 * (128+N when killed by signal N).
 *
 * Fail closed: no socket / refused / closed before "go" / silence longer than AOS_GATE_TIMEOUT seconds (default 2;
 * any line, heartbeats included, resets it) -> message "scheduler not reachable ..." or "... did not answer ...",
 * exit 75, real program not run. "deny" -> exit 77. No real program -> 127.
 *
 * Env: AOS_GATE_SOCK (default /live/sched/sock), AOS_GATE_TIMEOUT (seconds, default 2; a value that is not a plain
 * finite number, or is 0 or less, gives the default; others are kept within 0.05..3600), AOS_GATE_VERBOSE=1
 * (one line on stderr: how long it waited), AOS_GATE_HELD=1 (set for the child: a program started under a slot
 * that runs a gated name again goes straight through, so a parent holding a slot cannot deadlock on its child).
 *
 * TERM/INT/HUP/QUIT are blocked from just before the forwarding handlers go in until the child's PID is known (in the
 * child: until its handlers are back to default), so a signal in that window reaches the real program instead of
 * being dropped (security review, 11-29).
 */
#define _GNU_SOURCE
#include <errno.h>
#include <math.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/auxv.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <sys/un.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define REAL_DIR "/usr/local/libexec/aos-gate/real/"
#define EX_REFUSED 75
#define EX_DENIED 77

static volatile pid_t child = 0;

static void forward(int sig) {
    if (child > 0) kill(child, sig);
}

static double now(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec / 1e9;
}

static const char *base(const char *p) {
    const char *s = strrchr(p, '/');
    return s ? s + 1 : p;
}

static int refuse(const char *name, const char *sock, const char *why) {
    fprintf(stderr, "gate: %s: scheduler not reachable at %s: %s; refusing to run (fail closed)\n", name, sock, why);
    return EX_REFUSED;
}

int main(int argc, char **argv) {
    (void)argc;
    const char *fn = (const char *)getauxval(AT_EXECFN);
    const char *name = base(fn && *fn ? fn : argv[0]);
    char real[4096];
    if (snprintf(real, sizeof real, "%s%s", REAL_DIR, name) >= (int)sizeof real || access(real, X_OK) != 0) {
        fprintf(stderr, "gate: %s: no real program at %s%s\n", name, REAL_DIR, name);
        return 127;
    }
    const char *held = getenv("AOS_GATE_HELD");
    if (held && strcmp(held, "1") == 0) {  /* already under a slot */
        execv(real, argv);
        fprintf(stderr, "gate: %s: exec %s: %s\n", name, real, strerror(errno));
        return 127;
    }
    const char *sock = getenv("AOS_GATE_SOCK");
    if (!sock || !*sock) sock = "/live/sched/sock";
    double tmo = 2.0;
    const char *t = getenv("AOS_GATE_TIMEOUT");
    if (t && *t) {
        char *end = NULL;
        errno = 0;
        double v = strtod(t, &end);
        if (end == t || *end || errno == ERANGE || !isfinite(v) || v <= 0)
            fprintf(stderr, "gate: %s: AOS_GATE_TIMEOUT=%.40s is not a number of seconds above 0; using %.1f s\n",
                    name, t, tmo);
        else
            tmo = v < 0.05 ? 0.05 : v > 3600 ? 3600 : v;
    }
    int verbose = getenv("AOS_GATE_VERBOSE") && strcmp(getenv("AOS_GATE_VERBOSE"), "1") == 0;
    signal(SIGPIPE, SIG_IGN);

    double t0 = now();
    int fd = socket(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0);
    if (fd < 0) return refuse(name, sock, strerror(errno));
    struct timeval tv = {(time_t)tmo, (suseconds_t)((tmo - (time_t)tmo) * 1e6)};
    setsockopt(fd, SOL_SOCKET, SO_SNDTIMEO, &tv, sizeof tv);  /* a connect that waits on a full backlog stops here */
    struct sockaddr_un sa = {.sun_family = AF_UNIX};
    if (strlen(sock) >= sizeof sa.sun_path) return refuse(name, sock, "socket path too long");
    strcpy(sa.sun_path, sock);
    if (connect(fd, (struct sockaddr *)&sa, sizeof sa) != 0) {
        if (errno == EAGAIN || errno == EINPROGRESS) {
            fprintf(stderr, "gate: %s: scheduler at %s did not accept in %.1f s; refusing to run (fail closed)\n",
                    name, sock, tmo);
            return EX_REFUSED;
        }
        return refuse(name, sock, strerror(errno));
    }
    char msg[512];
    int n = snprintf(msg, sizeof msg, "run %s %d\n", name, (int)getpid());
    if (send(fd, msg, n, MSG_NOSIGNAL) != n) return refuse(name, sock, strerror(errno));

    char buf[512];
    size_t len = 0;
    int pos = 0;
    for (;;) {
        char *nl = memchr(buf, '\n', len);
        if (nl) {
            *nl = 0;
            if (strcmp(buf, "go") == 0) break;
            if (strncmp(buf, "wait ", 5) == 0) {
                pos = atoi(buf + 5);
            } else if (strncmp(buf, "deny", 4) == 0) {
                fprintf(stderr, "gate: %s: denied by the scheduler: %s\n", name, buf[4] ? buf + 5 : "(no reason)");
                return EX_DENIED;
            } else {
                fprintf(stderr, "gate: %s: unexpected answer from the scheduler: %s; refusing to run\n", name, buf);
                return EX_REFUSED;
            }
            size_t used = nl + 1 - buf;
            memmove(buf, nl + 1, len - used);
            len -= used;
            continue;
        }
        if (len == sizeof buf) {
            fprintf(stderr, "gate: %s: answer line too long; refusing to run\n", name);
            return EX_REFUSED;
        }
        struct pollfd p = {.fd = fd, .events = POLLIN};
        int r = poll(&p, 1, (int)(tmo * 1000));
        if (r < 0 && errno == EINTR) continue;
        if (r == 0) {
            fprintf(stderr, "gate: %s: scheduler at %s did not answer in %.1f s; refusing to run (fail closed)\n",
                    name, sock, tmo);
            return EX_REFUSED;
        }
        ssize_t k = read(fd, buf + len, sizeof buf - len);
        if (k < 0 && errno == EINTR) continue;
        if (k <= 0)
            return refuse(name, sock, pos ? "connection closed while waiting in line" : "connection closed before an answer");
        len += k;
    }
    if (verbose) fprintf(stderr, "gate: %s: go after %.3f s (last place in line %d)\n", name, now() - t0, pos);

    setenv("AOS_GATE_HELD", "1", 1);
    int sigs[] = {SIGTERM, SIGINT, SIGHUP, SIGQUIT};
    unsigned nsigs = sizeof sigs / sizeof sigs[0];
    sigset_t block, old;
    sigemptyset(&block);
    for (unsigned i = 0; i < nsigs; i++) sigaddset(&block, sigs[i]);
    sigprocmask(SIG_BLOCK, &block, &old);  /* held, not lost, until child is set (parent) or handlers reset (child) */
    struct sigaction sa2 = {0};
    sa2.sa_handler = forward;
    sigemptyset(&sa2.sa_mask);
    for (unsigned i = 0; i < nsigs; i++) sigaction(sigs[i], &sa2, NULL);
    pid_t c = fork();
    if (c < 0) {
        fprintf(stderr, "gate: %s: fork: %s\n", name, strerror(errno));
        return EX_REFUSED;
    }
    if (c == 0) {
        signal(SIGPIPE, SIG_DFL);
        struct sigaction dfl = {0};
        dfl.sa_handler = SIG_DFL;
        for (unsigned i = 0; i < nsigs; i++) sigaction(sigs[i], &dfl, NULL);
        sigprocmask(SIG_SETMASK, &old, NULL);
        execv(real, argv);
        fprintf(stderr, "gate: %s: exec %s: %s\n", name, real, strerror(errno));
        _exit(127);
    }
    child = c;
    sigprocmask(SIG_SETMASK, &old, NULL);  /* a signal that came meanwhile is delivered now and forwarded */
    int st = 0;
    while (waitpid(c, &st, 0) < 0 && errno == EINTR) {}
    n = snprintf(msg, sizeof msg, "done %d\n", st);
    send(fd, msg, n, MSG_NOSIGNAL);  /* scheduler may be gone by now: nothing to do about it */
    close(fd);
    if (WIFEXITED(st)) return WEXITSTATUS(st);
    if (WIFSIGNALED(st)) return 128 + WTERMSIG(st);
    return EX_REFUSED;
}
