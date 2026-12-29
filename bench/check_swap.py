"""A server swaps its certificate mid-run. Remembering the good one must never let a bad one in."""

import os
import ssl
import sys
import socket
import threading
import subprocess
import itertools
import json
import re

D = os.path.dirname(os.path.abspath(__file__)) + "/ng/tls/"
B = os.environ.get("BOHA", "../boha-linux-x64")


failed = []


def ctx(c, k, version):
    x = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    x.minimum_version = x.maximum_version = version
    x.load_cert_chain(c, k)
    return x


def make(name, san, ca=True):
    q = lambda *a: subprocess.run(["openssl", *a], check=True, capture_output=True)
    q(
        "req",
        "-newkey",
        "ec",
        "-pkeyopt",
        "ec_paramgen_curve:P-256",
        "-nodes",
        "-keyout",
        D + name + ".key",
        "-out",
        D + name + ".csr",
        "-subj",
        "/CN=x",
    )
    open(D + name + ".ext", "w").write(
        f"subjectAltName={san}\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=serverAuth\nbasicConstraints=CA:FALSE\n"
    )
    sign = ["-CA", D + "ca.pem", "-CAkey", D + "ca.key", "-CAcreateserial"] if ca else ["-signkey", D + name + ".key"]
    q("x509", "-req", "-in", D + name + ".csr", *sign, "-out", D + name + ".pem", "-extfile", D + name + ".ext", "-days", "5")


make("s_wrong", "DNS:other.test")
make("s_self", "DNS:localhost", False)
make("s_new", "DNS:localhost")
CASES = (
    ("same name, new key, trusted", "s_new", True),
    ("wrong name", "s_wrong", False),
    ("self-signed", "s_self", False),
)
for version, (label, c, ok) in itertools.product((ssl.TLSVersion.TLSv1_3, ssl.TLSVersion.TLSv1_2), CASES):
    label = f"{version.name}, {label}"
    good = ctx(D + "good.pem", D + "good.key", version)
    swapped = ctx(D + c + ".pem", D + c + ".key", version)
    s = socket.create_server(("127.0.0.1", 0), backlog=500)
    n = [0]

    def serve():
        while True:
            try:
                r, _ = s.accept()
            except OSError:
                return
            # boha may first look whether an address answers at all, and hang up without a word.
            if not r.recv(1, socket.MSG_PEEK):
                r.close()
                continue
            n[0] += 1
            i = n[0]
            try:
                # Connection 1 is boha asking for the TLS version, so 2 to 301 carry the 300 good requests.
                w = (good if i <= 301 else swapped).wrap_socket(r, server_side=True)
                w.recv(4096)
                w.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nok")
                w.close()
            except OSError:
                r.close()

    threading.Thread(target=serve, daemon=True).start()
    p = subprocess.run(
        [
            B,
            "-n",
            "600",
            "-c",
            "1",
            "--disable-keepalive",
            "--cacert",
            D + "ca.pem",
            "--output-format",
            "json",
            f"https://localhost:{s.getsockname()[1]}/",
        ],
        capture_output=True,
        text=True,
    )
    d = json.loads(p.stdout)
    done = sum(d["statusCodeDistribution"].values())
    want = 600 if ok else 300
    if done != want:
        failed.append(label)
    print("PASS" if done == want else "FAIL", label, "after 300 good:", d["statusCodeDistribution"], d["errorDistribution"])
    s.close()

sys.exit(1 if failed else 0)
