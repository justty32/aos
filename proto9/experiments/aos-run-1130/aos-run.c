/* aos-run (C): the same command line and behaviour as kernel-exec-1129/aos-run (Python), experiment 11-30.
 * usage: aos-run [--kernel K] CMD [ARGS...]      or      aos-run CMD --kernel K [ARGS...]
 * K defaults to $AOS_KERNEL. The entry is K/<path>, path = first line of K/.aos/interfaces/aos/exec/path,
 * default .aos/exec. If K/.aos/interfaces/aos/exec/format is there and is not "aos-exec", aos-run does not run it:
 * it prints the first line of K/.aos/interfaces/aos/description and the format name and exits 2. Otherwise it execs
 *   aos-exec -- K/<path> CMD [ARGS...]
 * with AOS_RUN_KERNEL=<K, absolute> in the environment (aos-exec: $AOS_EXEC_BIN, else the proto9 build, else PATH).
 * K under /proc/ gets a one-line reminder on stderr; AOS_RUN_QUIET=1 hides it.
 * Declaration files are read by the rule in kernel-exec-1129's README ("宣告檔怎麼讀", 11-30): bytes up to the first
 * \n, no stripping, printable ASCII, at most 4096 bytes; opened without blocking and checked to be a regular file;
 * the description shows at most 4096 bytes with control bytes as '?'. Copied from Python on purpose:
 * os.path.join / abspath / normpath, shutil.which (so messages and the paths handed to aos-exec match).
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#ifndef AOS_EXEC_REL
#define AOS_EXEC_REL "../../../cpp/aos-exec/build/bin/aos-exec"   /* from the folder this binary is in */
#endif

#define PROG "aos-run"
#define USAGE "usage: aos-run [--kernel K] CMD [ARGS...]  |  aos-run CMD --kernel K [ARGS...]"

/* ---------- a growable byte buffer ---------- */
typedef struct { char *p; size_t n, cap; } buf;

static void bput(buf *b, const void *s, size_t n) {
    if (b->n + n + 1 > b->cap) {
        size_t c = b->cap ? b->cap : 64;
        while (c < b->n + n + 1) c *= 2;
        b->p = realloc(b->p, c);
        if (!b->p) { perror(PROG); exit(1); }
        b->cap = c;
    }
    memcpy(b->p + b->n, s, n);
    b->n += n;
    b->p[b->n] = 0;
}
static void bstr(buf *b, const char *s) { bput(b, s, strlen(s)); }
static void bfmt(buf *b, const char *fmt, ...) __attribute__((format(printf, 2, 3)));
static void bfmt(buf *b, const char *fmt, ...) {
    char tmp[512];
    va_list ap;
    va_start(ap, fmt);
    int k = vsnprintf(tmp, sizeof tmp, fmt, ap);
    va_end(ap);
    bput(b, tmp, (size_t)k < sizeof tmp ? (size_t)k : sizeof tmp - 1);
}
static buf bdup(const char *s) { buf b = {0}; bstr(&b, s); return b; }

static void out_err(const buf *b) { fwrite(b->p, 1, b->n, stderr); }

static void die_buf(buf *m) {
    fputs(PROG ": error: ", stderr);
    out_err(m);
    fputc('\n', stderr);
    exit(2);
}
static void die(const char *s) { buf m = bdup(s); die_buf(&m); }

/* ---------- reading the declaration (kernel-exec-1129 README "宣告檔怎麼讀", 11-30) ---------- */
#define LINE_MAX_BYTES 4096

static void die_read(const char *p, const char *reason) {
    buf m = {0};
    bstr(&m, "cannot read ");
    bstr(&m, p);
    bstr(&m, ": ");
    bstr(&m, reason);
    die_buf(&m);
}

/* open declaration file p for reading: stat first (a folder, FIFO or device is refused without being opened), then
 * open without blocking and check the opened file again (a FIFO swapped in between cannot hang us).
 * Returns the fd; -1 with errno ENOENT when it is not there; -2 when it is not a regular file; -1 with errno for
 * other errors. */
