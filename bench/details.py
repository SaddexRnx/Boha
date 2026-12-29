"""boha beside oha where a speed race doesn't tell the whole story: memory over a long run,
response times at a steady rate, and a new connection for every request."""

import re
import statistics
import subprocess

from tools import BOHA, CA, OHA


def run(tool, *args):
    """Runs one of the two, and answers its report and peak memory in MB."""
    program = [BOHA, "--no-tui"] if tool == "boha" else [OHA, "--no-tui", "--no-color"]
    done = subprocess.run(["/usr/bin/time", "-f", "PEAK_KB %M", *program, "--cacert", CA, *args], capture_output=True, text=True)
    return done.stdout, int(re.search(r"PEAK_KB (\d+)", done.stderr)[1]) / 1024


def read(report, what):
    return float(re.search(what + r"\s+([\d.]+)", report)[1])


print("Memory after 10 million requests, one run each")
for tool in ("boha", "oha"):
    report, mb = run(tool, "-n", "10000000", "-c", "50", "http://127.0.0.1:9300/")
    print(f"  {tool:5} {mb:8.1f} MB  {read(report, 'Requests/sec:'):9,.0f}/s", flush=True)

print("Response times at a steady 20,000 requests per second, 5 rounds of 4 s")
times = {"boha": [], "oha": []}
for i in range(5):
    for tool in ("boha", "oha") if i % 2 else ("oha", "boha"):
        report, _ = run(tool, "-z", "4s", "-q", "20000", "-c", "50", "http://127.0.0.1:9300/")
        half = read(report, r" 50(?:\.00)?% in")
        most = read(report, r" 99(?:\.00)?% in")
        times[tool].append((half, most))
for tool, seen in times.items():
    halves, mosts = zip(*seen)
    print(
        f"  {tool:5} half within {min(halves):.3f} to {max(halves):.3f} ms, 99% within {min(mosts):.3f} to {max(mosts):.3f} ms",
        flush=True,
    )

for name, url, count in (
    ("HTTP", "http://127.0.0.1:9300/", "100000"),
    ("HTTPS, full handshakes", "https://127.0.0.1:9543/", "15000"),
    ("HTTPS, oha reusing sessions", "https://127.0.0.1:9443/", "15000"),
):
    print(f"New connection for every request, {name}, 15 rounds")
    speeds = {"boha": [], "oha": []}
    for i in range(15):
        for tool in ("boha", "oha") if i % 2 else ("oha", "boha"):
            report, _ = run(tool, "-n", count, "-c", "50", "--disable-keepalive", url)
            speeds[tool].append(read(report, "Requests/sec:"))
    won = sum(a > b for a, b in zip(speeds["boha"], speeds["oha"]))
    a, b = statistics.median(speeds["boha"]), statistics.median(speeds["oha"])
    print(f"  boha {a:,.0f}, oha {b:,.0f} ({100 * (a / b - 1):+.0f}%). boha won {won} of 15", flush=True)
