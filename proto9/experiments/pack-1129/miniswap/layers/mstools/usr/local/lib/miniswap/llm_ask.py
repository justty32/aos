#!/usr/bin/env python3
"""llm_ask: talk to an aos/llm socket (mini's llm kernel) over HTTP/1.1 on a unix socket; standard library only.

Where the socket is: --sock PATH, else the aos/llm declaration found by the usual rule ($AOS_ENV/.aos/interfaces/aos/llm,
or /.aos/interfaces/aos/llm when AOS_ENV is not set). The status file (requests_used / requests_limit) is --status PATH,
else the declaration's status, else <socket folder>/status.

  llm_ask.py where                     print where the socket and status file are, and whether they exist
  llm_ask.py ask MODEL TEXT            one POST /v1/chat/completions; one JSON line: code, answer or error, budget
  llm_ask.py demo MODEL BAD_MODEL      one good request, one with a model not allowed, then good ones until 429
  llm_ask.py bench MODEL N             N requests (after 2 warm-ups), one JSON line with every round trip in ms
  llm_ask.py peek PATH...              one JSON line per path: there or not, entries, can budget.json be read;
                                       @state = <socket folder>.state (where mini's llm kernel keeps budget and ledger)
"""

import http.client
import json
import os
import socket
import sys
import time

DECL = os.path.join(".aos", "interfaces", "aos", "llm")


class UnixHTTPConnection(http.client.HTTPConnection):
    def __init__(self, path, timeout=30):
        super().__init__("llm", timeout=timeout)
        self.unix_path = path

    def connect(self):
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(self.timeout)
        s.connect(self.unix_path)
        self.sock = s


def decl_dir():
    env = os.environ.get("AOS_ENV")
    return os.path.join(env if env else "/", DECL)


def decl(key):
    try:
        with open(os.path.join(decl_dir(), key)) as f:
            return f.read().strip()
    except OSError:
        return None


def where(args):
    sock = args.get("sock")
    how = "--sock"
    if not sock:
        p = decl("path")
        if p:
            sock = p if os.path.isabs(p) else os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
                os.path.dirname(decl_dir())))), p)
            how = "declaration " + decl_dir()
    status = args.get("status") or decl("status") or (os.path.join(os.path.dirname(sock), "status") if sock else None)
    return sock, status, how


def budget(status):
    out = {}
    try:
        for line in open(status):
            k, _, v = line.partition(":")
            if k in ("requests_used", "requests_limit"):
                out[k] = int(v.strip())
    except (OSError, ValueError, TypeError):
        return None
    return out


def post(sock, model, text):
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": text}]}).encode()
    c = UnixHTTPConnection(sock)
    try:
        c.request("POST", "/v1/chat/completions", body=body, headers={"Content-Type": "application/json"})
        r = c.getresponse()
        data = r.read()
    finally:
        c.close()
    try:
        j = json.loads(data)
    except ValueError:
        j = {"raw": data.decode(errors="replace")}
    if r.status == 200:
        msg = j["choices"][0]["message"]
        ans = msg.get("content") or json.dumps(msg.get("tool_calls"))
        return r.status, {"answer": ans, "model": j.get("model"), "usage": j.get("usage")}
    return r.status, {"error": (j.get("error") or {}).get("message", j)}


def one(sock, status, model, text):
    t0 = time.monotonic()
    code, info = post(sock, model, text)
    ms = (time.monotonic() - t0) * 1000
    rec = {"model": model, "code": code, "ms": round(ms, 3)}
    rec.update(info)
    rec["budget_after"] = budget(status)
    return rec


def main(argv):
    args, rest = {}, []
    i = 0
    while i < len(argv):
        if argv[i] in ("--sock", "--status") and i + 1 < len(argv):
            args[argv[i][2:]] = argv[i + 1]
            i += 2
        else:
            rest.append(argv[i])
            i += 1
    if not rest:
        print(__doc__, file=sys.stderr)
        return 2
    sock, status, how = where(args)
    if rest[0] == "where":
        print(json.dumps({"sock": sock, "status": status, "found_by": how, "sock_exists": bool(sock) and
                          os.path.exists(sock), "status_exists": bool(status) and os.path.exists(status)}))
        return 0
    if rest[0] == "peek":
        for p in rest[1:]:
            if p == "@state":
                p = (os.path.dirname(sock) + ".state") if sock else "/nonexistent"
            rec = {"path": p, "exists": os.path.lexists(p)}
            if os.path.isdir(p):
                try:
                    rec["entries"] = sorted(os.listdir(p))
                except OSError as e:
                    rec["entries"] = "error: " + e.strerror
                try:
                    with open(os.path.join(p, "budget.json")) as f:
                        rec["budget_json"] = f.read().strip()
                except OSError as e:
                    rec["budget_json"] = "error: " + e.strerror
            print(json.dumps(rec))
        return 0
    if not sock:
        print(json.dumps({"error": "no socket: give --sock or set AOS_ENV to a folder that declares aos/llm"}))
        return 2
    if rest[0] == "ask" and len(rest) == 3:
        print(json.dumps({"budget_before": budget(status), **one(sock, status, rest[1], rest[2])}))
        return 0
    if rest[0] == "demo" and len(rest) == 3:
        print(json.dumps({"step": "before", "budget": budget(status)}))
        print(json.dumps({"step": "good", **one(sock, status, rest[1], "hello from llm_ask")}))
        print(json.dumps({"step": "bad-model", **one(sock, status, rest[2], "hello from llm_ask")}))
        for n in range(1000):
            r = one(sock, status, rest[1], "again %d" % n)
            print(json.dumps({"step": "until-429", **r}))
            if r["code"] != 200:
                break
        return 0
    if rest[0] == "bench" and len(rest) == 3:
        n = int(rest[2])
        for _ in range(2):
            post(sock, rest[1], "warm up")
        ms = []
        for _ in range(n):
            t0 = time.monotonic()
            code, _ = post(sock, rest[1], "bench")
            ms.append(round((time.monotonic() - t0) * 1000, 4))
            if code != 200:
                print(json.dumps({"error": "got %d during bench" % code, "ms": ms}))
                return 1
        print(json.dumps({"ms": ms, "budget_after": budget(status)}))
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
