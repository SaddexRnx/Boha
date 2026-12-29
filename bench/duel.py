"""Head-to-head rounds, order swapped each time: who wins, by how much, and could it be luck?"""
import sys,json,statistics as st
from math import comb
from race import run
def duel(n,c,url,rounds,*x):
    d={"boha":[],"oha":[]}
    for i in range(rounds):
        for t in (("boha","oha") if i%2==0 else ("oha","boha")): d[t].append(run(t,n,c,url,x))
    b=[r["rps"] for r in d["boha"]]; o=[r["rps"] for r in d["oha"]]; w=sum(p>q for p,q in zip(b,o))
    luck=min(1,2*sum(comb(rounds,k) for k in range(max(w,rounds-w),rounds+1))/2**rounds)
    print(f"{url} {' '.join(x)}: boha {st.median(b):.0f} oha {st.median(o):.0f} ({100*(st.median(b)/st.median(o)-1):+.0f}%) boha won {w}/{rounds} rounds, chance of luck {luck:.2g}; cpu {st.median(r['cpu'] for r in d['boha']):.2f}s vs {st.median(r['cpu'] for r in d['oha']):.2f}s",flush=True)
if __name__=="__main__":
    for a in json.loads(sys.argv[1]): duel(*a)
