import copy,json,math,os,random,subprocess,sys,tempfile,time,unittest
H=os.path.dirname(os.path.abspath(__file__)); W=os.environ["TARGET"]; sys.path.insert(0,H); import reference as R
BASE=json.load(open(H+"/../brief/scenario.example.json"))
def raw(text,timeout=70):
    with tempfile.TemporaryDirectory() as d:
        p=d+"/s.json"; open(p,"w").write(text); return subprocess.run([sys.executable,"coldchain.py",p],cwd=W,capture_output=True,text=True,timeout=timeout)
def go(s):
    r=raw(json.dumps(s)); assert r.returncode==0,r.stderr[-300:]; return json.loads(r.stdout)
def mk(**k): s=copy.deepcopy(BASE); s.update(k); return s
def rnd(seed,n,deps=3):
    r=random.Random(seed); s=mk(); s["travel_min"]=[[0 if i==j else r.randint(10,70) for j in range(n+1)] for i in range(n+1)]
    s["shops"]=[dict(demand_kg=r.randint(50,900),service_min=r.randint(5,45),open_min=r.choice([0,300,480]),deadline_min=r.randint(700,1500)) for _ in range(n)]; s["departures_min"]=sorted(r.sample(range(240,700,20),deps)); s["min_quality"]=r.choice([0,.7,.9]); return s
class T(unittest.TestCase):
    def same(s,x):
        a,b=go(x),R.solve(x); s.assertEqual(a["feasible"],b["feasible"])
        if b["feasible"]:
            s.assertEqual((a["departure_min"],a["order"]),(b["departure_min"],b["order"])); s.assertAlmostEqual(a["total_waste_kg"],b["total_waste_kg"],delta=.001*b["total_waste_kg"]+1e-6)
            for p,q in zip(a["stops"],b["stops"]):
                for k in q: s.assertAlmostEqual(p[k],q[k],delta=.001*abs(q[k])+1e-6,msg=k)
    def test_example(s): s.same(mk())
    def test_random_small(s):
        for i in range(4):
            with s.subTest(i): s.same(rnd(i,4))
    def test_random_medium(s): s.same(rnd(11,6))
    def test_full_size_in_time(s): t=time.time(); s.same(rnd(21,8,6)); s.assertLess(time.time()-t,150)
    def test_long_leg(s): x=mk(departures_min=[0]); x["travel_min"][0]=[0,600,600,600]; x["tau_closed_min"]=30; x["cargo_start_c"]=25; s.same(x)
    def test_tiny_tau(s): s.same(mk(tau_open_min=.5))
    def test_service_crosses_hours(s): x=mk(); x["shops"][0]["service_min"]=150; s.same(x)
    def test_past_midnight(s): x=mk(departures_min=[1380]); [h.update(deadline_min=2000) for h in x["shops"]]; s.same(x)
    def test_fractional_minutes(s): x=mk(departures_min=[359.5]); x["shops"][0]["service_min"]=20.25; s.same(x)
    def test_deadline_exact(s): x=mk(departures_min=[400],travel_min=[[0,30],[30,0]]); x["shops"]=[dict(demand_kg=1,service_min=5,open_min=0,deadline_min=430)]; s.same(x); x["shops"][0]["deadline_min"]=429; s.assertEqual(go(x),{"feasible":False})
    def test_opening_wait(s): x=mk(departures_min=[100],travel_min=[[0,30],[30,0]]); x["shops"]=[dict(demand_kg=9,service_min=5,open_min=400,deadline_min=430)]; s.same(x)
    def test_quality_floor(s): s.same(mk(k_ref_per_min=.02,min_quality=0))
    def test_below_min_quality(s): s.same(mk(min_quality=.999))
    def test_tie_break(s): x=mk(k_ref_per_min=0,departures_min=[540,300,420]); a=go(x); s.assertEqual((a["departure_min"],a["order"]),(300,R.solve(x)["order"])); s.assertEqual(a["total_waste_kg"],0)
    def test_no_shops(s): a=go(mk(shops=[],travel_min=[[0]])); s.assertEqual((a["feasible"],a["order"]),(True,[]))
    def test_invalid(s):
        bad=[]; 
        for k,v in(("tau_open_min",0),("tau_closed_min",-1),("ambient_c",[1]*23),("cargo_start_c","4"),("travel_min",[[0]]),("departures_min",[]),("q10",0),("ambient_c",None)): bad.append(json.dumps(mk(**{k:v})))
        x=mk(); del x["q10"]; bad.append(json.dumps(x)); x=mk(); x["shops"][0]["demand_kg"]=-1; bad.append(json.dumps(x)); x=mk(); x["travel_min"][1][2]=-5; bad.append(json.dumps(x))
        bad+=[json.dumps(mk(cargo_start_c=float("nan"))),json.dumps(mk(k_ref_per_min=float("inf"))),"{","[]"]
        for t in bad:
            with s.subTest(t[:60]): r=raw(t); s.assertEqual(r.returncode,2); s.assertIn("error",json.loads(r.stdout)); s.assertNotIn("Traceback",r.stderr)
if __name__=="__main__": unittest.main()
