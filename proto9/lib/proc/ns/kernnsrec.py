# kernnsrec: the record P/ns/list.json and the temp folder P/ns/tmp, written and emptied without following a link.
import os, shutil, stat

import kernfd
import nslist
from nslist import NsError

NS_DIR, RECORD, TMP = 'ns', 'list.json', 'tmp'     # P/ns/list.json, P/ns/tmp ("The record is at X/ns/list.json")


def fresh_tmp(nfd, ns):
    """P/ns/tmp emptied (what is in it deleted without following a link) and made again. -> an O_PATH fd of it."""
    path = os.path.join(ns, TMP)
    try:
        st = os.stat(TMP, dir_fd=nfd, follow_symlinks=False)
    except FileNotFoundError:
        st = None
    try:
        if st is not None and stat.S_ISDIR(st.st_mode):
            shutil.rmtree(TMP, dir_fd=nfd)
        elif st is not None:
            os.unlink(TMP, dir_fd=nfd)
        os.mkdir(TMP, 0o700, dir_fd=nfd)
        return kernfd.walk(nfd, [TMP])
    except (kernfd.LinkError, OSError) as x:
        raise NsError(f'its temp folder {path} cannot be emptied and made again ({x})')


def write_record(nfd, P, m):
    """P/ns/list.json: the merged list, through a temp file in P/ns, never through a link."""
    tmp = f'.{RECORD}.{os.getpid()}.tmp'
    try:
        dfd = os.open(f'/proc/self/fd/{nfd}', os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
        try:
            try:
                os.unlink(tmp, dir_fd=dfd)
            except FileNotFoundError:
                pass
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o644, dir_fd=dfd)
            with os.fdopen(fd, 'w', encoding='utf-8') as fh:
                fh.write(nslist.record_text(m))
            os.rename(tmp, RECORD, src_dir_fd=dfd, dst_dir_fd=dfd)
        finally:
            os.close(dfd)
    except OSError as x:
        raise NsError(f'its record {os.path.join(P, NS_DIR, RECORD)} cannot be written ({x.strerror or x})')


def drop_record(P):
    """A start not shut in: the old P/ns/list.json goes ("For a start that is not shut in ... removed")."""
    try:
        nfd = kernfd.walk(P, [NS_DIR])
    except (kernfd.LinkError, OSError):
        return
    try:
        dfd = os.open(f'/proc/self/fd/{nfd}', os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
        try:
            if not stat.S_ISDIR(os.stat(RECORD, dir_fd=dfd, follow_symlinks=False).st_mode):
                os.unlink(RECORD, dir_fd=dfd)
        finally:
            os.close(dfd)
    except OSError:
        pass
    finally:
        os.close(nfd)
