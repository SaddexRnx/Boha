"""HTTPS, headers, methods and bodies, against a server that checks every byte it gets."""

import asyncio
import ssl
import json
import subprocess
import threading
import time
import hashlib
import os
import socket

D = os.path.dirname(os.path.abspath(__file__))
B = os.environ.get("BOHA", "../boha-linux-x64")
O = os.environ.get("OHA", "oha")
CA = D + "/ng/tls/ca.pem"
st = {}
mode = ["ok"]


def reset(m):
    mode[0] = m
    st.clear()
    st.update(n=0, conns=0, heads=set(), bodies=set(), lens=set())


async def h(r, w):
    st["conns"] += 1
    try:
        while True:
            head = (await r.readuntil(b"\r\n\r\n")).decode()
            st["n"] += 1
            m = st["n"]
            st["heads"].add(head)
            n = next((int(l.split(":")[1]) for l in head.split("\r\n") if l.lower().startswith("content-length")), 0)
            b = await r.readexactly(n)
            st["bodies"].add(hashlib.md5(b).hexdigest())
            st["lens"].add(n)
            if mode[0] == "mix":
                if m % 3 == 0:
                    w.write(b"HTTP/1.1 500 No\r\nContent-Length: 200000\r\n\r\n" + b"x" * 200000)
                elif m % 3 == 1:
                    w.write(b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n5\r\nhel")
                    await w.drain()
                    await asyncio.sleep(0.001)
                    w.write(b"lo\r\n0\r\n\r\n")
                else:
                    w.write(b"HTTP/1.1 404 No\r\nContent-Length: 0\r\n\r\n")
            elif mode[0] == "drop" and m % 10 == 0:
                break
            elif mode[0] == "end":
                w.write(b"HTTP/1.1 200 OK\r\n\r\nuntil the end")
                await w.drain()
                break
            elif head.startswith("HEAD"):
                w.write(b"HTTP/1.1 200 OK\r\nContent-Length: 5000\r\n\r\n")
            else:
                w.write(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok")
            await w.drain()
    except (asyncio.IncompleteReadError, ConnectionError, ssl.SSLError):
        pass
    finally:
        w.close()


async def serve():
    c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    c.load_cert_chain(D + "/ng/tls/good.pem", D + "/ng/tls/good.key")
    await asyncio.start_server(h, "127.0.0.1", 9500, ssl=c, backlog=2000)
    await asyncio.start_server(h, "127.0.0.1", 9501, backlog=2000)
    await asyncio.Event().wait()


reset("ok")
threading.Thread(target=lambda: asyncio.run(serve()), daemon=True).start()
time.sleep(0.5)


def go(label, m, args, tools=("boha", "oha"), both=True):
    for u in ("https://localhost:9500/a?b=1", "http://localhost:9501/a?b=1") if both else ("https://localhost:9500/a?b=1",):
        for t in tools:
            reset(m)
            cmd = [B] if t == "boha" else [O, "--no-tui"]
            p = subprocess.run(
                [*cmd, *args, "--cacert", CA, "--output-format", "json", u], capture_output=True, text=True, timeout=60
            )
            if not p.stdout:
                print(label, t, p.stderr)
                continue
            d = json.loads(p.stdout)
            print(
                f"{label:22} {u[:5]} {t:4} {d['statusCodeDistribution']} {d['errorDistribution']} bytes {d['summary']['totalData']} | saw {st['n']} conns {st['conns']} heads {len(st['heads'])} bodies {st['lens']}"
            )
        if tools == ("boha",) and label == "headers":
            print(repr(list(st["heads"])[0]))


go("mix", "mix", ["-n", "3000", "-c", "20"])
go("server drops", "drop", ["-n", "3000", "-c", "20"])
go("body until close", "end", ["-n", "300", "-c", "10"])
go("no keep-alive", "ok", ["-n", "500", "-c", "10", "--disable-keepalive"])
go("HEAD", "ok", ["-n", "200", "-c", "5", "-m", "HEAD"])
go("rate, idle conns", "ok", ["-z", "2s", "-q", "100", "-c", "10"])
open("/tmp/big", "wb").write(os.urandom(5_000_000))
want = hashlib.md5(open("/tmp/big", "rb").read()).hexdigest()
go("5 MB upload", "ok", ["-n", "40", "-c", "8", "-m", "POST", "-D", "/tmp/big"])
for u in ("https://localhost:9500/", "http://localhost:9501/"):
    reset("ok")
    subprocess.run([B, "-n", "40", "-c", "8", "-m", "POST", "-D", "/tmp/big", "--cacert", CA, u], capture_output=True)
    print("upload intact", u[:5], st["bodies"] == {want})
go(
    "headers",
    "ok",
    ["-n", "5", "-c", "1", "-m", "post", "-H", "X-One: 1", "-H", "user-agent: me", "-T", "application/json", "-d", '{"a":1}'],
    ("boha",),
)
# A server that is not TLS at all: record every byte boha sends it.
s = socket.create_server(("127.0.0.1", 9502))
seen = []


def raw():
    while True:
        c, _ = s.accept()
        c.settimeout(1)
        seen.append(c.recv(65536))
        c.sendall(b"HTTP/1.1 400 Bad\r\n\r\n")
        try:
            while x := c.recv(65536):
                seen.append(x)
        except OSError:
            pass
        c.close()


threading.Thread(target=raw, daemon=True).start()
p = subprocess.run(
    [B, "-n", "3", "-c", "1", "-H", "Authorization: SECRET", "--cacert", CA, "https://localhost:9502/"],
    capture_output=True,
    text=True,
)
time.sleep(0.3)
print(
    "not TLS:",
    p.stdout.split("Errors:\n")[-1].strip(),
    "| secret or HTTP leaked in clear:",
    any(b"SECRET" in x or b"HTTP/1.1" in x for x in seen),
    "| bytes seen",
    sum(map(len, seen)),
)
