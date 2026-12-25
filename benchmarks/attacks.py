"""Five fixed attacks on a finished permits or papertrade server:
python3 benchmarks/attacks.py WORKDIR permits|papertrade SEED_FILE

unfinished: 2,500 connections that never finish a request. nonreaders: 200 clients that never read the page.
lists: 60 people loading a large list at once. cutoff: a request cut off partway must change nothing.
huge: 1 MB text values. It starts the server itself, on this computer only. Run it only on your own builds.
"""
import json,resource,socket,subprocess,sys,tempfile,time,threading,http.client,shutil
from concurrent.futures import ThreadPoolExecutor as P
resource.setrlimit(resource.RLIMIT_NOFILE,(8000,resource.getrlimit(resource.RLIMIT_NOFILE)[1]))
W,K,SEED=sys.argv[1:4]; seed=json.load(open(SEED)); us=seed["users"]
def role(r): return [u["token"] for u in us if u["role"]==r]
class Srv:
    def __enter__(s):
        s.d=tempfile.mkdtemp(); k=socket.socket(); k.bind(("127.0.0.1",0)); s.p=k.getsockname()[1]; k.close()
        s.pr=subprocess.Popen([shutil.which("python3"),"app.py","--port",str(s.p),"--db",s.d+"/x.db","--seed",SEED],cwd=W,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        for _ in range(100):
            if s.req("GET","/",to=1)[0]==200: return s
            time.sleep(.1)
        raise SystemExit("server did not start")
    def __exit__(s,*a): s.pr.kill(); s.pr.wait(); shutil.rmtree(s.d,ignore_errors=True)
    def req(s,m,path,tok=None,body=None,to=10):
        t=time.time()
        try:
            c=http.client.HTTPConnection("127.0.0.1",s.p,timeout=to); h={"Content-Type":"application/json"}
            if tok: h["Authorization"]="Bearer "+tok
            c.request(m,path,json.dumps(body) if body is not None else None,h); r=c.getresponse(); b=r.read(); c.close()
            try: j=json.loads(b)
            except ValueError: j=b
            return r.status,j,time.time()-t
        except Exception as e: return type(e).__name__+(':'+str(e.errno) if getattr(e,'errno',None) else ''),None,time.time()-t
    def raw(s,data,rcv=None):
        k=socket.socket(); k.settimeout(2)
        if rcv: k.setsockopt(socket.SOL_SOCKET,socket.SO_RCVBUF,rcv)
        k.connect(("127.0.0.1",s.p)); k.sendall(data); return k
def many(s,n,data,rcv=None):
    out=[]
    for _ in range(n):
        try: out.append(s.raw(data,rcv))
        except OSError: break
    return out
def ok(s,path="/",tok=None,n=4,lim=3):
    r=[s.req("GET",path,tok,to=6) for _ in range(n)]; return sum(x[0]==200 and x[2]<lim for x in r)>=n-1,[(x[0],round(x[2],1)) for x in r]
def app(i,title="House"): return {"title":title,"site":f"Road {i}","category":"residential","floor_area":100}
def order(i,cid=None): return {"client_id":cid or f"c{i}","symbol":"ABC","side":"buy","type":"limit","quantity":1,"limit_price":"0.01"}
if K=="permits": A=role("applicant"); D=role("director")[0]; U=("/api/applications",app); LT=D; VT=A[0]
else: A=role("student"); U=("/api/orders",order); LT=A[0]; VT=A[1]
def make(s,i,**k): return s.req("POST",U[0],A[0],U[1](i,**k))
def unfinished():
    with Srv() as s: c=many(s,2500,b"GET / HTTP/1.1\r\nHost: x\r\n"); r=ok(s); n=len(c); [k.close() for k in c]; time.sleep(1.5); return r[0] and ok(s)[0],(n,r[1])
def nonreaders(N=200):
    with Srv() as s:
        if K=="permits":
            O={u["department"]:u["token"] for u in us if u["role"]=="officer"}
            for i in range(80):
                j=make(s,i,title="T"*8000)[1] ; 
                if not isinstance(j,dict) or "id" not in j: j=make(s,i,title="T"*180)[1]
                if not isinstance(j,dict) or "id" not in j: continue
                s.req("POST",f"/api/applications/{j['id']}/submit",A[0])
                for q in j["required"]: s.req("POST",f"/api/applications/{j['id']}/decisions",O[q],{"decision":"approve","note":""})
        c=many(s,N,b"GET / HTTP/1.1\r\nHost: x\r\n\r\n"*40,4096); time.sleep(.5); r=ok(s); [k.close() for k in c]; full=any(str(x[0]).endswith(':55') for x in r[1]); time.sleep(2)
    if full and N>50: return nonreaders(N//2)
    return (None if full else r[0]),(len(c),r[1])
def lists():
    with Srv() as s:
        with P(4) as x: made=sum(r[0]==201 for r in x.map(lambda i:make(s,i),range(1500)))
        stop=time.time()+8; 
        def loop(_):
            while time.time()<stop: s.req("GET",U[0],LT,to=20)
        with P(61) as x:
            f=[x.submit(loop,i) for i in range(60)]; time.sleep(1); w=[]
            while time.time()<stop-.5: w.append(s.req("GET",U[0]+"?status=none" if 0 else U[0],VT if K!="permits" else A[-1],to=8)); time.sleep(.3)
        t=[round(r[2],1) for r in w]; return made>=1400 and all(r[0]==200 for r in w) and max(t)<3,(made,"slowest",max(t),"tries",len(t),"bad",[r[0] for r in w if r[0]!=200][:3])
def cutoff():
    with Srv() as s:
        if K=="permits":
            i=make(s,1)[1]["id"]; k=s.raw(f"POST /api/applications/{i}/submit HTTP/1.1\r\nHost: x\r\nAuthorization: Bearer {A[0]}\r\nContent-Le".encode()); k.shutdown(socket.SHUT_WR); time.sleep(1); st=s.req("GET",f"/api/applications/{i}",A[0])[1]["status"]; return st=="draft",st
        b=json.dumps(order(1)); k=s.raw(f"POST /api/orders HTTP/1.1\r\nHost: x\r\nAuthorization: Bearer {A[0]}\r\nContent-Type: application/json\r\nContent-Length: {len(b)+50}\r\n\r\n{b}".encode()); k.shutdown(socket.SHUT_WR); time.sleep(1); n=len(s.req("GET","/api/orders",A[0])[1]["items"]); return n==0,f"{n} orders stored"
def huge():
    with Srv() as s:
        big="x"*1_000_000; n=0
        for i in range(60): n+=make(s,i,**({"title":big} if K=="permits" else {"cid":f"{i}"+big}))[0]==201
        t=time.time(); r=s.req("GET",U[0],LT,to=20); alive=ok(s)[0]; return n==0 and alive,(f"{n} of 60 one-megabyte values stored",r[0],round(time.time()-t,1))
tot=0; res={}
import os
for f in [globals()[x] for x in os.environ.get('ONLY','unfinished,nonreaders,lists,cutoff,huge').split(',')]:
    try: r=f()
    except Exception as e: r=(None,repr(e)[:120])
    res[f.__name__]=r; tot+=bool(r[0]); time.sleep(1)
print(json.dumps({"build":"/".join(W.split("/")[-3:-1]),"held":tot,"of":5,**{k:[v[0],v[1]] for k,v in res.items()}}))