static int open_regular(const char *p) {
    struct stat st;
    if (stat(p, &st) != 0) return -1;
    if (!S_ISREG(st.st_mode)) return -2;
    int fd = open(p, O_RDONLY | O_NONBLOCK | O_NOCTTY | O_CLOEXEC);
    if (fd < 0) return -1;
    if (fstat(fd, &st) != 0 || !S_ISREG(st.st_mode)) { close(fd); return -2; }
    return fd;
}

/* read at most max bytes of fd into d; returns the count, or -1 with errno */
static ssize_t read_upto(int fd, unsigned char *d, size_t max) {
    size_t n = 0;
    while (n < max) {
        ssize_t r = read(fd, d + n, max - n);
        if (r < 0 && errno == EINTR) continue;
        if (r < 0) return -1;
        if (r == 0) break;
        n += (size_t)r;
    }
    return (ssize_t)n;
}

/* the value of declaration file p: bytes up to the first \n or the end, no stripping, printable ASCII, at most
 * LINE_MAX_BYTES. Returns 0 when it is not there (ENOENT); stops when it is there but not a readable regular file. */
static int first_line(const char *p, buf *line) {
    int fd = open_regular(p);
    if (fd == -2) die_read(p, "not a regular file");
    if (fd < 0) {
        if (errno == ENOENT) return 0;
        die_read(p, strerror(errno));
    }
    unsigned char d[LINE_MAX_BYTES + 1];
    ssize_t got = read_upto(fd, d, sizeof d);
    if (got < 0) die_read(p, strerror(errno));
    size_t n = (size_t)got;
    close(fd);
    unsigned char *nl = memchr(d, '\n', n);
    size_t end = nl ? (size_t)(nl - d) : n;
    buf m = {0};
    if (end > LINE_MAX_BYTES) {
        bstr(&m, p);
        bfmt(&m, ": the first line is longer than %d bytes", LINE_MAX_BYTES);
        die_buf(&m);
    }
    for (size_t i = 0; i < end; i++) {
        if (d[i] >= 0x20 && d[i] <= 0x7E) continue;
        bstr(&m, p);
        bfmt(&m, ": byte 0x%02x at offset %zu of the first line; a declaration's first line is printable ASCII "
                 "(0x20-0x7e) up to the first \\n", d[i], i);
        if (d[i] == 0x0D) bstr(&m, "; 0x0d is \\r: write the file with \\n line ends, not \\r\\n");
        die_buf(&m);
    }
    line->n = 0;
    bput(line, d, end);
    return 1;
}

/* the description file p as it is shown: its first 4096 bytes up to the first \n; a byte below 0x20 or 0x7f is shown
 * as '?', so is the pair 0xc2 0x80-0x9f (a C1 control in UTF-8); other bytes as they are. Empty when not there, not
 * a regular file or not readable. */
static void description(const char *p, buf *out) {
    out->n = 0;
    int fd = open_regular(p);
    if (fd < 0) return;
    unsigned char d[LINE_MAX_BYTES];
    ssize_t got = read_upto(fd, d, sizeof d);
    close(fd);
    if (got <= 0) return;
    unsigned char *nl = memchr(d, '\n', (size_t)got);
    size_t end = nl ? (size_t)(nl - d) : (size_t)got;
    for (size_t i = 0; i < end; i++) {
        unsigned char c = d[i];
        if (c == 0xC2 && i + 1 < end && d[i + 1] >= 0x80 && d[i + 1] <= 0x9F) { bput(out, "?", 1); i++; continue; }
        if (c < 0x20 || c == 0x7F) c = '?';
        bput(out, &c, 1);
    }
}

/* ---------- paths (posixpath) ---------- */
static buf pjoin(const char *a, const char *b, size_t bn) {
    buf r = {0};
    if (bn && b[0] == '/') { bput(&r, b, bn); return r; }
    bstr(&r, a);
    if (r.n && r.p[r.n - 1] != '/') bput(&r, "/", 1);
    bput(&r, b, bn);
    return r;
}

