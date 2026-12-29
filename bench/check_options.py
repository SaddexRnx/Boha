"""Each new option, boha beside oha, on servers that count requests, hang, or freeze."""

import os
import asyncio
import json
import subprocess
import threading
import time
import socket

B = os.environ.get("BOHA", "../boha-linux-x64")
O = os.environ.get("OHA", "oha")
st = dict(n=0, t=[])
mode = ["ok"]
freeze = [0.0]


async def h(r, w):
    try:
        while True:
            await r.readuntil(b"\r\n\r\n")
            st["n"] += 1
            st["t"].append(time.time())
            m = st["n"]
            if mode[0] == "hang10" and m % 10 == 0:
                await asyncio.sleep(3600)
            if mode[0] == "slow":
                await asyncio.sleep(0.3)
            if mode[0] == "freeze" and freeze[0] == 0 and time.time() - st["t"][0] > 1:
                freeze[0] = 1
                time.sleep(1)
            w.write(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok")
            await w.drain()
    except (asyncio.IncompleteReadError, ConnectionError, asyncio.CancelledError):
        pass
    finally:
        w.close()


async def serve():
    await (await asyncio.start_server(h, "127.0.0.1", 9400, backlog=2000)).serve_forever()


threading.Thread(target=lambda: asyncio.run(serve()), daemon=True).start()
time.sleep(0.5)


def go(label, m, args, url="http://127.0.0.1:9400/"):
    print("##", label, " ".join(args))
    for t, cmd in (("boha", [B]), ("oha", [O, "--no-tui"])):
        mode[0] = m
        st["n"] = 0
        st["t"] = []
        freeze[0] = 0
        t0 = time.time()
        try:
            p = subprocess.run([*cmd, *args, "--output-format", "json", url], capture_output=True, text=True, timeout=40)
        except subprocess.TimeoutExpired:
            print("  ", t, "HUNG")
            continue
        wall = time.time() - t0
        d = json.loads(p.stdout)
        s = d["summary"]
        q = d["latencyPercentiles"]
        f = lambda x: "null" if x is None else f"{x*1000:.1f}ms"
        gaps = ""
        if "-q" in args and len(st["t"]) > 5:
            b = {}
            [b.__setitem__(int((x - st["t"][0]) * 10), b.get(int((x - st["t"][0]) * 10), 0) + 1) for x in st["t"]]
            v = [b.get(i, 0) for i in range(max(b))]
            gaps = f" per-0.1s {min(v)}-{max(v)}"
        print(
            f"   {t:5} wall {wall:5.2f}s ok {sum(d['statusCodeDistribution'].values()):6} server saw {st['n']:6} success {s['successRate']} rps {s['requestsPerSec']:.1f} p50 {f(q['p50'])} p99 {f(q['p99'])} max {f(s['slowest'])} errs {d['errorDistribution']}{gaps}"
        )


go("timed", "ok", ["-z", "2s", "-c", "20"])
go("timed, slow server", "slow", ["-z", "1s", "-c", "10"])
go("timed, wait", "slow", ["-z", "1s", "-c", "10", "-w"])
go("rate", "ok", ["-z", "3s", "-q", "500", "-c", "20"])
go("rate, count", "ok", ["-n", "300", "-q", "100", "-c", "10"])
go("rate too high for server", "slow", ["-z", "2s", "-q", "1000", "-c", "10"])
go("timeout", "hang10", ["-n", "200", "-c", "10", "-t", "500ms"])
go("freeze 1s, plain", "freeze", ["-z", "4s", "-q", "200", "-c", "5"])
go("freeze 1s, corrected", "freeze", ["-z", "4s", "-q", "200", "-c", "5", "--latency-correction"])
go("dead port", "ok", ["-n", "50", "-c", "5"], "http://127.0.0.1:9/")
s = socket.socket()
s.bind(("127.0.0.1", 9401))
s.listen(0)
k = []
for _ in range(3):
    c = socket.socket()
    c.setblocking(False)
    c.connect_ex(("127.0.0.1", 9401))
    k.append(c)
go("connect never completes", "ok", ["-n", "4", "-c", "2", "--connect-timeout", "1s"], "http://127.0.0.1:9401/")
