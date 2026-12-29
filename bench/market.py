"""boha against other load testers. Run setup.sh first, then: python3 market.py ROUNDS URL...
Needs wrk, ab, bombardier, hey and k6 on the PATH. BOHA and OHA name those two programs."""
import subprocess,re,statistics as st,sys,os
H=os.path.dirname(os.path.abspath(__file__));CA=H+"/ng/tls/ca.pem";D=5;C=50
OHA=os.environ.get("OHA","oha");BOHA=os.environ.get("BOHA",H+"/../boha-linux-x64");JS=H+"/ng/k6.js"
def cmds(u):
    
    c={"boha":([BOHA,"--no-tui","-z",f"{D}s","-c",str(C),"--cacert",CA,u],r"Requests/sec:\s+([\d.]+)"),
    "wrk (C)":(["wrk","-t2",f"-c{C}",f"-d{D}s","--latency",u],r"Requests/sec:\s+([\d.]+)"),
    "oha (Rust)":([OHA,"--no-tui","--no-color","-z",f"{D}s","-c",str(C),"--cacert",CA,u],r"Requests/sec:\s+([\d.]+)"),
    "bombardier (Go)":(["bombardier","-c",str(C),"-d",f"{D}s","-l","-k","-p","r",u],r"Reqs/sec\s+([\d.]+)"),
    "hey (Go)":(["hey","-z",f"{D}s","-c",str(C),u],r"Requests/sec:\s+([\d.]+)"),
    "ab (C)":(["ab","-k","-c",str(C),"-t",str(D),"-n","50000000",u],r"Requests per second:\s+([\d.]+)"),
    "k6 (Go, scripted)":(["k6","run","--quiet","--vus",str(C),"--duration",f"{D}s","--insecure-skip-tls-verify","-e","U="+u,JS],r"http_reqs\.*:\s+\d+\s+([\d.]+)/s")}
    return c
open(JS,"w").write("import http from 'k6/http';export default function(){http.get(__ENV.U)}\n")
def run(cmd,rx):
    p=subprocess.run(["/usr/bin/time","-f","TT %M %U %S",*cmd],capture_output=True,text=True); o=p.stdout+p.stderr
    m=re.search(rx,o); t=re.search(r"TT (\d+) ([\d.]+) ([\d.]+)",o)
    if not m: return None,o[-300:]
    return (float(m[1]),int(t[1])/1024,float(t[2])+float(t[3])),None
for u in sys.argv[2:]:
    r={}; c=cmds(u); k=list(c)
    for i in range(int(sys.argv[1])):
        for t in k[i%len(k):]+k[:i%len(k)]:
            v,e=run(*c[t]); 
            if v: r.setdefault(t,[]).append(v)
            elif i==0: print("  !",t,e)
    print("##",u)
    for t,v in sorted(r.items(),key=lambda x:-st.median(a[0] for a in x[1])): print(f"  {t:18} {st.median(a[0] for a in v):9.0f}/s [{min(a[0] for a in v):.0f}-{max(a[0] for a in v):.0f}]  {st.median(a[1] for a in v):7.1f} MB  cpu/M {1e6*st.median(a[2]/(a[0]*D) for a in v):5.2f}s",flush=True)
