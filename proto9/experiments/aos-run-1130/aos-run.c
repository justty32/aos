/* aos-run (C): the same command line and behaviour as kernel-exec-1129/aos-run (Python), experiment 11-30.
 * usage: aos-run [--kernel K] CMD [ARGS...]      or      aos-run CMD --kernel K [ARGS...]
 * K defaults to $AOS_KERNEL. The entry is K/<path>, path = first line of K/.aos/interfaces/aos/exec/path,
 * default .aos/exec. If K/.aos/interfaces/aos/exec/format exists and is not "aos-exec", aos-run does not run it:
 * it prints the kernel's description and the format name and exits 2. Otherwise it execs
 *   aos-exec -- K/<path> CMD [ARGS...]
 * with AOS_RUN_KERNEL=<K, absolute> in the environment (aos-exec: $AOS_EXEC_BIN, else the proto9 build, else PATH).
 * K under /proc/ gets a one-line reminder on stderr; AOS_RUN_QUIET=1 hides it.
 *
 * Where Python's behaviour is copied on purpose (so messages and exit codes match):
 *  - first_line: like open(p, encoding="utf-8").readline(): reads 8192-byte chunks until a line end, strict UTF-8
 *    over every chunk read (errors become "cannot read P: 'utf-8' codec can't decode ..."), universal newlines
 *    (the line ends at \n, \r or \r\n).
 *  - read_text: errors="replace" (one U+FFFD per bad piece), universal newlines, str.strip() (Unicode whitespace).
 *  - %r of a string: Python's repr quoting; non-ASCII escaping is approximate (see README).
 *  - os.path.join / abspath / normpath, shutil.which.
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

/* ---------- a growable byte buffer (strings may hold NUL: Python strings can) ---------- */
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

/* ---------- UTF-8 (CPython's strict decoder rules) ---------- */
/* Look at s[i..n). Returns the length of a valid sequence (>0), or 0 for an error with *bad = number of bytes
 * CPython reports (its "maximal subpart") and *why = reason. If the sequence is cut by the end of the data and
 * could still be valid, returns -1 (*bad = bytes present). */
static int u8_one(const unsigned char *s, size_t i, size_t n, int *bad, const char **why) {
    unsigned c = s[i];
    if (c < 0x80) return 1;
    int need;
    unsigned lo = 0x80, hi = 0xBF;
    if (c >= 0xC2 && c <= 0xDF) need = 1;
    else if (c == 0xE0) { need = 2; lo = 0xA0; }
    else if (c == 0xED) { need = 2; hi = 0x9F; }
    else if (c >= 0xE1 && c <= 0xEF) need = 2;
    else if (c == 0xF0) { need = 3; lo = 0x90; }
    else if (c == 0xF4) { need = 3; hi = 0x8F; }
    else if (c >= 0xF1 && c <= 0xF3) need = 3;
    else { *bad = 1; *why = "invalid start byte"; return 0; }
    for (int k = 1; k <= need; k++) {
        if (i + k >= n) { *bad = k; return -1; }
        unsigned d = s[i + k];
        unsigned l = k == 1 ? lo : 0x80, h = k == 1 ? hi : 0xBF;
        if (d < l || d > h) { *bad = k; *why = "invalid continuation byte"; return 0; }
    }
    return need + 1;
}

static unsigned u8_cp(const unsigned char *s, int len) {
    if (len == 1) return s[0];
    if (len == 2) return ((s[0] & 0x1Fu) << 6) | (s[1] & 0x3Fu);
    if (len == 3) return ((s[0] & 0x0Fu) << 12) | ((s[1] & 0x3Fu) << 6) | (s[2] & 0x3Fu);
    return ((s[0] & 0x07u) << 18) | ((s[1] & 0x3Fu) << 12) | ((s[2] & 0x3Fu) << 6) | (s[3] & 0x3Fu);
}

/* the message CPython's UnicodeDecodeError prints */
static void u8_errmsg(buf *m, const unsigned char *s, size_t pos, int bad, const char *why) {
    if (bad == 1)
        bfmt(m, "'utf-8' codec can't decode byte 0x%02x in position %zu: %s", s[pos], pos, why);
    else
        bfmt(m, "'utf-8' codec can't decode bytes in position %zu-%zu: %s", pos, pos + bad - 1, why);
}

