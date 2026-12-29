"""TLS 1.2 against OpenSSL: every cipher and kind of certificate boha takes, and what it must refuse.

The servers count requests and note the TLS version, so each line compares both sides.
"""

import json
import os
import socket
import ssl
import subprocess
import tempfile
import threading
import warnings

warnings.simplefilter("ignore", DeprecationWarning)
D = os.path.dirname(os.path.abspath(__file__)) + "/ng/tls/"
B = os.environ.get("BOHA", os.path.dirname(os.path.abspath(__file__)) + "/../boha-linux-x64")
T = tempfile.mkdtemp()
V = ssl.TLSVersion
failed = []


def openssl(*x):
    subprocess.run(["openssl", *x], check=True, capture_output=True)


def cert(name, key, days=20, host="localhost", ca="ca", extra=(), usage="digitalSignature,keyEncipherment"):
    """A certificate for `host`, signed by the test CA."""
    p = f"{T}/{name}"
    openssl("req", "-newkey", *key, "-nodes", "-keyout", p + ".key", "-out", p + ".csr", "-subj", "/CN=" + host)
    with open(p + ".ext", "w") as f:
        f.write(f"subjectAltName=DNS:{host}\nbasicConstraints=CA:FALSE\nkeyUsage=critical,{usage}\nextendedKeyUsage=serverAuth\n")
    d = D if ca == "ca" else T + "/"
    openssl("x509", "-req", "-in", p + ".csr", "-CA", d + ca + ".pem", "-CAkey", d + ca + ".key", "-CAcreateserial",
            "-CAserial", T + "/serial", "-out", p + ".pem", "-extfile", p + ".ext", "-days", str(days), *extra)
    return p


def expired_cert():
    """One that ran out in 2021. `openssl x509` can't date a certificate back, `openssl ca` can."""
    p = cert("late", P256)
    with open(T + "/ca.conf", "w") as f:
        f.write(f"[ca]\ndefault_ca=x\n[x]\ndatabase={T}/index\nnew_certs_dir={T}\nserial={T}/serial2\ndefault_md=sha256\npolicy=y\n[y]\ncommonName=supplied\n")
    open(T + "/index", "w").close()
    with open(T + "/serial2", "w") as f:
        f.write("77\n")
    openssl("ca", "-batch", "-config", T + "/ca.conf", "-in", p + ".csr", "-cert", D + "ca.pem", "-keyfile", D + "ca.key",
            "-out", p + ".pem", "-extfile", p + ".ext", "-startdate", "20200101000000Z", "-enddate", "20210101000000Z", "-notext")
    return p


class Server:
    """Answers `ok` to every request, over the TLS it was told to speak."""

    def __init__(self, pair, low=V.TLSv1_2, high=V.TLSv1_2, ciphers=None, curve=None, after=None, cut=None):
        self.requests = self.connections = 0
        self.seen = set()
        self.lock = threading.Lock()
        self.after, self.cut = after, cut
        self.context = c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        c.load_cert_chain(pair + ".pem", pair + ".key")
        c.minimum_version, c.maximum_version = low, high
        if ciphers:
            c.set_ciphers(ciphers)
        if curve:
            c.set_ecdh_curve(curve)
        self.socket = socket.create_server(("127.0.0.1", 0), backlog=512)
        self.port = self.socket.getsockname()[1]
        threading.Thread(target=self.accept, daemon=True).start()

    def accept(self):
        while True:
            try:
                s, _ = self.socket.accept()
            except OSError:
                return
            threading.Thread(target=self.talk, args=(s,), daemon=True).start()

    def talk(self, raw):
        raw.settimeout(20)
        try:
            with self.context.wrap_socket(raw, server_side=True) as s:
                with self.lock:
                    self.connections += 1
                    self.seen.add((s.version(), s.cipher()[0]))
                have, mine = b"", 0
                while True:
                    while b"\r\n\r\n" not in have:
                        got = s.recv(65536)
                        if not got:
                            return
                        have += got
                    _, have = have.split(b"\r\n\r\n", 1)
                    mine += 1
                    with self.lock:
                        self.requests += 1
                    body = b"x" * 50000 if self.cut else b"ok"
                    reply = b"HTTP/1.1 200 OK\r\nContent-Length: %d\r\n\r\n%s" % (len(body), body)
                    if self.cut:
                        # Small writes make small TLS records that arrive in odd pieces.
                        for i in range(0, len(reply), self.cut):
                            s.sendall(reply[i : i + self.cut])
                    else:
                        s.sendall(reply)
                    if mine == self.after:
                        s.unwrap()
                        return
        except (OSError, ValueError):
            pass


def run(port, *x, n=400, c=10, ca=D + "ca.pem", host="localhost"):
    p = subprocess.run([B, "-n", str(n), "-c", str(c), "-t", "10s", "--cacert", ca, *x, f"https://{host}:{port}/"],
                       capture_output=True, text=True, timeout=60)
    return p


def check(label, good, note=""):
    print("ok  " if good else "FAIL", label, note, flush=True)
    if not good:
        failed.append(label)


def works(label, pair, version, cipher=None, *x, n=400, size=2, **k):
    s = Server(pair, **k)
    p = run(s.port, *x, "--output-format", "json", n=n)
    d = json.loads(p.stdout) if p.stdout else {}
    good = (d.get("statusCodeDistribution") == {"200": n} and not d["errorDistribution"] and s.requests == n
            and d["summary"]["totalData"] == n * size
            and {v for v, _ in s.seen} == {version} and (cipher is None or {c for _, c in s.seen} == {cipher}))
    check(label, good, f"{n} requests, {s.connections} connections" if good else f"{d} server {s.requests} {s.seen} {p.stderr}")
    s.socket.close()


