"""The model as an OpenAI-shaped HTTP endpoint: POST {base}/chat/completions, not streamed, over asyncio streams
in the agent's own thread (no thread pool, no child process). Each call also keeps the reply's "usage" (token
counts) as .usage (None when the reply has none)."""
import asyncio
import errno
import ipaddress
import json
import socket
import ssl
import time
import urllib.parse

from core.errors import BrainError
from core.settings import shown_url
from core.text import clean, clean_str, jline, log, now, short

MAX_REPLY = 64 << 20                      # largest HTTP reply body accepted from the model endpoint


class HttpError(Exception):
    pass


def quote_target(s):
    """Percent-encode what may not appear raw in an HTTP request target: spaces, control characters, non-ASCII."""
    return "".join(c if 0x21 <= ord(c) < 0x7f else urllib.parse.quote(c, safe="") for c in s)


class HttpBrain:
    """POST {base}/chat/completions (OpenAI shape, not streamed) over asyncio streams in the agent's own thread.
    No thread pool, no child process; cancelling the awaiting task closes the connection at once.
    Proxy variables (HTTP_PROXY, ...) are not used. For https, OpenSSL's default trust store is used; it honours
    SSL_CERT_FILE and SSL_CERT_DIR. The API key is replaced by *** in error messages (and so in the log); the
    model's own messages and tool calls are never changed. A key shorter than MASK_MIN characters is not replaced
    at all (it would change ordinary words: review 3, M3)."""

    MASK_MIN = 16                        # shorter keys are not masked (said once on stderr)
    NOLEN_QUIET_S = 0.2                  # body without a length: after this much quiet, a complete JSON body is done

    def __init__(self, url, model, api_key=None, timeout=300.0):
        url = clean_str(url)
        u = urllib.parse.urlsplit(url)
        if u.scheme not in ("http", "https") or not u.hostname:
            raise ValueError("the model address must look like http://HOST[:PORT]/PATH or https://...; got %r"
                             % shown_url(url))                       # no user:password@ (review 4, L13)
        if not u.hostname.isascii():
            raise ValueError("the host name in %r must be ASCII (use its xn-- form)" % shown_url(url))
        if api_key is not None and not (api_key.isascii() and api_key.isprintable()):
            raise ValueError("OPENAI_API_KEY must be printable ASCII")
        self.https = u.scheme == "https"
        self.host = u.hostname
        try:
            self.port = u.port or (443 if self.https else 80)
        except ValueError:
            raise ValueError("bad port in %r" % shown_url(url))
        path = u.path.rstrip("/")
        if not path.endswith("/chat/completions"):      # a full address is used as it is
            path += "/chat/completions"
        path = quote_target(path)
        self.target = path + ("?" + quote_target(u.query) if u.query else "")
        self.host_header = u.netloc.rsplit("@", 1)[-1]
        self.label = "%s://%s%s" % (u.scheme, self.host_header, path)
        self.model, self.api_key, self.timeout = model, api_key, timeout
        self.mask = api_key if api_key and len(api_key) >= self.MASK_MIN else None
        if api_key and not self.mask:
            log("the API key is shorter than %d characters: it is not replaced by *** in error messages and the "
                "log (that would change ordinary words)" % self.MASK_MIN)
        self.ssl = ssl.create_default_context() if self.https else None
        self.spawned = 0
        self.usage = None                # the last reply's "usage" (token counts), or None
        self.extra = {}                  # more fields for the request body (temperature, ...); never model etc.
        self.stats = {"calls": 0, "errors": 0, "last_error": None, "last_seconds": None,
                      "last_finish_reason": None, "last_message_keys": None}

    def describe(self):
        return {"url": self.label, "model": self.model, **self.stats}

    def redact(self, obj):
        """The API key replaced by *** in every string inside obj (not in dict keys); a short key is left alone."""
        if not self.mask:
            return obj
        if isinstance(obj, str):
            return obj.replace(self.mask, "***")
        if isinstance(obj, dict):
            return {k: self.redact(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [self.redact(v) for v in obj]
        return obj

    def _show(self, data, n):
        """Bytes from the server, for an error message: decoded, key removed, then shortened."""
        return repr(short(self.redact(data.decode("latin-1")), n))

    async def __call__(self, messages, tools):
        body = {**self.extra, "model": self.model, "messages": messages, "stream": False}
        if tools:
            body["tools"] = tools
        data = jline(body)[:-1]
        self.stats["calls"] += 1
        self.usage = None
        t0 = time.monotonic()
        try:
            try:
                async with asyncio.timeout(self.timeout):
                    status, headers, raw = await self._post(data)
            except TimeoutError:
                if time.monotonic() - t0 >= self.timeout * 0.99:
                    raise BrainError("no reply from %s within %g s" % (self.label, self.timeout))
                raise BrainError("connecting to %s timed out" % self.label)
            except ConnectionRefusedError:
                raise BrainError("connection refused by %s:%d (is the endpoint running?)" % (self.host, self.port))
            except socket.gaierror as e:
                raise BrainError("cannot resolve %s: %s" % (self.host, e.strerror or e))
            except ssl.SSLError as e:
                raise BrainError("TLS error talking to %s: %s" % (self.label, e.reason or e))
            except asyncio.IncompleteReadError:
                raise BrainError("%s closed the connection in the middle of the reply" % self.label)
            except (HttpError, ValueError, asyncio.LimitOverrunError) as e:
                raise BrainError("bad HTTP reply from %s: %s" % (self.label, e))
            except OSError as e:
                raise BrainError("talking to %s failed: %s" % (self.label, e.strerror or e))
            msg = self._parse(status, headers, raw)
        except BrainError as e:
            text = self.redact(str(e))
            self.stats["errors"] += 1
            self.stats["last_error"] = "%s %s" % (now(), text)
            raise BrainError(text) from None
        finally:
            self.stats["last_seconds"] = round(time.monotonic() - t0, 3)
        return msg

    def _addresses(self):
        try:
            ipaddress.ip_address(self.host)
            return [self.host]
        except ValueError:
            pass
        if self.host == "localhost":
            return ["127.0.0.1", "::1"]
        # Other names: a blocking lookup in the agent's thread (no thread pool). Usually /etc/hosts or a local cache.
        infos = socket.getaddrinfo(self.host, self.port, type=socket.SOCK_STREAM)
        return list(dict.fromkeys(i[4][0] for i in infos))

    async def _post(self, data):
        first = None
        for addr in self._addresses():                   # e.g. localhost: 127.0.0.1, then ::1
            try:
                reader, writer = await asyncio.open_connection(
                    addr, self.port, ssl=self.ssl, server_hostname=self.host if self.ssl else None, limit=1 << 16)
                break
            except ssl.SSLError:
                raise                                    # reached the server; trying another address won't help
            except OSError as e:
                first = first or e
        else:
            raise first or OSError(errno.EHOSTUNREACH, "no address")
        try:
            head = ["POST %s HTTP/1.1" % self.target, "Host: %s" % self.host_header, "User-Agent: agentd",
                    "Content-Type: application/json", "Accept: application/json", "Accept-Encoding: identity",
                    "Connection: close", "Content-Length: %d" % len(data)]
            if self.api_key:
                head.append("Authorization: Bearer %s" % self.api_key)
            writer.write(("\r\n".join(head) + "\r\n\r\n").encode("latin-1") + data)
            await writer.drain()
            while True:
                status, headers = await self._read_head(reader)
                if not (100 <= status < 200):
                    break
            return status, headers, await self._read_body(reader, headers)
        finally:
            writer.transport.abort()

    async def _read_head(self, reader):
        line = await reader.readline()
        if not line:
            raise HttpError("connection closed before a reply")
        parts = line.decode("latin-1").split(None, 2)
        if len(parts) < 2 or not parts[0].startswith("HTTP/") or not parts[1].isdigit():
            raise HttpError("not an HTTP status line: %s" % self._show(line, 80))
        headers, size = {}, 0
        while True:
            h = await reader.readline()
            size += len(h)
            if not h:
                raise HttpError("connection closed inside the headers")
            if h in (b"\r\n", b"\n"):
                break
            if size > 1 << 16 or len(headers) > 200:
                raise HttpError("headers too large")
            k, _, v = h.decode("latin-1").partition(":")
            headers[k.strip().lower()] = v.strip()
        return int(parts[1]), headers

    async def _read_body(self, reader, headers):
        if "chunked" in headers.get("transfer-encoding", "").lower():
            out = bytearray()
            while True:
                line = await reader.readline()
                if not line:
                    raise HttpError("connection closed inside a chunked reply")
                try:
                    n = int(line.split(b";")[0].strip(), 16)
                except ValueError:
                    raise HttpError("bad chunk size line %s" % self._show(line, 40))
                if n == 0:
                    while (await reader.readline()) not in (b"\r\n", b"\n", b""):
                        pass                                     # trailers
                    return bytes(out)
                if len(out) + n > MAX_REPLY:
                    raise HttpError("reply larger than %d bytes" % MAX_REPLY)
                out += await reader.readexactly(n)
                await reader.readexactly(2)
        if "content-length" in headers:
            try:
                n = int(headers["content-length"])
            except ValueError:
                raise HttpError("bad Content-Length %s" % self._show(headers["content-length"].encode("latin-1"), 40))
            if n > MAX_REPLY or n < 0:
                raise HttpError("reply of %d bytes refused" % n)
            return await reader.readexactly(n)
        # No length: the body ends when the server closes. A server that keeps the connection open anyway is not
        # waited for: once the body is a complete JSON document and nothing more came for NOLEN_QUIET_S, it is done.
        out = bytearray()
        while True:
            try:
                if out:
                    chunk = await asyncio.wait_for(reader.read(65536), self.NOLEN_QUIET_S)
                else:
                    chunk = await reader.read(65536)
            except TimeoutError:
                try:
                    json.loads(out.decode("utf-8"))
                    return bytes(out)
                except (ValueError, RecursionError):
                    continue
            if not chunk:
                return bytes(out)
            out += chunk
            if len(out) > MAX_REPLY:
                raise HttpError("reply larger than %d bytes" % MAX_REPLY)

    def _parse(self, status, headers, raw):
        text = raw.decode("utf-8", "replace")                # redacted only where it goes into an error
        try:
            obj = json.loads(text)
        except (ValueError, RecursionError):
            obj = None

        def err_detail():
            e = obj.get("error") if isinstance(obj, dict) else None
            if isinstance(e, dict):
                e = e.get("message") or e.get("type") or json.dumps(e)
            return short(self.redact(str(e))) if e else ""
        if 300 <= status < 400:
            where = self.redact(headers.get("location") or "")
            raise BrainError("HTTP %d from %s: redirected to %s; agentd does not follow redirects (give that "
                             "address with --llm-url)" % (status, self.label, short(where, 300) or "(no Location)"))
        if not 200 <= status < 300:
            raise BrainError("HTTP %d from %s: %s" % (status, self.label,
                                                      err_detail() or short(self.redact(text)) or "(empty)"))
        if not isinstance(obj, dict):
            raise BrainError("reply from %s is not a JSON object: %s"
                             % (self.label, short(self.redact(text), 100) or "(empty)"))
        choices = obj.get("choices")
        if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict) \
                or not isinstance(choices[0].get("message"), dict):
            d = err_detail()
            raise BrainError("reply from %s has no choices[0].message%s" % (self.label, ": " + d if d else ""))
        msg = choices[0]["message"]
        self.usage = obj.get("usage") if isinstance(obj.get("usage"), dict) else None
        self.stats["last_finish_reason"] = self.redact(choices[0].get("finish_reason"))
        self.stats["last_message_keys"] = sorted(self.redact(list(msg)))
        return clean(msg)

