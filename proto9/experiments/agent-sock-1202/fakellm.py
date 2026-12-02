#!/usr/bin/env python3
"""fakellm.py - a tiny scripted OpenAI-style /chat/completions server for tests and e2e (stdlib, threads, writes no files)."""
import argparse
import json
import signal
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# What the fake model does, by the last user message (first match wins):
#   last message is a tool result      -> "after tool: <result>" (or, with LOOP in the user text, another tool call)
#   HANG / SLOW                        -> never answers / answers after 30 s (both end when the server stops)
#   FAIL500                            -> HTTP 500 with {"error": {"message": "fake failure"}}
#   ECHOAUTH                           -> HTTP 401 whose error message repeats the Authorization header (a key leak)
#   GARBAGE / NOCHOICES / ERROR200     -> 200 with non-JSON / {} / {"error": ...}
#   CLOSE                              -> closes the connection without answering
#   SURR                               -> content with a lone surrogate escape "\ud83d"
#   LISTCONTENT / NOCONTENT            -> content as a list of parts / neither content nor tool_calls
#   BADCALLS / ARGSDICT                -> tool_calls not usable / arguments given as an object
#   RUNTOOL                            -> shell "echo tool-ran"
#   SH:<command>                       -> shell <command>
#   TOOL:<name> <arguments json>       -> that tool with those arguments (raw string)
#   anything else                      -> "fake: <text>"
# CHUNKED anywhere in the user text, or --chunked: the reply body uses Transfer-Encoding: chunked.
# NOLEN: no Content-Length, the body ends when the connection closes.


def tool_call(name, args, cid="c1", raw=False):
    return {"role": "assistant", "content": None, "tool_calls": [
        {"id": cid, "type": "function", "function": {"name": name, "arguments": args if raw else json.dumps(args)}}]}


def completion(msg, finish="stop"):
    return {"id": "fake", "object": "chat.completion", "created": int(time.time()), "model": "fake",
            "choices": [{"index": 0, "message": msg, "finish_reason": finish}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def do_POST(self):
        srv = self.server
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n))
        with srv.lock:
            srv.requests.append({"path": self.path, "auth": self.headers.get("Authorization"),
                                 "content_type": self.headers.get("Content-Type"), "body": body,
                                 "at": time.monotonic()})
        msgs = body.get("messages") or []
        users = [m.get("content") or "" for m in msgs if m.get("role") == "user"]
        user = users[-1] if users else ""
        last = msgs[-1] if msgs else {}
        chunked = srv.chunked or "CHUNKED" in user
        nolen = "NOLEN" in user
        if last.get("role") == "tool":
            if "LOOP" in user:
                return self.reply(completion(tool_call("shell", {"command": "true"}), "tool_calls"), chunked, nolen)
            return self.reply(completion({"role": "assistant", "content": "after tool: " + str(last["content"])[:300]}),
                              chunked, nolen)
        if "HANG" in user:
            srv.stop_event.wait(3600)
            return self.close_connection_now()
        if "SLOW" in user:
            if srv.stop_event.wait(30):
                return self.close_connection_now()
        if "ECHOAUTH" in user:
            return self.reply({"error": {"message": "bad key; received %s" % self.headers.get("Authorization")}},
                              chunked, nolen, 401)
        if "FAIL500" in user:
            return self.reply({"error": {"message": "fake failure", "type": "server_error"}}, chunked, nolen, 500)
        if "GARBAGE" in user:
            return self.raw(b"this is not json", chunked, nolen)
        if "NOCHOICES" in user:
            return self.reply({"object": "chat.completion"}, chunked, nolen)
        if "ERROR200" in user:
            return self.reply({"error": {"message": "upstream failed"}}, chunked, nolen)
        if "CLOSE" in user:
            return self.close_connection_now()
        if "SURR" in user:
            return self.raw(b'{"choices": [{"message": {"role": "assistant", "content": "half \\ud83d emoji"}}]}',
                            chunked, nolen)
        if "LISTCONTENT" in user:
            return self.reply(completion({"role": "assistant", "content": [
                {"type": "text", "text": "hello "}, {"type": "image_url", "image_url": {}},
                {"type": "text", "text": "from a list"}]}), chunked, nolen)
        if "NOCONTENT" in user:
            return self.reply(completion({"role": "assistant"}), chunked, nolen)
        if "BADCALLS" in user:
            return self.reply(completion({"role": "assistant", "content": None, "tool_calls": ["not a call"]}),
                              chunked, nolen)
        if "ARGSDICT" in user:
            m = tool_call("shell", None)
            m["tool_calls"][0]["function"]["arguments"] = {"command": "echo dict-args"}
            del m["tool_calls"][0]["id"]
            return self.reply(completion(m, "tool_calls"), chunked, nolen)
        if "RUNTOOL" in user or "LOOP" in user:
            cmd = "echo tool-ran" if "RUNTOOL" in user else "true"
            return self.reply(completion(tool_call("shell", {"command": cmd}), "tool_calls"), chunked, nolen)
        if user.startswith("SH:"):
            return self.reply(completion(tool_call("shell", {"command": user[3:]}), "tool_calls"), chunked, nolen)
        if user.startswith("TOOL:"):
            name, _, args = user[5:].partition(" ")
            return self.reply(completion(tool_call(name, args, raw=True), "tool_calls"), chunked, nolen)
        return self.reply(completion({"role": "assistant", "content": "fake: " + user, "refusal": None,
                                      "annotations": []}), chunked, nolen)

    def close_connection_now(self):
        self.close_connection = True

    def reply(self, obj, chunked, nolen, status=200):
        return self.raw(json.dumps(obj).encode(), chunked, nolen, status)

    def raw(self, data, chunked, nolen, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        if chunked:
            self.send_header("Transfer-Encoding", "chunked")
        elif not nolen:
            self.send_header("Content-Length", str(len(data)))
        self.send_header("Connection", "close")
        self.end_headers()
        if chunked:
            step = max(1, len(data) // 3)
            for i in range(0, len(data), step):
                part = data[i:i + step]
                self.wfile.write(b"%x;ext=1\r\n%s\r\n" % (len(part), part))
                self.wfile.flush()
            self.wfile.write(b"0\r\nX-Trailer: 1\r\n\r\n")
        else:
            self.wfile.write(data)
        self.close_connection = True


class FakeLLM(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port=0, chunked=False):
        super().__init__(("127.0.0.1", port), Handler)
        self.requests, self.lock, self.chunked = [], threading.Lock(), chunked
        self.stop_event = threading.Event()
        self.url = "http://127.0.0.1:%d/v1" % self.server_address[1]

    def start(self):
        self.thread = threading.Thread(target=self.serve_forever, daemon=True)
        self.thread.start()
        return self

    def stop(self):
        self.stop_event.set()
        self.shutdown()
        self.server_close()


def main():
    ap = argparse.ArgumentParser(description="scripted /chat/completions server")
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--chunked", action="store_true")
    a = ap.parse_args()
    srv = FakeLLM(a.port, a.chunked)
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    print(srv.url, flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    srv.stop_event.set()
    srv.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