static buf normpath(const char *p) {
    buf r = {0};
    if (!*p) { bstr(&r, "."); return r; }
    int lead = 0;
    while (p[lead] == '/') lead++;
    const char *init = lead == 0 ? "" : lead == 2 ? "//" : "/";
    /* components */
    size_t cap = strlen(p) / 2 + 2, nc = 0;
    const char **comp = malloc(cap * sizeof *comp);
    size_t *clen = malloc(cap * sizeof *clen);
    if (!comp || !clen) { perror(PROG); exit(1); }
    const char *s = p;
    while (*s) {
        while (*s == '/') s++;
        if (!*s) break;
        const char *e = s;
        while (*e && *e != '/') e++;
        size_t l = (size_t)(e - s);
        if (l == 1 && s[0] == '.') { s = e; continue; }
        if (l == 2 && s[0] == '.' && s[1] == '.') {
            if ((!*init && nc == 0) || (nc && clen[nc - 1] == 2 && comp[nc - 1][0] == '.' && comp[nc - 1][1] == '.'))
                { comp[nc] = s; clen[nc++] = l; }
            else if (nc) nc--;
            s = e;
            continue;
        }
        comp[nc] = s;
        clen[nc++] = l;
        s = e;
    }
    bstr(&r, init);
    for (size_t i = 0; i < nc; i++) {
        if (i) bput(&r, "/", 1);
        bput(&r, comp[i], clen[i]);
    }
    if (!r.n) bstr(&r, ".");
    free(comp);
    free(clen);
    return r;
}

static buf abspath(const char *p) {
    if (p[0] == '/') return normpath(p);
    char *cwd = getcwd(NULL, 0);
    if (!cwd) { fprintf(stderr, PROG ": error: getcwd: %s\n", strerror(errno)); exit(1); }
    buf j = pjoin(cwd, p, strlen(p));
    free(cwd);
    buf r = normpath(j.p);
    free(j.p);
    return r;
}

static int isdir(const char *p) { struct stat st; return stat(p, &st) == 0 && S_ISDIR(st.st_mode); }

/* ---------- aos-exec ---------- */
static char *which(const char *name) {
    const char *path = getenv("PATH");
    char cs[4096];
    if (!path) {
        size_t k = confstr(_CS_PATH, cs, sizeof cs);
        path = (k > 0 && k <= sizeof cs && cs[0]) ? cs : ":/bin:/usr/bin";
    }
    if (!*path) return NULL;
    const char *s = path;
    for (;;) {
        const char *e = strchr(s, ':');
        size_t l = e ? (size_t)(e - s) : strlen(s);
        buf d = {0};
        bput(&d, s, l);
        buf f = pjoin(d.p, name, strlen(name));
        free(d.p);
        struct stat st;
        if (stat(f.p, &st) == 0 && access(f.p, X_OK) == 0 && !S_ISDIR(st.st_mode)) return f.p;
        free(f.p);
        if (!e) break;
        s = e + 1;
    }
    return NULL;
}

static char *aos_exec_bin(void) {
    const char *b = getenv("AOS_EXEC_BIN");
    if (b && *b) return strdup(b);
    char self[PATH_MAX];
    ssize_t k = readlink("/proc/self/exe", self, sizeof self - 1);
    if (k > 0) {
        self[k] = 0;
        char *sl = strrchr(self, '/');
        if (sl) {
            *sl = 0;
            buf j = pjoin(*self ? self : "/", AOS_EXEC_REL, strlen(AOS_EXEC_REL));
            buf n = normpath(j.p);
            free(j.p);
            if (access(n.p, X_OK) == 0) return n.p;
            free(n.p);
        }
    }
    char *w = which("aos-exec");
    if (w) return w;
    die("no aos-exec: set AOS_EXEC_BIN, build proto9/cpp/aos-exec, or put aos-exec on PATH");
    return NULL;
}

