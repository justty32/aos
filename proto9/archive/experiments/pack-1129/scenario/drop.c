/* drop: a launcher at a program's path that drops a note into the agent's basket (no waiting), then runs the real program.
 *
 * Reached through a symlink (/usr/local/bin/tool -> ../libexec/scn/drop); the name it was started as (AT_EXECFN, else
 * argv[0]) picks the real program /usr/local/libexec/scn/real/<name>. Before exec it writes one JSON line into the
 * basket folder ($SCN_BASKET, default /work/basket): a hidden temp file, then rename to <t>-<pid>-<name>.drop (so a
 * watcher never sees half a note). It does not connect to anyone and does not wait for an answer (fire and forget).
 *
 * The note: {"name", "pid" (as seen inside the proc), "t_drop" (CLOCK_MONOTONIC seconds when the launcher started),
 * "argv"}. The real program gets SCN_DROP_T0 / SCN_DROP_T1 (monotonic seconds: launcher start, note renamed) and
 * SCN_DROP_FILE (the note's path, or "-" when it could not be written).
 *
 * Fail open (the note is a notice, not a permission): basket missing or not writable -> one line on stderr, the real
 * program still runs. No real program -> 127.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/auxv.h>
#include <time.h>
#include <unistd.h>

#define REAL_DIR "/usr/local/libexec/scn/real/"

static double now(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec / 1e9;
}

static const char *base(const char *p) {
    const char *s = strrchr(p, '/');
    return s ? s + 1 : p;
}

/* write s as a JSON string */
static void jstr(FILE *f, const char *s) {
    fputc('"', f);
    for (; *s; s++) {
        unsigned char c = (unsigned char)*s;
        if (c == '"' || c == '\\') fprintf(f, "\\%c", c);
        else if (c < 0x20) fprintf(f, "\\u%04x", c);
        else fputc(c, f);
    }
    fputc('"', f);
}

int main(int argc, char **argv) {
    double t0 = now();
    const char *fn = (const char *)getauxval(AT_EXECFN);
    if (!fn || !*fn) fn = argc > 0 ? argv[0] : "drop";
    const char *name = base(fn);
    const char *basket = getenv("SCN_BASKET");
    if (!basket || !*basket) basket = "/work/basket";

    char tmp[4096], fin[4096], real[4096];
    snprintf(real, sizeof real, "%s%s", REAL_DIR, name);
    snprintf(tmp, sizeof tmp, "%s/.%s.%d.tmp", basket, name, (int)getpid());
    snprintf(fin, sizeof fin, "%s/%.6f-%d-%s.drop", basket, t0, (int)getpid(), name);

    const char *dropped = "-";
    int fd = open(tmp, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC, 0644);
    if (fd < 0) {
        fprintf(stderr, "drop: %s: cannot write a note into %s: %s; running anyway (fail open)\n", name, basket,
                strerror(errno));
    } else {
        FILE *f = fdopen(fd, "w");
        fputs("{\"name\": ", f);
        jstr(f, name);
        fprintf(f, ", \"pid\": %d, \"t_drop\": %.6f, \"argv\": [", (int)getpid(), t0);
        for (int i = 0; i < argc; i++) {
            if (i) fputs(", ", f);
            jstr(f, argv[i]);
        }
        fputs("]}\n", f);
        if (fclose(f) != 0 || rename(tmp, fin) != 0) {
            fprintf(stderr, "drop: %s: note into %s failed: %s; running anyway (fail open)\n", name, basket,
                    strerror(errno));
            unlink(tmp);
        } else {
            dropped = fin;
        }
    }
    double t1 = now();
    char b0[64], b1[64];
    snprintf(b0, sizeof b0, "%.6f", t0);
    snprintf(b1, sizeof b1, "%.6f", t1);
    setenv("SCN_DROP_T0", b0, 1);
    setenv("SCN_DROP_T1", b1, 1);
    setenv("SCN_DROP_FILE", dropped, 1);
    execv(real, argv);
    fprintf(stderr, "drop: %s: cannot run %s: %s\n", name, real, strerror(errno));
    return 127;
}
