"""HTTP/2 against servers that behave, misbehave and attack. Needs the Python package h2, a strict and
independent implementation: it refuses any frame from boha that breaks the standard."""

import collections
import hashlib
import json
import os
import random
import socket
import subprocess
import sys
import threading
import time

import h2.config
import h2.connection
import h2.errors
import h2.events
import h2.settings

HERE = os.path.dirname(os.path.abspath(__file__))
BOHA = os.environ.get("BOHA", HERE + "/../boha-linux-x64")
failed = []


def serve(handler):
    """Runs `handler` on every connection to a new port, and answers the port."""
    listener = socket.create_server(("127.0.0.1", 0), backlog=500)

    def guarded(sock):
        try:
            sock.settimeout(8)
            handler(sock)
        except OSError:
            pass
        finally:
            sock.close()

    def accept():
        while True:
            sock, _ = listener.accept()
            threading.Thread(target=guarded, args=(sock,), daemon=True).start()

    threading.Thread(target=accept, daemon=True).start()
    return listener.getsockname()[1]


def boha(port, *args):
    done = subprocess.run(
        [
            "/usr/bin/time",
            "-f",
            "PEAK_KB %M",
            BOHA,
            "--http2",
            "--output-format",
            "json",
            *args,
            f"http://127.0.0.1:{port}/a?b=1",
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )
    report = json.loads(done.stdout)
    return report["statusCodeDistribution"], report["errorDistribution"], int(done.stderr.split("PEAK_KB ")[-1]) // 1024


def expect(name, got, want):
    if got != want:
        failed.append(name)
    print("PASS" if got == want else "FAIL", f"{name}: {got}" + ("" if got == want else f", wanted {want}"), flush=True)


class Server:
    """Answers with the strict library. `behave(seen, stream)` says what to do with each request."""

    def __init__(self, behave=lambda seen, stream: "answer", settings=None):
        self.behave = behave
        self.settings = settings or {}
        self.lock = threading.Lock()
        self.seen = 0
        self.answered = 0
        self.conns = 0
        self.headers = set()
        self.bodies = set()
        self.broken = []
        self.most = 0
        self.port = serve(self.handle)

    def handle(self, sock):
        with self.lock:
            self.conns += 1
        conn = h2.connection.H2Connection(h2.config.H2Configuration(client_side=False, header_encoding="utf-8"))
        conn.initiate_connection()
        if self.settings:
            conn.update_settings(self.settings)
        sock.sendall(conn.data_to_send())
        bodies = collections.defaultdict(hashlib.md5)
        while True:
            data = sock.recv(65536)
            if not data:
                return
            try:
                events = conn.receive_data(data)
            except Exception as error:
                self.broken.append(repr(error))
                return
            self.most = max(self.most, sum(isinstance(e, h2.events.RequestReceived) for e in events))
            closing = False
            for event in events:
                if isinstance(event, h2.events.RequestReceived):
                    self.headers.add(tuple(event.headers))
                elif isinstance(event, h2.events.DataReceived):
                    bodies[event.stream_id].update(event.data)
                    if event.flow_controlled_length:
                        conn.acknowledge_received_data(event.flow_controlled_length, event.stream_id)
                elif isinstance(event, h2.events.StreamEnded):
                    stream = event.stream_id
                    with self.lock:
                        self.seen += 1
                        seen = self.seen
                    if stream in bodies:
                        self.bodies.add(bodies.pop(stream).hexdigest())
                    what = self.behave(seen, stream)
                    if what == "hang":
                        continue
                    if what == "reset":
                        conn.reset_stream(stream, h2.errors.ErrorCodes.INTERNAL_ERROR)
                        continue
                    if what == "refuse":
                        conn.reset_stream(stream, h2.errors.ErrorCodes.REFUSED_STREAM)
                        continue
                    if what == "leave" and not closing:
                        closing = stream
                    if closing and stream > closing:
                        continue
                    self.answered += 1
                    conn.send_headers(stream, [(":status", "200"), ("server", "strict"), ("x-long", "y" * 300)])
                    conn.send_data(stream, b"hello", end_stream=True)
            if closing:
                conn.close_connection(last_stream_id=closing)
            sock.sendall(conn.data_to_send())
            if closing:
                sock.shutdown(socket.SHUT_WR)
                while sock.recv(65536):
                    pass
                return


s = Server()
expect("2,000 requests, 5 connections, 20 at once", boha(s.port, "-n", "2000", "-c", "5", "-p", "20")[:2], ({"200": 2000}, {}))
expect("the server saw", (s.seen, s.conns, s.most, s.broken), (2000, 5, 20, []))
version = (
    subprocess.run(["grep", "-o", 'VERSION: str = "[^"]*', HERE + "/../main.blood"], capture_output=True, text=True)
    .stdout.split('"')[1]
    .strip()
)
fields = ((":method", "GET"), (":scheme", "http"), (":authority", f"127.0.0.1:{s.port}"), (":path", "/a?b=1"))
expect("headers", s.headers, {fields + (("accept", "*/*"), ("user-agent", "boha/" + version))})

s = Server(settings={h2.settings.SettingCodes.INITIAL_WINDOW_SIZE: 1000})
upload = os.urandom(300_000)
open("/tmp/boha-upload", "wb").write(upload)
expect(
    "uploads through a tiny window",
    boha(s.port, "-n", "60", "-c", "3", "-p", "4", "-m", "POST", "-D", "/tmp/boha-upload")[:2],
    ({"200": 60}, {}),
)
expect("uploads arrived whole", (s.bodies, s.broken), ({hashlib.md5(upload).hexdigest()}, []))

s = Server(settings={h2.settings.SettingCodes.MAX_CONCURRENT_STREAMS: 3})
expect("a server that allows 3 at once", boha(s.port, "-n", "900", "-c", "3", "-p", "30")[:2], ({"200": 900}, {}))
expect("rules kept", s.broken, [])

s = Server(lambda seen, stream: "leave" if stream > 60 else "answer")
expect("a server that keeps closing connections", boha(s.port, "-n", "3000", "-c", "4", "-p", "10")[:2], ({"200": 3000}, {}))
expect("answered exactly", (s.answered, s.conns > 20, s.broken), (3000, True, []))

s = Server(lambda seen, stream: "refuse" if seen % 7 == 0 else "answer")
expect("a server that refuses every 7th request", boha(s.port, "-n", "1000", "-c", "2", "-p", "5")[0]["200"] >= 980, True)

s = Server(lambda seen, stream: "reset" if seen % 10 == 0 else "answer")
expect(
    "a server that drops every 10th",
    boha(s.port, "-n", "1000", "-c", "2", "-p", "5")[:2],
    ({"200": 900}, {"connection closed before message completed": 100}),
)

s = Server(lambda seen, stream: "hang" if seen % 10 == 0 else "answer")
expect(
    "a server that forgets every 10th",
    boha(s.port, "-n", "500", "-c", "5", "-p", "10", "-t", "500ms")[:2],
    ({"200": 450}, {"timeout": 50}),
)

s = Server()
expect("a new connection each time", boha(s.port, "-n", "300", "-c", "6", "--disable-keepalive")[:2], ({"200": 300}, {}))
expect("connections", (s.conns, s.broken), (300, []))

s = Server(lambda seen, stream: time.sleep(0.01) or "answer")
start = time.time()
expect("a steady 50 a second", boha(s.port, "-n", "100", "-q", "50", "-c", "3", "-p", "4")[:2], ({"200": 100}, {}))
expect("took about 2 s", 1.8 < time.time() - start < 2.4, True)

# Attacks: good frames with mistakes in them, and frames without an end.
rand = random.Random(2)


def frame(kind, flags, stream, payload=b"", size=None):
    return (
        (len(payload) if size is None else size).to_bytes(3, "big") + bytes([kind, flags]) + stream.to_bytes(4, "big") + payload
    )


def broken_reply():
    parts = [
        frame(4, 0, 0),
        frame(1, 4, 1, b"\x88"),
        frame(0, 1, 1, b"hello"),
        frame(1, 5, 3, b"\x8d"),
        frame(1, 0, 5, b"\x48"),
        frame(9, 5, 5, b"\x03302"),
    ]
    parts += [
        frame(6, 0, 0, b"12345678"),
        frame(8, 0, 0, b"\0\0\1\0"),
        frame(3, 0, 7, b"\0\0\0\7"),
        frame(7, 0, 0, b"\0\0\0\1\0\0\0\0"),
        frame(0, 9, 1, b"\2hi\0\0"),
    ]
    if rand.random() < 0.5:
        parts.append(frame(rand.randrange(256), rand.randrange(256), rand.randrange(9), rand.randbytes(rand.randrange(40))))
    if rand.random() < 0.7:
        rand.shuffle(parts)
        parts.insert(0, frame(4, 0, 0, b"\0\4" + rand.randbytes(4) if rand.random() < 0.2 else b""))
    data = bytearray(b"".join(parts))
    for _ in range(rand.randrange(4)):
        i = rand.randrange(len(data))
        data[i : i + rand.randrange(3)] = rand.randbytes(rand.randrange(3))
    return bytes(data[: rand.randrange(len(data))] if rand.random() < 0.2 else data)


def once(reply):
    def handler(sock):
        sock.recv(65536)
        sock.sendall(reply())
        time.sleep(0.001)

    return handler


def endless(data):
    def handler(sock):
        sock.recv(65536)
        sock.sendall(frame(4, 0, 0))
        while True:
            sock.sendall(data)

    return handler


def survives(name, handler, requests, *more):
    codes, errors, mb = boha(serve(handler), "-n", str(requests), "-c", "10", "-p", "4", "-t", "2s", *more)
    counted = sum(codes.values()) + sum(errors.values())
    expect(f"{name} ({mb} MB)", (counted, mb < 400), (requests, True))


N = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
survives("broken replies", once(broken_reply), N)
survives("not HTTP/2 at all", once(lambda: b"HTTP/1.1 400 Bad Request\r\n\r\n"), 1000)
survives("endless pings", endless(frame(6, 0, 0, b"12345678") * 1000), 40)
survives("endless settings", endless(frame(4, 0, 0, b"\0\4\0\0\1\0") * 1000), 40)
survives("endless empty bodies", endless(frame(1, 4, 1, b"\x88") + frame(0, 0, 1) * 1000), 40)
survives("an endless header block", endless(frame(1, 0, 1, b"\x88") + frame(9, 0, 1, b"a" * 9000) * 50), 40)
survives("an endless body", endless(frame(1, 4, 1, b"\x88") + frame(0, 0, 1, b"z" * 16000) * 20), 40)
survives("a frame that never ends", endless(frame(0, 0, 1, b"z" * 100, size=16384)), 40)
sys.exit(1 if failed else 0)
