import json,os,subprocess,sys,tempfile,threading,time,unittest
sys.path.insert(0,os.environ["TARGET"])
from runner.queue import Queue
class C:
    t=1000.0
    def __call__(s): return s.t
class H(unittest.TestCase):
    def setUp(s): s.c=C(); s.p=tempfile.mkdtemp()+"/q.db"; s.q=Queue(s.p,clock=s.c)
    def test_flow(s):
        i=s.q.submit("a",{"x":[1]}); j=s.q.claim("w"); s.assertEqual((j["id"],j["kind"],j["payload"],j["attempt"]),(i,"a",{"x":[1]},1)); s.assertEqual(s.q.status(i)["state"],"running"); s.assertIsNone(s.q.claim("w")); s.assertTrue(s.q.complete(i,j["token"],{"ok":1})); z=s.q.status(i); s.assertEqual((z["state"],z["result"],z["attempts"],z["tokens"]),("done",{"ok":1},1,0)); s.assertFalse(s.q.complete(i,j["token"],2))
    def test_order(s):
        a=s.q.submit("a",1); b=s.q.submit("b",1,priority=5); c=s.q.submit("a",1,priority=5); s.assertEqual([s.q.claim("w")["id"] for _ in range(3)],[b,c,a])
    def test_kinds(s): s.q.submit("a",1); b=s.q.submit("b",1); s.assertEqual(s.q.claim("w",kinds=["b"])["id"],b); s.assertIsNone(s.q.claim("w",kinds=["b"]))
    def test_key(s): a=s.q.submit("a",1,key="k"); s.assertEqual(s.q.submit("b",2,key="k",priority=9),a); j=s.q.claim("w"); s.assertEqual((j["kind"],j["payload"]),("a",1)); s.assertIsNone(s.q.claim("w"))
    def test_backoff(s):
        i=s.q.submit("a",1); j=s.q.claim("w"); s.assertTrue(s.q.fail(i,j["token"],"e")); s.c.t+=1.9; s.assertIsNone(s.q.claim("w")); s.c.t+=.1; j=s.q.claim("w"); s.assertEqual(j["attempt"],2); s.q.fail(i,j["token"],"e"); s.c.t+=3.9; s.assertIsNone(s.q.claim("w")); s.c.t+=.1; j=s.q.claim("w"); s.q.fail(i,j["token"],"last"); z=s.q.status(i); s.assertEqual((z["state"],z["error"],z["attempts"]),("dead","last",3))
    def test_noretry(s): i=s.q.submit("a",1); j=s.q.claim("w"); s.q.fail(i,j["token"],"e",retry=False); s.assertEqual(s.q.status(i)["state"],"dead")
    def test_expiry(s):
        i=s.q.submit("a",1,max_attempts=2); j=s.q.claim("w",lease=10); s.c.t+=10; s.assertFalse(s.q.complete(i,j["token"],1)); z=s.q.status(i); s.assertEqual((z["state"],z["error"]),("queued","lease expired")); k=s.q.claim("v",lease=10); s.assertEqual(k["attempt"],2); s.assertNotEqual(k["token"],j["token"]); s.assertFalse(s.q.heartbeat(i,j["token"])); s.c.t+=10; s.assertEqual(s.q.status(i)["state"],"dead"); s.assertIsNone(s.q.claim("w"))
    def test_heartbeat(s): i=s.q.submit("a",1); j=s.q.claim("w",lease=10); s.c.t+=9; s.assertTrue(s.q.heartbeat(i,j["token"],lease=10)); s.c.t+=9; s.assertTrue(s.q.complete(i,j["token"],1))
    def test_budget(s):
        i=s.q.submit("a",1,budget=100); d=s.q.submit("a",1,depends_on=[i]); j=s.q.claim("w"); s.assertTrue(s.q.spend(i,j["token"],60)); s.q.fail(i,j["token"],"e"); s.c.t+=2; j=s.q.claim("w"); s.assertTrue(s.q.spend(i,j["token"],40)); s.assertFalse(s.q.spend(i,j["token"],1)); z=s.q.status(i); s.assertEqual((z["state"],z["tokens"],z["error"]),("dead",101,"budget exceeded")); s.assertEqual(s.q.status(d)["state"],"cancelled")
    def test_deps(s):
        a=s.q.submit("a",1); b=s.q.submit("b",1,depends_on=[a],priority=9); j=s.q.claim("w"); s.assertEqual(j["id"],a); s.assertIsNone(s.q.claim("w")); s.q.complete(a,j["token"],1); s.assertEqual(s.q.claim("w")["id"],b)
        with s.assertRaises(KeyError): s.q.submit("a",1,depends_on=["nope"])
    def test_cascade(s):
        a=s.q.submit("a",1); b=s.q.submit("a",1,depends_on=[a]); c=s.q.submit("a",1,depends_on=[b]); s.assertTrue(s.q.cancel(a)); s.assertEqual([s.q.status(x)["state"] for x in(a,b,c)],["cancelled"]*3); s.assertFalse(s.q.cancel(a)); d=s.q.submit("a",1,depends_on=[c]); s.assertEqual(s.q.status(d)["state"],"cancelled")
    def test_expiry_cascade(s): a=s.q.submit("a",1,max_attempts=1); b=s.q.submit("a",1,depends_on=[a]); s.q.claim("w",lease=5); s.c.t+=5; s.assertEqual(s.q.status(b)["state"],"cancelled")
    def test_cancel_running(s): i=s.q.submit("a",1); j=s.q.claim("w"); s.assertTrue(s.q.cancel(i)); s.assertFalse(s.q.complete(i,j["token"],1)); s.assertEqual(s.q.status(i)["state"],"cancelled")
    def test_unknown(s):
        with s.assertRaises(KeyError): s.q.status("nope")
    def test_persist(s): i=s.q.submit("a",{"k":1}); j=s.q.claim("w"); q=Queue(s.p,clock=s.c); s.assertTrue(q.complete(i,j["token"],[1])); s.assertEqual(s.q.status(i)["result"],[1])
    def test_threads(s):
        n=120; [s.q.submit("a",k) for k in range(n)]; got=[]; err=[]
        def w():
            try:
                q=Queue(s.p,clock=s.c)
                while (j:=q.claim("w")): got.append(j["id"]); q.complete(j["id"],j["token"],1)
            except Exception as e: err.append(repr(e))
        t=[threading.Thread(target=w) for _ in range(8)]; [x.start() for x in t]; [x.join(40) for x in t]; s.assertEqual(err,[]); s.assertEqual((len(got),len(set(got))),(n,n))
    def test_shared_object(s):
        n=60; [s.q.submit("a",k) for k in range(n)]; got=[]; err=[]
        def w():
            try:
                while (j:=s.q.claim("w")): got.append(j["id"])
            except Exception as e: err.append(repr(e))
        t=[threading.Thread(target=w) for _ in range(6)]; [x.start() for x in t]; [x.join(40) for x in t]; s.assertEqual((err,len(got),len(set(got))),([],n,n))
    def test_processes(s):
        n=60; [s.q.submit("a",k) for k in range(n)]
        code="import sys;sys.path.insert(0,sys.argv[1])\nfrom runner.queue import Queue\nq=Queue(sys.argv[2],clock=lambda:1000.0)\nwhile (j:=q.claim('w')): print(j['id'],flush=True)"
        ps=[subprocess.Popen([sys.executable,"-c",code,os.environ["TARGET"],s.p],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(4)]; o=[p.communicate(timeout=60) for p in ps]; g=" ".join(x[0] for x in o).split(); s.assertEqual([p.returncode for p in ps],[0]*4); s.assertEqual((len(g),len(set(g))),(n,n))
unittest.main()