def refused(label, pair, words, *x, **k):
    s = Server(pair, **k)
    p = run(s.port, *x, n=20, c=2)
    check(label, words in p.stdout and s.requests == 0 and p.returncode == 1, repr(p.stdout.split("Errors:")[-1].strip()[:150]) + f" server saw {s.requests}")
    s.socket.close()


RSA = ("rsa:2048",)
P256 = ("ec", "-pkeyopt", "ec_paramgen_curve:P-256")
P384 = ("ec", "-pkeyopt", "ec_paramgen_curve:P-384")
rsa, rsa4k, p256, p384 = cert("rsa", RSA), cert("rsa4k", ("rsa:4096",)), cert("p256", P256), cert("p384", P384)
OLD, NEW = "TLSv1.2", "TLSv1.3"

for cipher in ("AES128-GCM-SHA256", "AES256-GCM-SHA384", "CHACHA20-POLY1305"):
    works(f"RSA {cipher}", rsa, OLD, f"ECDHE-RSA-{cipher}", ciphers=f"ECDHE-RSA-{cipher}")
    works(f"P-256 {cipher}", p256, OLD, f"ECDHE-ECDSA-{cipher}", ciphers=f"ECDHE-ECDSA-{cipher}")
for cipher in ("AES128-GCM-SHA256", "AES256-GCM-SHA384"):
    works(f"RSA without ECDHE, {cipher}", rsa, OLD, cipher, ciphers=cipher)
works("RSA-4096", rsa4k, OLD)
works("P-384 key", p384, OLD)
for curve in ("X25519", "prime256v1", "secp384r1"):
    works(f"key exchange over {curve}", p256, OLD, curve=curve)
works("small records", p256, OLD, size=50000, cut=777)
works("new connection for every request", p256, OLD, None, "--disable-keepalive")
works("a server with both picks TLS 1.3", p256, NEW, high=V.TLSv1_3)
works("a server with only TLS 1.3", p256, NEW, low=V.TLSv1_3, high=V.TLSv1_3)

openssl("req", "-x509", "-newkey", *P256, "-nodes", "-keyout", T + "/evil.key", "-out", T + "/evil.pem", "-days", "9", "-subj", "/CN=boha test CA")
openssl("req", "-x509", "-newkey", *P256, "-nodes", "-keyout", T + "/other.key", "-out", T + "/other.pem", "-days", "9", "-subj", "/CN=someone else")
refused("certificate from a stranger", cert("stranger", P256, ca="other"), "not from a trusted issuer")
refused("certificate from an issuer that only borrows the name", cert("fake", P256, ca="evil"), "signature is wrong")
refused("certificate for another name", cert("other", P256, host="example.com"), "for a different name")
refused("expired certificate", expired_cert(), "expired")
refused("only ciphers that are no longer safe", rsa, "TLS failed", ciphers="ECDHE-RSA-AES128-SHA256")
refused("only TLS 1.1", rsa, "TLS failed", low=V.TLSv1_1, high=V.TLSv1_1, ciphers="ALL:@SECLEVEL=0")
refused("HTTP/2 from a server without it", p256, "does not support HTTP/2", "--http2")

# A server that hangs up without warning loses the requests already on their way to it, whatever the
# version. What matters is that every one is counted, once.
for version in (V.TLSv1_2, V.TLSv1_3):
    s = Server(p256, low=version, high=version, after=7)
    d = json.loads(run(s.port, "--output-format", "json").stdout)
    ok, lost = d["statusCodeDistribution"].get("200", 0), sum(d["errorDistribution"].values())
    check(f"{version.name}: server hangs up after 7 requests", ok + lost == 400 and ok == s.requests, f"{ok} answered, {lost} lost, server {s.requests}")
    s.socket.close()

# Someone in between who answers with an alert that nobody can check: boha must not end up on an
# older version, or send the request in the clear.
s = Server(p256, high=V.TLSv1_3)
wall = socket.create_server(("127.0.0.1", 0), backlog=100)
hellos = []


def forge():
    while True:
        a, _ = wall.accept()
        hello = a.recv(65536)
        hellos.append(hello)
        if len(hellos) == 1:
            a.sendall(bytes([21, 3, 3, 0, 2, 2, 70]))
            a.close()
            continue
        b = socket.create_connection(("127.0.0.1", s.port))
        b.sendall(hello)

        def pump(x, y):
            try:
                while got := x.recv(65536):
                    y.sendall(got)
            except OSError:
                pass
            x.close()
            y.close()

        threading.Thread(target=pump, args=(a, b), daemon=True).start()
        threading.Thread(target=pump, args=(b, a), daemon=True).start()


threading.Thread(target=forge, daemon=True).start()
p = run(wall.getsockname()[1], n=50, c=2)
check("forged 'no TLS 1.3' alert", {v for v, _ in s.seen} == {NEW} and s.requests == 50, f"server saw {s.seen}")

plain = socket.create_server(("127.0.0.1", 0), backlog=100)
heard = []


def answer_plain():
    while True:
        a, _ = plain.accept()
        heard.append(a.recv(65536))
        a.sendall(b"HTTP/1.1 400 Bad Request\r\n\r\n")
        a.close()


threading.Thread(target=answer_plain, daemon=True).start()
p = run(plain.getsockname()[1], "-H", "Authorization: SECRET", n=5, c=1)
check("plain HTTP where HTTPS was asked for", "plain HTTP" in p.stdout and not any(b"SECRET" in x for x in heard), repr(p.stdout.split("Errors:")[-1].strip()[:120]))

print("all passed" if not failed else f"{len(failed)} FAILED: {failed}")
raise SystemExit(bool(failed))