/* ---------- reading the declaration ---------- */
static void die_read(const char *p, const char *reason) {
    buf m = {0};
    bstr(&m, "cannot read ");
    bstr(&m, p);
    bstr(&m, ": ");
    bstr(&m, reason);
    die_buf(&m);
}

/* open(p, encoding="utf-8").readline().rstrip("\n"); returns 0 if the file does not exist (FileNotFoundError) */
static int first_line(const char *p, buf *line) {
    int fd = open(p, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        if (errno == ENOENT) return 0;
        die_read(p, strerror(errno));
    }
    struct stat st;
    if (fstat(fd, &st) == 0 && S_ISDIR(st.st_mode)) die_read(p, strerror(EISDIR));
    buf all = {0};          /* everything read so far */
    size_t checked = 0;     /* bytes of all already validated */
    size_t eol = (size_t)-1;
    for (;;) {
        char chunk[8192];
        ssize_t r = read(fd, chunk, sizeof chunk);
        if (r < 0) {
            if (errno == EINTR) continue;
            die_read(p, strerror(errno));
        }
        int final = r == 0;
        if (r > 0) bput(&all, chunk, (size_t)r);
        /* validate like the incremental decoder: input = (bytes held from before) + this chunk */
        const unsigned char *s = (const unsigned char *)all.p;
        size_t base = checked, i = checked;
        while (i < all.n) {
            int bad = 0;
            const char *why = "";
            int k = u8_one(s, i, all.n, &bad, &why);
            if (k > 0) { i += (size_t)k; continue; }
            if (k < 0 && !final) break;                 /* held for the next chunk */
            if (k < 0) why = "unexpected end of data";
            buf m = {0};
            u8_errmsg(&m, s + base, i - base, bad, why);
            die_read(p, m.p);
        }
        checked = i;
        for (size_t j = 0; j < checked; j++)
            if (s[j] == '\n' || s[j] == '\r') { eol = j; break; }
        if (eol != (size_t)-1 || final) break;
    }
    close(fd);
    size_t n = eol != (size_t)-1 ? eol : all.n;
    line->n = 0;
    bput(line, all.p ? all.p : "", n);
    free(all.p);
    return 1;
}

static int py_isspace(unsigned c) {
    return c == ' ' || (c >= 0x09 && c <= 0x0D) || (c >= 0x1C && c <= 0x1F) || c == 0x85 || c == 0xA0 || c == 0x1680 ||
           (c >= 0x2000 && c <= 0x200A) || c == 0x2028 || c == 0x2029 || c == 0x202F || c == 0x205F || c == 0x3000;
}

/* open(p, encoding="utf-8", errors="replace").read().strip(); returns 0 on any OSError */
static int read_text(const char *p, buf *out) {
    int fd = open(p, O_RDONLY | O_CLOEXEC);
    if (fd < 0) return 0;
    struct stat st;
    if (fstat(fd, &st) == 0 && S_ISDIR(st.st_mode)) { close(fd); return 0; }
    buf raw = {0};
    for (;;) {
        char chunk[65536];
        ssize_t r = read(fd, chunk, sizeof chunk);
        if (r < 0 && errno == EINTR) continue;
        if (r < 0) { close(fd); free(raw.p); return 0; }
        if (r == 0) break;
        bput(&raw, chunk, (size_t)r);
    }
    close(fd);
    /* decode with replacement, universal newlines */
    buf t = {0};
    const unsigned char *s = (const unsigned char *)raw.p;
    for (size_t i = 0; i < raw.n;) {
        int bad = 0;
        const char *why;
        int k = u8_one(s, i, raw.n, &bad, &why);
        if (k > 0) {
            if (s[i] == '\r') {
                bput(&t, "\n", 1);
                i += (i + 1 < raw.n && s[i + 1] == '\n') ? 2 : 1;
                continue;
            }
            bput(&t, s + i, (size_t)k);
            i += (size_t)k;
        } else {
            bput(&t, "\xEF\xBF\xBD", 3);
            i += (size_t)bad;
        }
    }
    free(raw.p);
    /* strip Python whitespace at both ends (t is valid UTF-8 now) */
    const unsigned char *u = (const unsigned char *)(t.p ? t.p : "");
    size_t a = 0, z = t.n;
    while (a < z) {
        int bad; const char *why;
        int k = u8_one(u, a, z, &bad, &why);
        if (k <= 0 || !py_isspace(u8_cp(u + a, k))) break;
        a += (size_t)k;
    }
    while (z > a) {
        size_t b = z - 1;
        while (b > a && (u[b] & 0xC0) == 0x80) b--;
        if (!py_isspace(u8_cp(u + b, (int)(z - b)))) break;
        z = b;
    }
    out->n = 0;
    bput(out, u + a, z - a);
    free(t.p);
    return 1;
}

