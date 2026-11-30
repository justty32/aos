// fuselayer: a tiny read-only FUSE file system that is a live aos layer: .aos/interfaces/aos/description, .aos/interfaces/aos/layer, .aos/at, and /counter whose content changes on every open.
// build: cc -O2 -Wall -o fuselayer fuselayer.c $(pkg-config --cflags --libs fuse3)
// run:   fuselayer MOUNTPOINT -f [-o fsname=NAME]      stop: fusermount3 -u MOUNTPOINT
// Written for the pack-1129 experiment against the fuse3 high-level API (FUSE_USE_VERSION 31); no allow_other.
#define FUSE_USE_VERSION 31
#include <errno.h>
#include <fuse.h>
#include <stdatomic.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <time.h>
#include <unistd.h>

struct node {
  const char *path;
  int dir;
  const char *text;  // NULL for /counter (made on open)
};

static const struct node NODES[] = {
    {"/", 1, NULL},
    {"/.aos", 1, NULL},
    {"/.aos/interfaces", 1, NULL},
    {"/.aos/interfaces/aos", 1, NULL},
    {"/.aos/interfaces/aos/description", 0, "fuse layer: a live FUSE folder whose /counter changes on every open\n"},
    {"/.aos/interfaces/aos/layer", 0, ""},
    {"/.aos/at", 0, "/live/fuse\n"},
    {"/hello", 0, "hello from the fuse layer\n"},
    {"/counter", 0, NULL},
};
#define NNODES (sizeof NODES / sizeof NODES[0])

static atomic_long opens;

static const struct node *find(const char *path) {
  for (size_t i = 0; i < NNODES; i++)
    if (!strcmp(NODES[i].path, path)) return &NODES[i];
  return NULL;
}

static int is_child(const char *dir, const char *p) {
  size_t n = strlen(dir);
  if (!strcmp(dir, "/")) n = 0;
  if (strncmp(p, dir, n) || p[n] != '/' || !p[n + 1]) return 0;
  return strchr(p + n + 1, '/') == NULL;
}

static void *fl_init(struct fuse_conn_info *conn, struct fuse_config *cfg) {
  (void)conn;
  cfg->entry_timeout = 1;
  cfg->attr_timeout = 1;
  cfg->negative_timeout = 1;
  return NULL;
}

static int fl_getattr(const char *path, struct stat *st, struct fuse_file_info *fi) {
  (void)fi;
  const struct node *n = find(path);
  if (!n) return -ENOENT;
  memset(st, 0, sizeof *st);
  st->st_uid = getuid();
  st->st_gid = getgid();
  st->st_mtime = st->st_ctime = time(NULL);
  if (n->dir) {
    st->st_mode = S_IFDIR | 0555;
    st->st_nlink = 2;
  } else {
    st->st_mode = S_IFREG | 0444;
    st->st_nlink = 1;
    st->st_size = n->text ? (off_t)strlen(n->text) : 0;
  }
  return 0;
}

static int fl_readdir(const char *path, void *buf, fuse_fill_dir_t fill, off_t off, struct fuse_file_info *fi,
                      enum fuse_readdir_flags flags) {
  (void)off, (void)fi, (void)flags;
  const struct node *d = find(path);
  if (!d || !d->dir) return -ENOTDIR;
  fill(buf, ".", NULL, 0, 0);
  fill(buf, "..", NULL, 0, 0);
  for (size_t i = 0; i < NNODES; i++)
    if (is_child(path, NODES[i].path)) fill(buf, strrchr(NODES[i].path, '/') + 1, NULL, 0, 0);
  return 0;
}

static int fl_open(const char *path, struct fuse_file_info *fi) {
  const struct node *n = find(path);
  if (!n) return -ENOENT;
  if (n->dir) return -EISDIR;
  if ((fi->flags & O_ACCMODE) != O_RDONLY) return -EROFS;
  if (!n->text) {
    fi->direct_io = 1;  // size is not known ahead: read straight from here every time
    fi->fh = (uint64_t)atomic_fetch_add(&opens, 1) + 1;
  } else {
    fi->keep_cache = 1;
  }
  return 0;
}

static int fl_read(const char *path, char *buf, size_t size, off_t off, struct fuse_file_info *fi) {
  const struct node *n = find(path);
  if (!n) return -ENOENT;
  char tmp[128];
  const char *text = n->text;
  if (!text) {
    struct timespec t;
    clock_gettime(CLOCK_REALTIME, &t);
    snprintf(tmp, sizeof tmp, "count %lu time %ld.%03ld\n", (unsigned long)fi->fh, (long)t.tv_sec, t.tv_nsec / 1000000);
    text = tmp;
  }
  size_t len = strlen(text);
  if ((size_t)off >= len) return 0;
  if (off + size > len) size = len - off;
  memcpy(buf, text + off, size);
  return (int)size;
}

static int fl_statfs(const char *path, struct statvfs *s) {
  (void)path;
  memset(s, 0, sizeof *s);
  s->f_bsize = 4096;
  s->f_namemax = 255;
  return 0;
}

static const struct fuse_operations OPS = {
    .init = fl_init,
    .getattr = fl_getattr,
    .readdir = fl_readdir,
    .open = fl_open,
    .read = fl_read,
    .statfs = fl_statfs,
};

int main(int argc, char *argv[]) { return fuse_main(argc, argv, &OPS, NULL); }
