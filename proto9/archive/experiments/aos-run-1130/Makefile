# aos-run in C: one file, libc only, static. Output in build/ (ignored by the repo's .gitignore "build/").
CC ?= cc
CFLAGS ?= -O2 -Wall -Wextra -Wno-unused-parameter
LDFLAGS ?= -static

build/aos-run: aos-run.c
	@mkdir -p build
	$(CC) $(CFLAGS) -o $@ $< $(LDFLAGS)

clean:
	rm -rf build

.PHONY: clean
