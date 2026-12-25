/* tiny.c: one aos request from C, the fastest client measured. cc -O2 -o tiny tiny.c; ./tiny X/.sock WORDS... ; env N=<n> repeats in one process */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <time.h>
#include <ctype.h>
#include <sys/socket.h>
#include <sys/un.h>
static void put(char **p, const char *a) {          /* one argument, quoted if needed */
    int q = !*a || *a == '"';
    for (const char *s = a; *s; s++) if (isspace((unsigned char)*s)) q = 1;
    if (!q) { *p = stpcpy(*p, a); return; }
    *(*p)++ = '"';
    for (; *a; a++) {
        unsigned char c = *a;
        if (c == '"' || c == '\\') { *(*p)++ = '\\'; *(*p)++ = c; }
        else if (c == '\n') *p = stpcpy(*p, "\\n");
        else if (c == '\t') *p = stpcpy(*p, "\\t");
        else if (c < 32) *p += sprintf(*p, "\\u%04x", c);
        else *(*p)++ = c;
    }
    *(*p)++ = '"';
}
static int fill(int fd, char *b, int *len, int *pos) {
    if (*pos < *len) return 1;
    int n = recv(fd, b, 65536, 0);
    if (n <= 0) return 0;
    *len = n; *pos = 0; return 1;
}
static int once(const char *path, const char *line, int ll) {
    struct sockaddr_un a = { .sun_family = AF_UNIX };
    strncpy(a.sun_path, path, sizeof a.sun_path - 1);
    int fd = socket(AF_UNIX, SOCK_STREAM, 0);
    if (connect(fd, (void *)&a, sizeof a) < 0) { fputs("cannot connect\n", stderr); close(fd); return 126; }
    if (send(fd, line, ll, MSG_NOSIGNAL) != ll) {}
    shutdown(fd, SHUT_WR);
    static char b[65536]; int len = 0, pos = 0, rc = 125;
    for (;;) {
        char h[33]; int i = 0;
        while (i < 32 && fill(fd, b, &len, &pos)) { h[i] = b[pos++]; if (h[i++] == '\n') break; }
        h[i] = 0;
        if (i < 4 || h[i-1] != '\n' || h[1] != ' ') break;
        long n = strtol(h + 2, 0, 10);
        if (h[0] == 'x') { rc = n; break; }
        if (h[0] != 'o' && h[0] != 'e') break;
        int out = h[0] == 'o' ? 1 : 2;
        while (n > 0 && fill(fd, b, &len, &pos)) {
            int k = len - pos < n ? len - pos : (int)n;
            if (write(out, b + pos, k) != k) return 1;
            pos += k; n -= k;
        }
    }
    close(fd);
    if (rc == 125) fputs("reply not whole\n", stderr);
    return rc;
}
int main(int argc, char **argv) {
    if (argc < 2) return 2;
    size_t sz = 2; for (int i = 2; i < argc; i++) sz += 6 * strlen(argv[i]) + 3;
    char *line = malloc(sz), *p = line;
    for (int i = 2; i < argc; i++) { if (i > 2) *p++ = ' '; put(&p, argv[i]); }
    *p++ = '\n';
    char *N = getenv("N");
    if (!N) return once(argv[1], line, p - line);
    int n = atoi(N), rc = 0; struct timespec t0, t1;
    clock_gettime(CLOCK_MONOTONIC, &t0);
    for (int i = 0; i < n; i++) rc = once(argv[1], line, p - line);
    clock_gettime(CLOCK_MONOTONIC, &t1);
    fprintf(stderr, "loop ms/call %.4f\n", ((t1.tv_sec-t0.tv_sec)*1e3 + (t1.tv_nsec-t0.tv_nsec)/1e6) / n);
    return rc;
}
