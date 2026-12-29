"""Records every load tester racing to 3 million requests, for the video.

The count comes from the server, not from the tools: nginx says how many requests it has served.
Each tool runs alone, once, and is stopped after LIMIT seconds. Writes results/race.json.
"""

import json
import re
import subprocess
import time
import urllib.request

from tools import HERE, TOOLS, command

GOAL = 3_000_000
LIMIT = 24
URL = "http://127.0.0.1:9300/"


def served():
    """How many requests nginx has answered so far, this one included."""
    text = urllib.request.urlopen("http://127.0.0.1:9301/").read().decode()
    return int(text.split("\n")[2].split()[2])


def memory_mb(pid):
    try:
        status = open(f"/proc/{pid}/status").read()
    except OSError:
        return None
    found = re.search(r"VmRSS:\s+(\d+)", status)
    return int(found[1]) / 1024 if found else None


race = {}
for tool in TOOLS:
    time.sleep(2)
    args, _ = command(tool, URL, 50, LIMIT + 5)
    before = served()
    asked = 0
    start = time.time()
    runner = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    track = []
    while True:
        time.sleep(0.05)
        asked += 1
        done = served() - before - asked
        now = time.time() - start
        track.append((round(now, 3), done, memory_mb(runner.pid)))
        if done >= GOAL or now >= LIMIT:
            break
    runner.kill()
    runner.wait()
    race[tool] = track
    print(f"{tool:11} {track[-1][1]:9,} requests in {track[-1][0]:5.2f} s, {track[-1][2]:.0f} MB", flush=True)

json.dump({"goal": GOAL, "limit": LIMIT, "tracks": race}, open(HERE + "/results/race.json", "w"))
