"""Six load testers against a real website over the internet, with a fixed and small number of visits.

    python3 online.py URL

Only for a website you own. It sends 100 visits first, then 5 rounds of 330 from each tool: 10,000 in
all. It stops at the first reply that is not a 200. wrk is missing because it can't stop at a count.
"""

import json
import re
import statistics
import subprocess
import sys
import time

from tools import BOHA, HERE, OHA

FIRST, VISITS, ROUNDS, CONNS = 100, 330, 5, 10
TOOLS = ["boha", "oha", "ab", "bombardier", "hey", "k6"]
url = sys.argv[1]


def number(pattern, text):
    found = re.search(pattern, text)
    return float(found[1]) if found else 0.0


def run(tool, visits):
    """Answers how many replies were a 200, requests per second, and the median time in ms."""
    n, c = str(visits), str(CONNS)
    args = {
        "boha": [BOHA, "-n", n, "-c", c, "--output-format", "json", url],
        "oha": [OHA, "-n", n, "-c", c, "--no-tui", "--output-format", "json", url],
        "ab": ["ab", "-k", "-n", n, "-c", c, url],
        "bombardier": ["bombardier", "-n", n, "-c", c, "-l", "-p", "r", "-o", "json", url],
        "hey": ["hey", "-n", n, "-c", c, url],
        "k6": ["k6", "run", "--quiet", "--vus", c, "--iterations", n, "-e", "URL=" + url, HERE + "/k6.js"],
    }[tool]
    done = subprocess.run(args, capture_output=True, text=True, timeout=120)
    out = done.stdout
    if tool in ("boha", "oha"):
        report = json.loads(out)
        good = report["statusCodeDistribution"].get("200", 0)
        return good, report["summary"]["requestsPerSec"], (report["latencyPercentiles"]["p50"] or 0) * 1000
    if tool == "ab":
        good = number(r"Complete requests:\s+(\d+)", out) - number(r"Non-2xx responses:\s+(\d+)", out)
        return good, number(r"Requests per second:\s+([\d.]+)", out), number(r"\n\s+50%\s+(\d+)", out)
    if tool == "bombardier":
        result = json.loads(out)["result"]
        return result["req2xx"], result["req2xx"] / result["timeTakenSeconds"], result["latency"]["percentiles"]["50"] / 1000
    if tool == "hey":
        return number(r"\[200\]\s+(\d+)", out), number(r"Requests/sec:\s+([\d.]+)", out), number(r"50% in ([\d.]+)", out) * 1000
    # k6 marks every reply of 400 or more as failed.
    good = number(r"http_reqs\.*:\s+(\d+)", out) * (1 - number(r"http_req_failed\.*:\s+([\d.]+)%", out) / 100)
    middle = re.search(r"http_req_duration\.*:.*?med=([\d.]+)(µs|ms|s)", out)
    scale = {"µs": 0.001, "ms": 1, "s": 1000}
    return good, number(r"http_reqs\.*:\s+\d+\s+([\d.]+)/s", out), float(middle[1]) * scale[middle[2]] if middle else 0.0


def checked(tool, visits):
    good, speed, middle = run(tool, visits)
    if round(good) != visits:
        sys.exit(f"stopped: {tool} got {good:.0f} good replies out of {visits}")
    return speed, middle


checked("boha", FIRST)
print(f"{url}: first {FIRST} visits all answered", flush=True)
seen = {tool: [] for tool in TOOLS}
for i in range(ROUNDS):
    for tool in TOOLS[i:] + TOOLS[:i]:
        time.sleep(1)
        seen[tool].append(checked(tool, VISITS))
print(f"{ROUNDS} rounds of {VISITS} visits each, {CONNS} connections. Every visit got a 200.")
for tool in sorted(TOOLS, key=lambda t: -statistics.median(speed for speed, _ in seen[t])):
    speeds, middles = zip(*seen[tool])
    print(
        f"  {tool:11} {statistics.median(speeds):8,.0f}/s  ({min(speeds):,.0f} to {max(speeds):,.0f})   half within {statistics.median(middles):6.2f} ms"
    )
