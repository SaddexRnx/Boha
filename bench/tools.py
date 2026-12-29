"""Runs one load tester once and reads its results. Shared by race.py and duel.py.

BOHA and OHA name those two programs. wrk, ab, bombardier, hey and k6 must be on the PATH.
"""

import os
import re
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
CA = HERE + "/ng/tls/ca.pem"
BOHA = os.environ.get("BOHA", HERE + "/../boha-linux-x64")
OHA = os.environ.get("OHA", "oha")
K6_SCRIPT = HERE + "/k6.js"

TOOLS = ["boha", "wrk", "ab", "oha", "bombardier", "hey", "k6"]
HTTP2_TOOLS = ["boha", "h2load", "oha", "bombardier", "hey", "k6"]


def command(tool, url, conns, seconds):
    """The command that makes `tool` send as fast as it can, and how it writes its speed."""
    c, s = str(conns), str(seconds)
    if tool == "boha":
        return [BOHA, "--no-tui", "-z", s + "s", "-c", c, "--cacert", CA, url], r"Requests/sec:\s+([\d.]+)"
    if tool == "oha":
        return [OHA, "--no-tui", "--no-color", "-z", s + "s", "-c", c, "--cacert", CA, url], r"Requests/sec:\s+([\d.]+)"
    if tool == "wrk":
        return ["wrk", "-t2", "-c", c, "-d", s + "s", url], r"Requests/sec:\s+([\d.]+)"
    if tool == "ab":
        # -k reuses connections, as the others do by default. -n only has to be out of reach.
        return ["ab", "-k", "-c", c, "-t", s, "-n", "50000000", url], r"Requests per second:\s+([\d.]+)"
    if tool == "bombardier":
        return ["bombardier", "-c", c, "-d", s + "s", "-k", "-p", "r", url], r"Reqs/sec\s+([\d.]+)"
    if tool == "hey":
        return ["hey", "-z", s + "s", "-c", c, url], r"Requests/sec:\s+([\d.]+)"
    if tool == "k6":
        run = ["k6", "run", "--quiet", "--vus", c, "--duration", s + "s", "--insecure-skip-tls-verify"]
        return run + ["-e", "URL=" + url, K6_SCRIPT], r"http_reqs\.*:\s+\d+\s+([\d.]+)/s"
    raise ValueError(tool)


def http2_command(tool, url, conns, seconds, parallel):
    """The same with HTTP/2 and `parallel` requests at once on each connection. Only the first three can do more than 1."""
    c, s, p = str(conns), str(seconds), str(parallel)
    if tool == "h2load":
        return ["h2load", "-D", s, "-c", c, "-m", p, "-t", "2", url], r"finished in [\d.]+s, ([\d.]+) req/s"
    args, speed = command(tool, url, conns, seconds)
    more = {"boha": ["--http2", "-p", p], "oha": ["--http2", "-p", p], "bombardier": ["--http2"], "hey": ["-h2"], "k6": []}[tool]
    return [*args[:-1], *more, args[-1]], speed


def run(tool, url, conns=50, seconds=5, parallel=0):
    """Runs `tool` and answers its requests per second and its peak memory in MB. With `parallel`, over HTTP/2."""
    args, speed = http2_command(tool, url, conns, seconds, parallel) if parallel else command(tool, url, conns, seconds)
    done = subprocess.run(["/usr/bin/time", "-f", "PEAK_KB %M", *args], capture_output=True, text=True)
    output = done.stdout + done.stderr
    found = re.search(speed, output)
    if not found:
        raise RuntimeError(f"{tool} gave no result:\n{output[-600:]}")
    if tool == "boha" and not re.search(r"Errors:\s+0\n", output):
        raise RuntimeError(f"boha had errors:\n{output}")
    return float(found[1]), int(re.search(r"PEAK_KB (\d+)", output)[1]) / 1024
