"""The model's tools read, write, edit. A relative path is taken from the work area (the agent's cwd); no limit
on where. edit only changes UTF-8 files."""
import errno
import os
import stat

DEFINITIONS = [
    {"type": "function", "function": {
        "name": "read", "description": "Read a text file (a relative path is taken from the agent's working directory).",
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}},
    {"type": "function", "function": {
        "name": "write", "description": "Write a whole file (creates or replaces it).",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"]}}},
    {"type": "function", "function": {
        "name": "edit", "description": "Replace old_string with new_string in a UTF-8 file; old_string must occur "
                                       "exactly once.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}, "old_string": {"type": "string"}, "new_string": {"type": "string"}},
            "required": ["path", "old_string", "new_string"]}}},
]
EDIT_MAX = 16 << 20


def path_of(agent, args):
    p = args["path"]
    if not isinstance(p, str) or not p:
        raise TypeError("path must be a non-empty string")
    return os.path.join(agent.cwd, p)


def open_regular(path, flags, mode=0o644):
    fd = os.open(path, flags | os.O_NONBLOCK | os.O_CLOEXEC, mode)   # a FIFO must not block the agent
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        os.close(fd)
        raise OSError(errno.EINVAL, "not a regular file", path)
    os.set_blocking(fd, True)
    return fd


def read_bytes(path, cap):
    with os.fdopen(open_regular(path, os.O_RDONLY), "rb") as f:
        return f.read(cap + 1)


def write_text(path, text):
    data = text.encode("utf-8", "surrogatepass")
    with os.fdopen(open_regular(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC), "wb") as f:
        f.write(data)
    return len(data)


async def read(agent, args):
    cap = agent.opts["output_cap"]
    data = read_bytes(path_of(agent, args), cap)
    text = data[:cap].decode("utf-8", "replace")
    return text + ("\n[truncated at %d bytes]" % cap if len(data) > cap else "")


async def write(agent, args):
    if not isinstance(args["content"], str):
        raise TypeError("content must be a string")
    return "wrote %d bytes to %s" % (write_text(path_of(agent, args), args["content"]), args["path"])


async def edit(agent, args):
    path, old, new = path_of(agent, args), args["old_string"], args["new_string"]
    if not isinstance(old, str) or not isinstance(new, str) or not old:
        raise TypeError("old_string must be a non-empty string and new_string a string")
    data = read_bytes(path, EDIT_MAX)
    if len(data) > EDIT_MAX:
        return "error: %s is larger than 16 MiB" % args["path"]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return ("error: %s: the file is not UTF-8 text; edit only works on UTF-8 files (use write or shell)"
                % args.get("path"))
    n = text.count(old)
    if n != 1:
        return "error: old_string found %d times in %s (must be exactly once)" % (n, args["path"])
    write_text(path, text.replace(old, new, 1))
    return "edited %s" % args["path"]


def attach(agent):
    for d, run in zip(DEFINITIONS, (read, write, edit)):
        agent.reg.model_tool(d, run)
