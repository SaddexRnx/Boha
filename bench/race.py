"""Races every load tester on the same address, one at a time.

    python3 race.py ROUNDS URL...

The order changes each round, so no tool always runs first. Prints the median of the rounds.
"""

import statistics
import sys

from tools import TOOLS, run

rounds, urls = int(sys.argv[1]), sys.argv[2:]
for url in urls:
    speeds = {tool: [] for tool in TOOLS}
    memory = {tool: [] for tool in TOOLS}
    for i in range(rounds):
        turn = i % len(TOOLS)
        for tool in TOOLS[turn:] + TOOLS[:turn]:
            speed, mb = run(tool, url)
            speeds[tool].append(speed)
            memory[tool].append(mb)
    print(f"{url}, {rounds} rounds of 5 s, 50 connections")
    for tool in sorted(TOOLS, key=lambda t: -statistics.median(speeds[t])):
        s = speeds[tool]
        print(
            f"  {tool:11} {statistics.median(s):9,.0f}/s  ({min(s):,.0f} to {max(s):,.0f})  {statistics.median(memory[tool]):6.1f} MB",
            flush=True,
        )