/* ---------- main ---------- */
int main(int argc, char **argv) {
    const char *kernel = NULL;
    int i = 1;
    while (i < argc) {
        const char *a = argv[i];
        if (!strcmp(a, "--")) { i++; break; }
        if (!strcmp(a, "--kernel")) {
            if (i + 1 >= argc) { buf m = bdup("--kernel needs a value (" USAGE ")"); die_buf(&m); }
            kernel = argv[i + 1];
            i += 2;
            continue;
        }
        if (!strncmp(a, "--kernel=", 9)) { kernel = a + 9; i++; continue; }
        if (!strcmp(a, "-h") || !strcmp(a, "--help")) { puts(USAGE); return 0; }
        if (a[0] == '-' && strcmp(a, "-")) {
            buf m = {0};
            bstr(&m, "unknown flag ");
            bstr(&m, a);
            bstr(&m, " (" USAGE ")");
            die_buf(&m);
        }
        break;
    }
    if (i >= argc) die("no CMD (" USAGE ")");
    const char *cmd = argv[i];
    char **args = argv + i + 1;
    int nargs = argc - i - 1;
    if (nargs >= 2 && !strcmp(args[0], "--kernel")) { kernel = args[1]; args += 2; nargs -= 2; }
    else if (nargs >= 1 && !strncmp(args[0], "--kernel=", 9)) { kernel = args[0] + 9; args += 1; nargs -= 1; }
    if (!kernel) kernel = getenv("AOS_KERNEL");
    if (!kernel || !*kernel) die("no kernel: give --kernel K or set AOS_KERNEL");

    if (!isdir(kernel)) {
        buf m = {0};
        bstr(&m, "kernel ");
        bstr(&m, kernel);
        bstr(&m, " is not a directory");
        die_buf(&m);
    }
    buf d1 = pjoin(kernel, ".aos", 4), d2 = pjoin(d1.p, "interfaces", 10), d3 = pjoin(d2.p, "aos", 3);
    buf decl = pjoin(d3.p, "exec", 4);
    buf pathf = pjoin(decl.p, "path", 4), fmtf = pjoin(decl.p, "format", 6);

    buf rel = {0};
    if (!first_line(pathf.p, &rel) || rel.n == 0) { rel.n = 0; bstr(&rel, ".aos/exec"); }
    if (rel.p[0] == '/') {
        buf m = {0};
        bstr(&m, decl.p);
        bstr(&m, "/path: \"");
        bput(&m, rel.p, rel.n);
        bstr(&m, "\" must be relative to the kernel");
        die_buf(&m);
    }
    buf entry = pjoin(kernel, rel.p, rel.n);
    buf fmt = {0};
    if (first_line(fmtf.p, &fmt) && fmt.n && !(fmt.n == 8 && !memcmp(fmt.p, "aos-exec", 8))) {
        buf desc = {0}, dp = pjoin(d3.p, "description", 11);
        description(dp.p, &desc);
        buf m = {0};
        bstr(&m, PROG ": error: the entry ");
        bput(&m, rel.p, rel.n);
        bstr(&m, " of kernel ");
        bstr(&m, kernel);
        bstr(&m, " has format \"");
        bput(&m, fmt.p, fmt.n);
        bstr(&m, "\"; aos-run only runs format \"aos-exec\" and does not guess how to use other ones\n");
        bstr(&m, PROG ": the kernel says: ");
        if (desc.n) bput(&m, desc.p, desc.n); else bstr(&m, "(no description)");
        bstr(&m, "\n");
        out_err(&m);
        return 2;
    }
    struct stat st;
    if (lstat(entry.p, &st) != 0) {
        buf m = {0};
        bstr(&m, "kernel ");
        bstr(&m, kernel);
        bstr(&m, " has no entry at ");
        bput(&m, rel.p, rel.n);
        bstr(&m, " (the default is .aos/exec; another place can be declared in .aos/interfaces/aos/exec/path)");
        die_buf(&m);
    }
    buf absk = abspath(kernel);
    const char *quiet = getenv("AOS_RUN_QUIET");
    if (!strncmp(absk.p, "/proc/", 6) && !(quiet && *quiet))
        fprintf(stderr, PROG ": note: running %s's entry as you (uid %u); whoever can write that directory decides "
                "what runs\n", kernel, (unsigned)getuid());
    if (setenv("AOS_RUN_KERNEL", absk.p, 1) != 0) { perror(PROG); return 1; }
    char *b = aos_exec_bin();
    char **av = calloc((size_t)nargs + 5, sizeof *av);
    if (!av) { perror(PROG); return 1; }
    int n = 0;
    av[n++] = b;
    av[n++] = "--";
    av[n++] = entry.p;
    av[n++] = (char *)cmd;
    for (int k = 0; k < nargs; k++) av[n++] = args[k];
    av[n] = NULL;
    fflush(stderr);
    execv(b, av);
    fprintf(stderr, PROG ": error: cannot run %s: %s\n", b, strerror(errno));
    return 1;
}
