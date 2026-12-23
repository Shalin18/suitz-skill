import copy,json,math,os,random,subprocess,sys,tempfile,time,unittest
H=os.path.dirname(os.path.abspath(__file__)); W=os.environ["TARGET"]; sys.path.insert(0,H); import reference as R
BASE=json.load(open(H+"/../brief/site.example.json")); PY=os.environ.get("PLAIN_PYTHON","python3")
def raw(text):
    with tempfile.TemporaryDirectory() as d: open(d+"/s.json","w").write(text); t=time.time(); r=subprocess.run([PY,"microgrid.py",d+"/s.json"],cwd=W,capture_output=True,text=True,timeout=150); r.t=time.time()-t; return r
def mk(b={},g={},**k): s=copy.deepcopy(BASE); s.update(k); s["battery"].update(b); s["generator"].update(g); return s
def rnd(seed,n):
    r=random.Random(seed); sun=[max(0,math.sin((h%24-6)/12*math.pi))*r.uniform(20,60) for h in range(n)]
    return mk(b=dict(capacity_kwh=r.uniform(40,150),charge_eff=r.uniform(.8,1),discharge_eff=r.uniform(.8,1)),g=dict(min_kw=r.uniform(3,14),start_cost=r.uniform(0,15)),load_kw=[round(r.uniform(5,40),2) for _ in range(n)],solar_kw=[round(x,2) for x in sun])
class T(unittest.TestCase):
    def ok(s,x,tol=.01):
        r=raw(json.dumps(x)); s.assertEqual(r.returncode,0,r.stderr[-300:]); a=json.loads(r.stdout); s.assertTrue(a["feasible"]); s.assertLess(r.t,120); b,g=x["battery"],x["generator"]; soc=b["soc_start_kwh"]; was=False; cost=0; e=1e-6+1e-9
        s.assertEqual(len(a["hours"]),len(x["load_kw"]))
        for L,S,h in zip(x["load_kw"],x["solar_kw"],a["hours"]):
            s.assertAlmostEqual(h["solar_used"]+h["diesel"]+h["discharge"]-h["charge"]+h["unserved"],L,delta=e)
            for v,hi in((h["solar_used"],S),(h["charge"],b["max_charge_kw"]),(h["discharge"],b["max_discharge_kw"]),(h["unserved"],L)): s.assertTrue(-e<=v<=hi+e)
            s.assertLessEqual(min(h["charge"],h["discharge"]),e); soc+=h["charge"]*b["charge_eff"]-h["discharge"]/b["discharge_eff"]; s.assertAlmostEqual(soc,h["soc"],delta=1e-5); s.assertTrue(b["soc_min_kwh"]-1e-5<=soc<=b["capacity_kwh"]+1e-5)
            if h["on"]: s.assertTrue(g["min_kw"]-e<=h["diesel"]<=g["max_kw"]+e); cost+=g["fixed_cost"]+g["cost_per_kwh"]*h["diesel"]+(0 if was else g["start_cost"])
            else: s.assertAlmostEqual(h["diesel"],0,delta=e)
            was=h["on"]; cost+=h["unserved"]*x["unserved_cost_per_kwh"]
        s.assertGreaterEqual(soc,b["soc_end_min_kwh"]-1e-5); s.assertAlmostEqual(cost,a["total_cost"],delta=.001*cost+1e-4); o=R.best(x); s.assertLessEqual(cost,o[1]*(1+tol)+1e-4,f"optimum {o}")
    def test_example(s): s.ok(mk())
    def test_random_24(s):
        for i in range(3):
            with s.subTest(i): s.ok(rnd(i,24))
    def test_random_48(s): s.ok(rnd(7,48))
    def test_72_hours(s): s.ok(rnd(9,72))
    def test_no_solar(s): s.ok(mk(solar_kw=[0]*24))
    def test_high_start_cost(s): s.ok(mk(g=dict(start_cost=60)))
    def test_large_minimum(s): s.ok(mk(g=dict(min_kw=26)))
    def test_overload(s): s.ok(mk(load_kw=[70]*24))
    def test_cheap_unserved(s): s.ok(mk(unserved_cost_per_kwh=.05))
    def test_no_battery(s): s.ok(mk(b=dict(capacity_kwh=0,soc_min_kwh=0,soc_start_kwh=0,soc_end_min_kwh=0)))
    def test_tiny_battery(s): s.ok(mk(b=dict(capacity_kwh=1.7,soc_min_kwh=.3,soc_start_kwh=.5,soc_end_min_kwh=.5)))
    def test_huge_battery(s): s.ok(mk(b=dict(capacity_kwh=5000,soc_start_kwh=40)))
    def test_must_charge(s): s.ok(mk(b=dict(soc_start_kwh=16,soc_end_min_kwh=80)))
    def test_one_hour(s): s.ok(mk(load_kw=[10],solar_kw=[3]))
    def test_infeasible(s): r=raw(json.dumps(mk(b=dict(soc_end_min_kwh=81)))); s.assertEqual(json.loads(r.stdout),{"feasible":False}); r=raw(json.dumps(mk(b=dict(soc_start_kwh=16,soc_end_min_kwh=70),load_kw=[1],solar_kw=[50]))); s.assertEqual(json.loads(r.stdout),{"feasible":False})
    def test_invalid(s):
        bad=[json.dumps(x) for x in(mk(load_kw=[]),mk(load_kw=[1]),mk(load_kw="x"),mk(b=dict(charge_eff=0)),mk(b=dict(discharge_eff=1.2)),mk(b=dict(soc_start_kwh=5)),mk(b=dict(soc_start_kwh=90)),mk(g=dict(min_kw=40)),mk(g=dict(fixed_cost=-1)),mk(unserved_cost_per_kwh=float("nan")),mk(battery=None) if 0 else {"load_kw":[1]})]+["","[]"]; x=mk(); del x["generator"]["start_cost"]; bad.append(json.dumps(x)); x=mk(); x["solar_kw"][3]=-1; bad.append(json.dumps(x)); x=mk(); x["load_kw"][2]=None; bad.append(json.dumps(x))
        for t in bad:
            with s.subTest(t[-60:]): r=raw(t); s.assertEqual(r.returncode,2); s.assertIn("error",json.loads(r.stdout)); s.assertNotIn("Traceback",r.stderr)
if __name__=="__main__": unittest.main()
