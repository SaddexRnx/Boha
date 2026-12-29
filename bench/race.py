"""Races every load tester on the same address, one at a time.

    python3 race.py ROUNDS URL...
    python3 race.py --http2 ROUNDS URL...

The order changes each round, so no tool always runs first. Prints the median of the rounds.
"""

import statistics
import sys

from tools import HTTP2_TOOLS, TOOLS, run

http2 = sys.argv[1] == "--http2"
if http2:
    TOOLS = HTTP2_TOOLS
rounds, *urls = sys.argv[2 if http2 else 1 :]
rounds = int(rounds)
for url in urls:
    speeds = {tool: [] for tool in TOOLS}
    memory = {tool: [] for tool in TOOLS}
    for i in range(rounds):
        turn = i % len(TOOLS)
        for tool in TOOLS[turn:] + TOOLS[:turn]:
            speed, mb = run(tool, url, parallel=1 if http2 else 0)
            speeds[tool].append(speed)
            memory[tool].append(mb)
    print(f"{url}, {rounds} rounds of 5 s, 50 connections{', HTTP/2' if http2 else ''}")
    for tool in sorted(TOOLS, key=lambda t: -statistics.median(speeds[t])):
        s = speeds[tool]
        print(
            f"  {tool:11} {statistics.median(s):9,.0f}/s  ({min(s):,.0f} to {max(s):,.0f})  {statistics.median(memory[tool]):6.1f} MB",
            flush=True,
        )
