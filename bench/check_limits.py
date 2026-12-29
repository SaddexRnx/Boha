"""Pass or fail limits, against servers that are healthy, slow, broken, hanging or not there."""

import asyncio
import json
import os
import subprocess
import threading
import time

B = os.environ.get("BOHA", os.path.dirname(os.path.abspath(__file__)) + "/../boha-linux-x64")
OK = b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok"
SICK = b"HTTP/1.1 503 No\r\nContent-Length: 0\r\n\r\n"
seen = [0]
failed = []


async def talk(r, w):
    """/odd/K/HOW does HOW to every Kth request: a wait in ms, `503`, `drop` or `hang`."""
    try:
        while True:
            head = await r.readuntil(b"\r\n\r\n")
            seen[0] += 1
            _, kind, every, how = head.split(b" ")[1].decode().split("/")
            if seen[0] % int(every) == 0:
                if how == "drop":
                    return
                if how == "hang":
                    await asyncio.sleep(60)
                if how == "503":
                    w.write(SICK)
                    continue
                await asyncio.sleep(int(how) / 1000)
            w.write(OK)
            await w.drain()
    except (asyncio.IncompleteReadError, ConnectionError):
        pass
    finally:
        w.close()


async def serve():
    await (await asyncio.start_server(talk, "127.0.0.1", 9420, backlog=500)).serve_forever()


threading.Thread(target=lambda: asyncio.run(serve()), daemon=True).start()
time.sleep(0.5)


def run(path, *x, port=9420):
    seen[0] = 0
    return subprocess.run([B, "--no-tui", "-n", "1000", "-c", "10", *x, f"http://127.0.0.1:{port}{path}"], capture_output=True, text=True, timeout=60)


def check(label, code, words, path, *x, **k):
    p = run(path, *x, **k)
    good = p.returncode == code and all(w in p.stdout + p.stderr for w in words)
    # The JSON must say the same.
    if good and code in (0, 3) and x:
        q = run(path, *x, "--output-format", "json", **k)
        limits = json.loads(q.stdout).get("limits", {})
        good = q.returncode == code and all(v["passed"] for v in limits.values()) == (code == 0) and len(limits) == sum(a.startswith("--fail") for a in x)
    print("ok  " if good else "FAIL", label, "|", p.stdout.split("Limits:\n")[-1].strip().replace("\n", " | ")[:200] if "Limits" in p.stdout else p.stderr.strip()[:120], "| exit", p.returncode, flush=True)
    if not good:
        failed.append(label)


P99, ERR, RATE = "--fail-if-p99-over", "--fail-if-errors-over", "--fail-if-rate-under"
check("no limits, no word about them", 0, ["Status codes"], "/odd/2/503")
check("healthy, all three", 0, ["passed"], "/odd/5000/0", P99, "500ms", ERR, "0", RATE, "10")
check("2% are slow", 3, ["FAILED  99%"], "/odd/50/120", P99, "80ms")
check("0.5% are slow, which 99% allows", 0, ["passed  99%"], "/odd/200/120", P99, "80ms")
check("5% answer 503", 3, ["FAILED  5.0000%"], "/odd/20/503", ERR, "4.9%")
check("5% answer 503, and that is allowed", 0, ["passed  5.0000%"], "/odd/20/503", ERR, "5%")
check("2% drop the connection", 3, ["FAILED  2.0000%"], "/odd/50/drop", ERR, "1%")
check("2% never answer: fast replies must not hide it", 3, ["FAILED  1 in 100"], "/odd/50/hang", P99, "500ms", "-t", "600ms")
check("too few a second", 3, ["FAILED", "limit 1000"], "/odd/1/50", RATE, "1000")
check("one of three broken", 3, ["passed", "FAILED"], "/odd/20/503", P99, "2s", ERR, "1%", RATE, "1")
check("nobody there", 1, ["FAILED"], "/odd/1/0", P99, "1s", ERR, "100%", port=9421)
for text in ("abc", "101%", "-1%", "1.2.3"):
    check(f"errors over {text!r}", 2, ["not a percentage"], "/odd/1/0", ERR + "=" + text)
check("p99 over '80'", 2, ["not a length of time"], "/odd/1/0", P99, "80")

print("all passed" if not failed else f"{len(failed)} FAILED: {failed}")
raise SystemExit(bool(failed))
