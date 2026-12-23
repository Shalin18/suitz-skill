import hashlib,json,os,socket,subprocess,sys,tempfile,threading,time,unittest,urllib.request,urllib.error
H=os.path.dirname(os.path.abspath(__file__)); W=os.environ["TARGET"]; SEED=H+"/../brief/seed.example.json"
class Srv:
    def __init__(s,today="2026-12-01",db=None):
        s.db=db or tempfile.mkdtemp()+"/p.db"; k=socket.socket(); k.bind(("127.0.0.1",0)); s.p=k.getsockname()[1]; k.close()
        s.pr=subprocess.Popen([sys.executable,"app.py","--port",str(s.p),"--db",s.db,"--seed",SEED,"--today",today],cwd=W,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        for _ in range(150):
            try: s.raw("GET","/"); break
            except Exception: time.sleep(.1)
    def stop(s): s.pr.kill(); s.pr.wait()
    def raw(s,m,p,b=None,h={}):
        r=urllib.request.Request(f"http://127.0.0.1:{s.p}{p}",method=m,data=None if b is None else b if isinstance(b,bytes) else json.dumps(b).encode(),headers={"Content-Type":"application/json",**h})
        try:
            with urllib.request.urlopen(r,timeout=30) as x: return x.status,x.read().decode()
        except urllib.error.HTTPError as e: return e.code,e.read().decode()
    def __call__(s,m,p,b=None,u=None): c,t=s.raw(m,p,b,{"Authorization":"Bearer t-"+u} if u else {}); return c,json.loads(t)
N=dict(title="House",site="Plot 4",category="residential",floor_area=120)
class T(unittest.TestCase):
    def setUp(s): s.a=Srv(); s.addCleanup(lambda:s.a.stop())
    def at(s,day): s.a.stop(); s.a=Srv(day,s.a.db)
    def new(s,sub=True,u="amal",**k):
        c,r=s.a("POST","/api/applications",{**N,**k},u); s.assertEqual(c,201,r)
        if sub: c,x=s.a("POST",f"/api/applications/{r['id']}/submit",{},u); s.assertEqual(c,200,x)
        return r["id"]
    def dec(s,i,u,d="approve",note="ok"): return s.a("POST",f"/api/applications/{i}/decisions",{"decision":d,"note":note},u)
    def get(s,i,u="dir"): return s.a("GET","/api/applications/"+i,u=u)[1]
    def test_create(s): c,r=s.a("POST","/api/applications",N,"amal"); s.assertEqual((c,r["id"],r["status"],r["revision"],r["due"],r["permit"],r["required"],r["decisions"],r["applicant"]),(201,"BP-2026-0001","draft",1,None,None,["zoning","structural"],[],"Amal Builders"))
    def test_required(s): s.assertEqual([len(s.get(s.new(category=c,floor_area=f))["required"]) for c,f in(("residential",500),("residential",500.5),("commercial",10),("industrial",10))],[2,3,3,3])
    def test_invalid(s):
        for k in({"title":" "},{"title":5},{"category":"farm"},{"floor_area":0},{"floor_area":"9"},{"floor_area":True},{"site":None}): s.assertEqual(s.a("POST","/api/applications",{**N,**k},"amal")[0],400,k)
        for b in(b"{",b"[]",b"\xff",b'{"title":"a","site":"b","category":"residential","floor_area":NaN}'): s.assertEqual(s.a.raw("POST","/api/applications",b,{"Authorization":"Bearer t-amal"})[0],400,b)
    def test_auth(s): i=s.new(); s.assertEqual([s.a("POST","/api/applications",N,u)[0] for u in(None,"nope","zon","dir")],[401,401,403,403]); s.assertEqual([s.a("GET","/api/audit",u=u)[0] for u in(None,"amal","zon","dir","aud")],[401,403,403,200,200]); s.assertEqual([s.dec(i,u)[0] for u in("amal","dir","fire")],[403]*3)
    def test_visibility(s): i=s.new(); s.assertEqual([s.a("GET","/api/applications/"+i,u=u)[0] for u in("amal","bo","zon")],[200,404,200]); s.assertEqual(s.a("GET","/api/applications",u="bo")[1]["items"],[]); s.assertEqual([s.a(m,f"/api/applications/{i}"+x,N,"bo")[0] for m,x in(("PUT",""),("POST","/submit"))],[404,404])
    def test_due_skips_weekend_and_holiday(s): i=s.new(); s.assertEqual(s.get(i)["due"],"2026-12-15"); s.at("2026-12-10"); j=s.new(); s.assertEqual(s.get(j)["due"],s.wd("2026-12-10",10))
    def wd(s,d,n):
        import datetime as t
        x=t.date.fromisoformat(d)
        while n: x+=t.timedelta(1); n-=x.weekday() not in(4,5) and str(x)!="2026-12-20"
        return str(x)
    def test_submit_on_weekend(s): s.at("2026-12-04"); s.assertEqual(s.get(s.new())["due"],s.wd("2026-12-04",10))
    def test_approve(s): i=s.new(); s.assertEqual(s.dec(i,"zon")[1]["status"],"in_review"); r=s.dec(i,"str")[1]; s.assertEqual((r["status"],r["permit"],len(r["decisions"])),("approved","P-000001",2)); s.assertEqual(s.dec(i,"zon")[0],409); j=s.new(u="bo"); s.dec(j,"str"); s.assertEqual(s.dec(j,"zon")[1]["permit"],"P-000002")
    def test_one_decision_each(s): i=s.new(); s.dec(i,"zon"); s.assertEqual(s.dec(i,"zon")[0],409)
    def test_reject(s): i=s.new(); s.assertEqual(s.dec(i,"zon","reject","")[0],400); s.assertEqual(s.dec(i,"zon","reject","bad")[1]["status"],"rejected"); s.assertEqual(s.dec(i,"str")[0],409); s.assertEqual(s.a("POST",f"/api/applications/{i}/submit",{},"amal")[0],409); s.assertEqual(s.dec(s.new(),"zon","maybe")[0],400)
    def test_clock_pauses(s):
        i=s.new(); s.at("2026-12-07"); r=s.dec(i,"zon","request_changes","fix")[1]; s.assertEqual((r["status"],r["due"]),("returned",None)); s.at("2026-12-16"); s.assertEqual(s.a("GET","/api/applications?overdue=1",u="dir")[1]["items"],[])
        r=s.a("POST",f"/api/applications/{i}/submit",{},"amal")[1]; s.assertEqual((r["status"],r["revision"],r["due"]),("in_review",2,s.wd("2026-12-16",6))); s.assertEqual(s.dec(i,"zon")[0],200); r=s.dec(i,"str")[1]; s.assertEqual((r["status"],[d["revision"] for d in r["decisions"]]),("approved",[1,2,2]))
    def test_clock_two_pauses(s):
        i=s.new(); s.at("2026-12-03"); s.dec(i,"zon","request_changes","a"); s.at("2026-12-08"); s.a("POST",f"/api/applications/{i}/submit",{},"amal"); s.at("2026-12-10"); s.dec(i,"str","request_changes","b"); s.at("2026-12-13"); s.assertEqual(s.a("POST",f"/api/applications/{i}/submit",{},"amal")[1]["due"],s.wd("2026-12-13",6))
    def test_clock_minimum(s): i=s.new(); s.at("2026-12-30"); s.dec(i,"zon","request_changes","late"); s.assertEqual(s.a("POST",f"/api/applications/{i}/submit",{},"amal")[1]["due"],"2026-12-31")
    def test_overdue(s): i=s.new(); f=lambda:[x["id"] for x in s.a("GET","/api/applications?overdue=1",u="zon")[1]["items"]]; s.at("2026-12-15"); s.assertEqual(f(),[]); s.at("2026-12-16"); s.assertEqual(f(),[i])
    def test_edit(s):
        i=s.new(False); s.assertEqual(s.a("PUT","/api/applications/"+i,{**N,"floor_area":900,"status":"approved","permit":"P-1"},"amal")[1]["required"],["zoning","structural","fire"]); r=s.get(i); s.assertEqual((r["status"],r["permit"]),("draft",None)); s.a("POST",f"/api/applications/{i}/submit",{},"amal"); s.assertEqual(s.a("PUT","/api/applications/"+i,N,"amal")[0],409)
    def test_filters_year(s): s.new(); s.new(False,category="commercial"); f=lambda q:[x["id"] for x in s.a("GET","/api/applications?"+q,u="dir")[1]["items"]]; s.assertEqual((f("status=draft"),f("category=residential"),len(f(""))),(["BP-2026-0002"],["BP-2026-0001"],2)); s.at("2027-01-03"); s.assertEqual(s.new(),"BP-2027-0001")
    def test_audit_chain(s):
        i=s.new(title="Café 中"); s.dec(i,"zon"); s.dec(i,"zon"); s.a("POST","/api/applications",{},"amal"); L=s.a("GET","/api/audit",u="aud")[1]["items"]; s.assertEqual([e["seq"] for e in L],[1,2,3]); p="0"*64
        for e in L: s.assertEqual(e["prev_hash"],p); p=hashlib.sha256((p+json.dumps({k:e[k] for k in("seq","time","user","action","target")},sort_keys=True,separators=(",",":"))).encode()).hexdigest(); s.assertEqual(e["hash"],p)
        s.assertTrue(all(i in e["target"] for e in L)); s.at("2026-12-02"); s.assertEqual(len(s.a("GET","/api/audit",u="aud")[1]["items"]),3)
    def par(s,fs):
        o=[None]*len(fs); t=[threading.Thread(target=lambda i=i,f=f:o.__setitem__(i,f())) for i,f in enumerate(fs)]; [x.start() for x in t]; [x.join() for x in t]; return o
    def test_race_decisions(s): i=s.new(); o=s.par([lambda:s.dec(i,"zon")[0]]*20); s.assertEqual(sorted(o),[200]+[409]*19); s.assertEqual(len(s.get(i)["decisions"]),1)
    def test_race_permits(s):
        I=[s.new() for _ in range(8)]; s.par([lambda i=i,u=u:s.dec(i,u) for i in I for u in("zon","str")]); r=[s.get(i) for i in I]; s.assertEqual({x["status"] for x in r},{"approved"}); s.assertEqual(sorted(x["permit"] for x in r),[f"P-{n:06d}" for n in range(1,9)]); L=s.a("GET","/api/audit",u="aud")[1]["items"]; s.assertEqual([e["seq"] for e in L],list(range(1,33))); s.assertTrue(all(b["prev_hash"]==a["hash"] for a,b in zip(L,L[1:])))
    def test_race_create(s): o=s.par([lambda:s.a("POST","/api/applications",N,"amal")[1].get("id")]*20); s.assertEqual(sorted(map(str,o)),[f"BP-2026-{n:04d}" for n in range(1,21)])
    def test_page(s):
        i=s.new(title="<script>alert(1)</script>",site="A & B"); s.new(title="Secret mansion"); s.assertNotIn("alert(1)",s.a.raw("GET","/")[1]); s.dec(i,"zon"); s.dec(i,"str"); t=s.a.raw("GET","/")[1]; s.assertNotIn("<script>alert(1)",t); s.assertIn("P-000001",t); s.assertIn("viewport",t); s.assertNotIn("Secret mansion",t)
    def test_not_found(s): s.assertEqual([s.a("GET",p,u="dir")[0] for p in("/api/applications/BP-2026-9999","/api/nope")],[404,404]); s.assertEqual(s.dec("BP-2026-9999","zon")[0],404)
if __name__=="__main__": unittest.main()
