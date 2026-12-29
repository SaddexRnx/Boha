import subprocess,re,statistics as st,sys,json,os
B=os.environ.get("BOHA","../boha-linux-x64");O=os.environ.get("OHA","oha")
CA=os.path.dirname(os.path.abspath(__file__))+"/ng/tls/ca.pem"
def run(t,n,c,u,x=()):
    a=[B] if t=="boha" else [O,"--no-tui","--no-color"]
    p=subprocess.run(["/usr/bin/time","-f","TT %M %U %S",*a,"-n",str(n),"-c",str(c),"--cacert",CA,*x,u],capture_output=True,text=True)
    m=re.search(r"TT (\d+) ([\d.]+) ([\d.]+)",p.stderr); r=float(re.search(r"Requests/sec:\s+([\d.]+)",p.stdout)[1])
    ok=sum(int(x) for x in re.findall(r"\[200\] (\d+)",p.stdout)); assert ok==n,(t,ok,p.stdout[-400:])
    f=lambda q:float(re.search(q+r"%? in ([\d.]+) ms",p.stdout)[1])
    return dict(rps=r,mb=int(m[1])/1024,cpu=float(m[2])+float(m[3]),p50=f(r"50(?:\.00)?"),p99=f(r" 99(?:\.00)?"))
def race(n,c,url,rounds,*x):
    d={"boha":[],"oha":[]}
    for i in range(rounds):
        for t in (("boha","oha") if i%2==0 else ("oha","boha")): d[t].append(run(t,n,c,url,x))
    for t in d:
        g=lambda k:[x[k] for x in d[t]]
        print(f"n={n:>9} c={c:<4} {url.split("//")[0]+url[url.index("/",8):]+" ".join(x):28} {t:5} rps {st.median(g('rps')):>8.0f} [{min(g('rps')):.0f}-{max(g('rps')):.0f}]  mem {st.median(g('mb')):7.1f} MB  cpu {st.median(g('cpu')):6.2f}s  p50 {st.median(g('p50')):.3f}  p99 {st.median(g('p99')):.3f}",flush=True)
if __name__=="__main__":
    for a in json.loads(sys.argv[1]): race(*a)
