This file covers the "ls paging and -j" branch of the kernel spec: printing `ls` output one page at a time, and `-j`, which prints one JSON object per line; details are at the end.

# kernel: ls paging and -j

← [kernel](readme.md)

`ls` and `ls -l` themselves, and proc id: see main. `--cwd`, `--env`: see the branch [exec.md](exec.md); `--log`: see the branch [log.md](log.md).

## ls paging and -j

```
ls [-l|-j] [-c <count> [-p <page>]]
```

- Sort by proc id, with `<count>` procs per page, and print page `<page>`. Pages start at 1; without `-p`, print page 1.
- Without `-c`, print all procs.
- `-j`: one proc per line, as one JSON object.

## Details

### ls paging and -j

Paging:

- Past the last page, print nothing and return exit code 0. With no procs under the kernel, page 1 is also empty.
- If `<count>` or `<page>` is not an integer of at least 1, `-p` is given without `-c`, or `-l` and `-j` are given together, return a non-zero exit code and explain in English on stdout.
- No total is printed; to find it, use `ls | wc -l`.
- If the registry list changes between calls, pages shift.

Keys of `-j`:

| Key | Value | When present |
|---|---|---|
| `"id"` | proc id | Always |
| `"kind"` | `exec` or `add` | Always |
| `"status"` | `running`, `stopped`, `sleeping`; added procs have `added` | Always |
| `"target"` | target | Always |
| `"cwd"` | Given by `--cwd` | Only if present |
| `"log"` | The name given by `--log` | Only if present |
| `"env"` | The variable names given by `--env`, as an array of strings sorted by name; no values | Only if present |

- An implementation may add fields of its own.
- The columns of `-l` follow "ls -l" and "Added procs in ls -l" in main, unchanged.
- To save the output, the caller redirects it to a file (for example `> procs.jsonl`); the kernel does not save it.