/* ---------- repr() of a str ---------- */
static int py_printable(unsigned c) {
    if (c < 0x20 || c == 0x7F) return 0;
    if (c < 0x7F) return 1;
    if (c <= 0xA0 || c == 0xAD) return 0;                                  /* C1, NBSP (Zs), soft hyphen (Cf) */
    if (c == 0x1680 || (c >= 0x2000 && c <= 0x200F) || (c >= 0x2028 && c <= 0x202F) ||
        (c >= 0x205F && c <= 0x206F) || c == 0x3000 || c == 0xFEFF || (c >= 0xFDD0 && c <= 0xFDEF))
        return 0;                                                          /* Zs, Zl, Zp, common Cf */
    if ((c >= 0xE000 && c <= 0xF8FF) || c >= 0xF0000) return 0;            /* private use (Co) */
    if (c == 0xFFFE || c == 0xFFFF || (c & 0xFFFE) == 0xFFFE) return 0;    /* noncharacters (Cn) */
    return 1;
}

static void py_repr(buf *o, const buf *s) {
    const unsigned char *u = (const unsigned char *)(s->p ? s->p : "");
    int sq = memchr(u, '\'', s->n) != NULL, dq = memchr(u, '"', s->n) != NULL;
    char q = (sq && !dq) ? '"' : '\'';
    bput(o, &q, 1);
    for (size_t i = 0; i < s->n;) {
        int bad; const char *why;
        int k = u8_one(u, i, s->n, &bad, &why);
        if (k <= 0) k = 1;      /* cannot happen: first_line checked the text */
        unsigned c = u8_cp(u + i, k);
        if (c == (unsigned char)q || c == '\\') { bput(o, "\\", 1); bput(o, u + i, 1); }
        else if (c == '\t') bstr(o, "\\t");
        else if (c == '\n') bstr(o, "\\n");
        else if (c == '\r') bstr(o, "\\r");
        else if (py_printable(c)) bput(o, u + i, (size_t)k);
        else if (c <= 0xFF) bfmt(o, "\\x%02x", c);
        else if (c <= 0xFFFF) bfmt(o, "\\u%04x", c);
        else bfmt(o, "\\U%08x", c);
        i += (size_t)k;
    }
    bput(o, &q, 1);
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
        bstr(&m, "/path: ");
        py_repr(&m, &rel);
        bstr(&m, " must be relative to the kernel");
        die_buf(&m);
    }
    buf entry = pjoin(kernel, rel.p, rel.n);
    buf fmt = {0};
    if (first_line(fmtf.p, &fmt) && !(fmt.n == 8 && !memcmp(fmt.p, "aos-exec", 8))) {
        buf desc = {0}, a = pjoin(decl.p, "description", 11), b2 = pjoin(kernel, ".aos/description", 16);
        int have = read_text(a.p, &desc) && desc.n;
        if (!have) have = read_text(b2.p, &desc) && desc.n;
        buf m = {0};
        bstr(&m, PROG ": error: the entry ");
        bput(&m, rel.p, rel.n);
        bstr(&m, " of kernel ");
        bstr(&m, kernel);
        bstr(&m, " has format ");
        py_repr(&m, &fmt);
        bstr(&m, "; aos-run only runs format \"aos-exec\" and does not guess how to use other ones\n");
        bstr(&m, PROG ": the kernel says: ");
        if (have) bput(&m, desc.p, desc.n); else bstr(&m, "(no description)");
        bstr(&m, "\n");
        out_err(&m);
        return 2;
    }
    struct stat st;
    if (memchr(entry.p, 0, entry.n) || lstat(entry.p, &st) != 0) {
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
