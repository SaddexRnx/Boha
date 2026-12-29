"""Hostile servers: broken, endless and random replies. boha must finish, count every request and never crash.
Run setup.sh first (it makes the certificates), then: python3 attack.py 20000"""

import os
import random
import socket
import ssl
import subprocess
import sys
import threading
import json
import time

B = os.environ.get("BOHA", os.path.dirname(os.path.abspath(__file__)) + "/../boha-linux-x64")
CA = os.path.dirname(os.path.abspath(__file__)) + "/ng/tls/"
N = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
R = random.Random(1)
GOOD = [
    b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\nhello",
    b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n5\r\nhello\r\nA;x=y\r\n0123456789\r\n0\r\nT: 1\r\n\r\n",
    b"HTTP/1.1 301 Moved\r\nLocation: http://b.test/\r\nContent-Length: 0\r\n\r\n",
    b"HTTP/1.1 100 Continue\r\n\r\nHTTP/1.0 404 No\r\nConnection: keep-alive\r\nContent-Length: 1\r\n\r\nx",
    b"HTTP/1.1 204 No Content\r\n\r\n",
]
SPICE = [
    b"\r\n",
    b"\r\n\r\n",
    b"\0",
    b":",
    b"Content-Length: 99999999999999999999\r\n",
    b"Content-Length: -1\r\n",
    b"FFFFFFFFFFFFFFFF\r\n",
    b"Transfer-Encoding: chunked\r\n",
    b"Location: \xff\xfe\r\n",
    b"HTTP/1.1 ",
    b"\n",
    b"A" * 3000,
    b"0\r\n\r\n",
]


def broken():
    b = bytearray(R.choice(GOOD) * R.choice((1, 1, 2)))
    for _ in range(R.randint(1, 5)):
        k = R.randrange(5)
        i = R.randrange(len(b) + 1)
        if k == 0 and b:
            b[i % len(b)] = R.randrange(256)
        elif k == 1:
            b[i:i] = R.choice(SPICE)
        elif k == 2:
            del b[i : i + R.randint(1, 12)]
        elif k == 3:
            b[i:i] = bytes(R.randrange(256) for _ in range(R.randint(1, 20)))
        else:
            b = b[:i]
    return bytes(b)


def flood_head(c):
    c.sendall(b"HTTP/1.1 200 OK\r\n")
    while True:
        c.sendall(b"X-A: " + b"a" * 8000 + b"\r\n")


def flood_1xx(c):
    while True:
        c.sendall(b"HTTP/1.1 100 Continue\r\n\r\n" * 200)


def flood_chunk(c):
    c.sendall(b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n")
    while True:
        c.sendall(b"1" * 8000)


def flood_body(c):
    c.sendall(b"HTTP/1.1 200 OK\r\n\r\n")
    while True:
        c.sendall(b"z" * 65536)


def drip(c):
    for x in b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\nhel":
        c.sendall(bytes([x]))
        time.sleep(0.05)
    time.sleep(9)


def server(act, tls):
    s = socket.create_server(("127.0.0.1", 0), backlog=500)
    x = None
    if tls:
        x = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        x.load_cert_chain(CA + "good.pem", CA + "good.key")

    def one(c):
        try:
            c.settimeout(5)
            if tls == "yes":
                c = x.wrap_socket(c, server_side=True)
            if tls != "own":
                c.recv(4096)
            act(c)
        except (OSError, ssl.SSLError):
            pass
        finally:
            c.close()

    def loop():
        while True:
            try:
                c, _ = s.accept()
            except OSError:
                return
            threading.Thread(target=one, args=(c,), daemon=True).start()

    threading.Thread(target=loop, daemon=True).start()
    return s


def junk_tls(c):
    c.sendall(
        R.choice((b"\x16\x03\x03", b"\x15\x03\x03", b"\x17\x03\x03", b"\x14\x03\x03", b""))
        + bytes(R.randrange(256) for _ in range(R.randint(0, 400)))
    )


def damaged_tls12():
    """A real TLS 1.2 server behind a line that now and then changes, drops or repeats bytes."""
    x = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    x.load_cert_chain(CA + "good.pem", CA + "good.key")
    x.maximum_version = ssl.TLSVersion.TLSv1_2

    def act(c):
        inside, outside = ssl.MemoryBIO(), ssl.MemoryBIO()
        t = x.wrap_bio(inside, outside, server_side=True)
        shaken = False
        while True:
            try:
                if shaken:
                    t.read(4096)
                    t.write(b"HTTP/1.1 200 OK\r\nContent-Length: 300\r\n\r\n" + b"x" * 300)
                else:
                    t.do_handshake()
                    shaken = True
            except ssl.SSLWantReadError:
                pass
            b = bytearray(outside.read())
            if b and R.random() < 0.3:
                at = R.randrange(len(b))
                how = R.randrange(3)
                if how == 0:
                    b[at] ^= 1 << R.randrange(8)
                elif how == 1:
                    del b[at : at + R.randint(1, 40)]
                else:
                    b[at:at] = b[at : at + R.randint(1, 40)]
            if b:
                c.sendall(b)
            if not outside.pending and not inside.pending:
                got = c.recv(65536)
                if not got:
                    return
                inside.write(got)

    return act


def go(name, act, tls, n, *x):
    s = server(act, tls)
    t = time.time()
    p = subprocess.run(
        [
            "/usr/bin/time",
            "-f",
            "TT %M",
            B,
            "-n",
            str(n),
            "-c",
            "20",
            "--no-tui",
            "--cacert",
            CA + "ca.pem",
            "--output-format",
            "json",
            *x,
            f"http{'s' if tls else ''}://localhost:{s.getsockname()[1]}/",
        ],
        capture_output=True,
        text=True,
        timeout=400,
    )
    s.close()
    err = p.stderr.split("TT ")[0].replace("Command exited with non-zero status 1\n", "").strip()
    mb = int(p.stderr.split("TT ")[-1].split()[0]) // 1024
    try:
        d = json.loads(p.stdout)
        seen = sum(d["statusCodeDistribution"].values()) + sum(d["errorDistribution"].values())
    except ValueError:
        d = {"errorDistribution": p.stdout[-200:]}
        seen = -1
    ok = p.returncode in (0, 1) and seen == n and "Sanitizer" not in err and "trap" not in err.lower()
    print(
        "PASS" if ok else "FAIL",
        f"{name:32} {seen}/{n} counted, {mb} MB, {time.time()-t:.1f} s",
        d["errorDistribution"] if not ok else "",
        err[:300],
        flush=True,
    )
    return ok


r = [
    go("random broken replies", lambda c: c.sendall(broken()), "", N, "-t", "3s"),
    go("random broken replies, HTTPS", lambda c: c.sendall(broken()), "yes", N // 10, "-t", "3s"),
    go("junk instead of HTTPS", junk_tls, "raw", N // 4, "-t", "3s"),
    go("damaged TLS 1.2", damaged_tls12(), "own", N // 4, "-t", "1s"),
    go("endless headers", flood_head, "", 40, "-t", "3s"),
    go("endless 100 Continue", flood_1xx, "", 40, "-t", "3s"),
    go("endless chunk size", flood_chunk, "", 40, "-t", "3s"),
    go("endless body", flood_body, "", 40, "-t", "3s"),
    go("one byte at a time, never done", drip, "", 40, "-t", "2s"),
]
sys.exit(0 if all(r) else 1)
