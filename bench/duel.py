"""Head-to-head rounds between boha and one rival.

    python3 duel.py RIVAL ROUNDS URL [CONNECTIONS [PARALLEL]]

With PARALLEL, over HTTP/2 with that many requests at once on each connection.

Who goes first swaps every round. "Luck" is the chance of a result at least this one-sided if the
two were really equal (a two-sided sign test).
"""

import statistics
import sys
from math import comb

from tools import run

rival, rounds, url = sys.argv[1], int(sys.argv[2]), sys.argv[3]
conns = int(sys.argv[4]) if len(sys.argv) > 4 else 50
parallel = int(sys.argv[5]) if len(sys.argv) > 5 else 0

ours, theirs = [], []
for i in range(rounds):
    for tool in ("boha", rival) if i % 2 else (rival, "boha"):
        speed, _ = run(tool, url, conns, seconds=3, parallel=parallel)
        (ours if tool == "boha" else theirs).append(speed)
    print(
        f"  round {i + 1:2}: boha {ours[-1]:9,.0f}   {rival} {theirs[-1]:9,.0f}   {'boha' if ours[-1] > theirs[-1] else rival}",
        flush=True,
    )

won = sum(a > b for a, b in zip(ours, theirs))
luck = min(1, 2 * sum(comb(rounds, k) for k in range(max(won, rounds - won), rounds + 1)) / 2**rounds)
a, b = statistics.median(ours), statistics.median(theirs)
print(
    f"{url}, {conns} connections{f', HTTP/2 with {parallel} at once' if parallel else ''}: boha {a:,.0f}, {rival} {b:,.0f} ({100 * (a / b - 1):+.0f}%). boha won {won} of {rounds}, luck {luck:.2g}"
)
