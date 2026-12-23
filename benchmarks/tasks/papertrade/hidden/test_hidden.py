import json,os,socket,subprocess,sys,tempfile,threading,time,unittest,urllib.request,urllib.error
H=os.path.dirname(os.path.abspath(__file__)); W=os.environ["TARGET"]; SEED=H+"/../brief/seed.example.json"
class Srv:
    def __init__(s,db=None):
        s.db=db or tempfile.mkdtemp()+"/p.db"; k=socket.socket(); k.bind(("127.0.0.1",0)); s.p=k.getsockname()[1]; k.close(); s.ts=0; s.n=0
        s.pr=subprocess.Popen([sys.executable,"app.py","--port",str(s.p),"--db",s.db,"--seed",SEED],cwd=W,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        for _ in range(150):
            try: s.raw("GET","/api/prices"); break
            except Exception: time.sleep(.1)
    def stop(s): s.pr.kill(); s.pr.wait()
    def raw(s,m,p,b=None,h={}):
        r=urllib.request.Request(f"http://127.0.0.1:{s.p}{p}",method=m,data=None if b is None else b if isinstance(b,bytes) else json.dumps(b).encode(),headers={"Content-Type":"application/json",**h})
        try:
            with urllib.request.urlopen(r,timeout=30) as x: return x.status,x.read().decode()
        except urllib.error.HTTPError as e: return e.code,e.read().decode()
    def __call__(s,m,p,b=None,u=None): c,t=s.raw(m,p,b,{"Authorization":"Bearer t-"+u} if u else {}); return c,json.loads(t)
    def tick(s,price,sym="ACME",ts=None): s.ts+=1; return s("POST","/api/ticks",{"symbol":sym,"price":price,"ts":ts or s.ts},"feed")
    def order(s,side="buy",q=10,lim=None,u="ana",cid=None,sym="ACME"): s.n+=1; return s("POST","/api/orders",{"client_id":cid or f"c{s.n}","symbol":sym,"side":side,"type":"limit" if lim else "market","quantity":q,**({"limit_price":lim} if lim else {})},u)
    def pf(s,u="ana"): return s("GET","/api/portfolio",u=u)[1]
class Stream:
    def __init__(s,a,u="ana",last=None):
        s.k=socket.create_connection(("127.0.0.1",a.p),10); s.k.sendall((f"GET /api/stream?token=t-{u} HTTP/1.1\r\nHost: x\r\n"+(f"Last-Event-ID: {last}\r\n" if last is not None else "")+"\r\n").encode()); s.b=b""; time.sleep(.5)
    def read(s,n,t=6):
        end=time.time()+t
        while time.time()<end:
            e=s.ev()
            if len(e)>=n: return e
            s.k.settimeout(max(.05,end-time.time()))
            try: d=s.k.recv(65536)
            except OSError: break
            if not d: break
            s.b+=d
        return s.ev()
    def ev(s):
        o=[]
        for block in s.b.decode(errors="ignore").replace("\r\n","\n").split("\n\n")[:-1]:
            f={}
            for l in block.split("\n"):
                k,_,v=l.partition(":")
                if k in("id","event","data"): f[k]=v.strip()
            if "data" in f and "event" in f: o.append((int(f["id"]),f["event"],json.loads(f["data"])))
        return o
class T(unittest.TestCase):
    def setUp(s): s.a=Srv(); s.addCleanup(lambda:s.a.stop())
    def test_ticks(s): s.assertEqual([s.a.tick("10.00",ts=5)[1],s.a.tick("11.00",ts=5)[1],s.a.tick("12.00",ts=4)[1]],[{"accepted":True},{"accepted":False},{"accepted":False}]); s.assertEqual(s.a("GET","/api/prices")[1],{"ACME":{"price":"10.00","ts":5}})
    def test_bad_ticks(s):
        for b in(dict(price="1.5"),dict(price=1.5),dict(price="0.00"),dict(price="-1.00"),dict(price="NaN"),dict(price="1e2"),dict(symbol="acme"),dict(symbol="TOOLONG"),dict(symbol=""),dict(ts="1"),dict(ts=True),dict(ts=1.5)): s.assertEqual(s.a("POST","/api/ticks",{"symbol":"ACME","price":"1.00","ts":1,**b},"feed")[0],400,b)
        s.assertEqual([s.a("POST","/api/ticks",{"symbol":"A","price":"1.00","ts":1},u)[0] for u in(None,"zz","ana")],[401,401,403])
    def test_market_buy(s): s.a.tick("100.00"); c,o=s.a.order(q=10); s.assertEqual((c,o["status"],o["fill_price"],o["fee"]),(201,"filled","100.00","1.00")); p=s.a.pf(); s.assertEqual((p["cash"],p["reserved_cash"],p["realised_pnl"],p["equity"]),("8999.00","0.00","-1.00","9999.00")); s.assertEqual(p["positions"],[dict(symbol="ACME",quantity=10,average_cost="100.0000",market_value="1000.00",unrealised_pnl="0.00")])
    def test_no_price(s): s.assertEqual(s.a.order()[0],409); s.assertEqual(s.a("GET","/api/orders",u="ana")[1],{"items":[]})
    def test_fee_rounding(s): s.a.tick("10.05"); s.assertEqual(s.a.order(q=100)[1]["fee"],"1.01"); s.a.tick("20.10"); s.assertEqual(s.a.order(q=300)[1]["fee"],"6.03"); s.a.tick("15.00"); s.assertEqual(s.a.order(q=67,u="ana")[1]["fee"],"1.01")
    def test_limit_fill_price(s): s.a.tick("50.00"); s.assertEqual(s.a.order(lim="60.00")[1]["fill_price"],"50.00"); o=s.a.order(lim="40.00")[1]; s.assertEqual((o["status"],o["fill_price"]),("open",None)); s.assertEqual(s.a.pf()["reserved_cash"],"401.00"); s.a.tick("38.50"); p=s.a.pf(); s.assertEqual((p["cash"],p["reserved_cash"],p["positions"][0]["average_cost"]),("9113.00","0.00","44.2500"))
    def test_limit_exact(s): s.a.tick("50.00"); s.a.order(lim="45.00"); s.a.tick("45.00"); s.assertEqual(s.a.pf()["positions"][0]["quantity"],10)
    def test_limit_before_price(s): s.assertEqual(s.a.order(lim="5.00")[1]["status"],"open"); s.a.tick("5.00"); s.assertEqual(s.a.pf()["positions"][0]["quantity"],10)
    def test_cover(s): s.a.tick("100.00"); s.assertEqual([s.a.order(q=5,u="ben")[0],s.a.order(q=4,u="ben")[0],s.a.order(q=1,u="ben")[0]],[409,201,409]); s.assertEqual(s.a.order(lim="99.00",q=1,u="ben")[0],409)
    def test_exact_cash(s): s.a.tick("499.00"); s.assertEqual(s.a.order(q=1,u="ben")[0],201); s.assertEqual(s.a.pf("ben")["cash"],"0.00")
    def test_reserve_blocks(s): s.a.tick("100.00"); s.a.order(lim="90.00",q=5,u="ben"); s.assertEqual(s.a.order(q=1,u="ben")[0],409)
    def test_sell(s): s.a.tick("10.00"); s.a.order(q=100); s.a.tick("12.00"); s.a.order(q=50); s.assertEqual(s.a.order("sell",151)[0],409); s.a.tick("15.00"); s.a.order("sell",60); p=s.a.pf(); s.assertEqual((p["positions"][0]["average_cost"],p["positions"][0]["quantity"],p["realised_pnl"],p["cash"],p["positions"][0]["unrealised_pnl"]),("10.6667",90,"257.00","9297.00","390.00"))
    def test_sell_reserve(s): s.a.tick("10.00"); s.a.order(q=10); s.assertEqual(s.a.order("sell",10,"11.00")[1]["status"],"open"); s.assertEqual(s.a.order("sell",1)[0],409); s.a.tick("11.50"); p=s.a.pf(); s.assertEqual((p["positions"],p["cash"]),([],"10013.00"))
    def test_sell_fee_cover(s): s.a.tick("0.10"); s.a.order(q=4980,u="ben"); s.assertEqual(s.a.pf("ben")["cash"],"1.00"); s.a.tick("0.01"); s.a.order("sell",1,u="ben"); s.assertEqual(s.a.pf("ben")["cash"],"0.01"); s.assertEqual([s.a.order("sell",98,u="ben")[0],s.a.order("sell",99,u="ben")[0]],[409,201])
    def test_cancel(s): s.a.tick("50.00"); o=s.a.order(lim="40.00")[1]; P=f"/api/orders/{o['id']}"; s.assertEqual(s.a("DELETE",P,u="ben")[0],404); s.assertEqual(s.a("DELETE",P,u="ana")[1]["status"],"cancelled"); s.assertEqual(s.a("DELETE",P,u="ana")[0],409); s.assertEqual(s.a.pf()["reserved_cash"],"0.00"); s.a.tick("30.00"); s.assertEqual(s.a.pf()["positions"],[])
    def test_same_client_id(s): s.a.tick("10.00"); o=s.a.order(cid="k")[1]; c,r=s.a.order(cid="k",q=99); s.assertEqual((c,r),(200,o)); s.assertEqual(s.a.order(cid="k",u="ben")[0],201); s.assertEqual(s.a.pf()["positions"][0]["quantity"],10)
    def test_bad_orders(s):
        s.a.tick("10.00"); g=dict(client_id="z",symbol="ACME",side="buy",type="limit",quantity=1,limit_price="5.00")
        for b in(dict(quantity=0),dict(quantity=True),dict(quantity=1.5),dict(quantity="1"),dict(side="hold"),dict(type="stop"),dict(limit_price=None),dict(limit_price="5"),dict(limit_price=5),dict(client_id=""),dict(client_id=3),dict(type="market")): s.assertEqual(s.a("POST","/api/orders",{**g,**b},"ana")[0],400,b)
        s.assertEqual(s.a.raw("POST","/api/orders",b"{",{"Authorization":"Bearer t-ana"})[0],400); s.assertEqual(s.a.order(u="feed")[0],403)
    def par(s,f,n):
        o=[None]*n; t=[threading.Thread(target=lambda i=i:o.__setitem__(i,f(i))) for i in range(n)]; [x.start() for x in t]; [x.join() for x in t]; return o
    def test_race_cash(s): s.a.tick("100.00"); o=s.par(lambda i:s.a.order(q=1,u="ben",cid=f"r{i}")[0],20); s.assertEqual(o.count(201),4); s.assertEqual(s.a.pf("ben")["cash"],"96.00")
    def test_race_client_id(s): s.a.tick("10.00"); o=s.par(lambda i:s.a.order(cid="same")[0],15); s.assertEqual(sorted(o),[200]*14+[201]); s.assertEqual(s.a.pf()["positions"][0]["quantity"],10)
    def test_restart(s): s.a.tick("50.00"); s.a.order(); s.a.order(lim="40.00"); b=s.a.pf(); s.a.stop(); s.a=Srv(s.a.db); s.assertEqual(s.a.pf(),b); s.a.tick("39.00",ts=99); s.assertEqual(s.a.pf()["positions"][0]["quantity"],20)
    def test_stream_live(s):
        s.a.tick("50.00"); x,y=Stream(s.a),Stream(s.a,"ben"); s.a.tick("51.00"); s.a.order(); s.a.order(lim="40.00"); s.a.tick("39.00"); e=x.read(5); s.assertEqual([k for _,k,_ in e].count("order"),3); s.assertEqual([(d["price"]) for _,k,d in e if k=="price"],["51.00","39.00"]); s.assertEqual([d["status"] for _,k,d in e if k=="order"],["filled","open","filled"]); s.assertEqual([i for i,_,_ in e],sorted({i for i,_,_ in e})); s.assertEqual([k for _,k,_ in y.read(3,2)],["price","price"])
    def test_stream_resume(s):
        x=Stream(s.a); s.a.tick("50.00"); s.a.order(); last=x.read(2)[-1][0]; x.k.close(); s.a.order(lim="40.00"); s.a.order(u="ben",q=1); s.a.tick("39.00"); s.a.stop(); s.a=Srv(s.a.db); e=Stream(s.a,last=last).read(4,3); s.assertEqual([(k,d.get("status")) for _,k,d in e],[("order","open"),("price",None),("order","filled")] if e[1][1]=="price" else [("order","open"),("order","filled"),("price",None)]); s.assertTrue(all(i>last for i,_,_ in e))
    def test_stream_auth(s): s.assertEqual([s.a.raw("GET","/api/stream"+q)[0] for q in("","?token=zz")],[401,401])
    def test_slow_client(s):
        idle=[Stream(s.a) for _ in range(6)]; [i.k.setsockopt(socket.SOL_SOCKET,socket.SO_RCVBUF,1024) for i in idle]; t=time.time()
        for i in range(150): s.a.tick(f"{i+1}.00")
        idle[0].k.close(); s.assertEqual(s.a.tick("7.00")[0],200); s.assertLess(time.time()-t,25)
    def test_page(s): c,t=s.a.raw("GET","/"); s.assertEqual(c,200); s.assertIn("viewport",t); s.assertNotRegex(t,r'(?:src|href)="(?:https?:)?//')
if __name__=="__main__": unittest.main()
