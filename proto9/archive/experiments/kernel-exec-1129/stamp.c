/* stamp.c: prints CLOCK_MONOTONIC in nanoseconds the moment it runs, so run.py can measure "call -> command's exec" (no time namespace in use: the same clock inside and outside). */
#include <stdio.h>
#include <time.h>

int main(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    printf("stamp %lld\n", (long long)t.tv_sec * 1000000000LL + t.tv_nsec);
    return 0;
}
