import json,os,random,subprocess,sys,tempfile,time,unittest
H=os.path.dirname(os.path.abspath(__file__)); W=os.environ["TARGET"]; sys.path.insert(0,H); import reference as R
IH="number,customer,currency,amount,due\n"; PH="bank_ref,date,currency,amount,text\n"
def go(i,p,bom=b"",raw=False):
    with tempfile.TemporaryDirectory() as d:
        a,b=d+"/i.csv",d+"/p.csv"; open(a,"wb").write(bom+i.encode()); open(b,"wb").write(bom+p.encode()); r=subprocess.run([sys.executable,"reconcile.py",a,b],cwd=W,capture_output=True,text=True,timeout=120)
        if raw: return r
        assert r.returncode==0,r.stderr[-300:]; return json.loads(r.stdout),R.main(a,b)
def I(*r): return IH+"".join(f'INV-{n},{c},{cur},"{a}",2026-01-01\n' for n,c,cur,a in r)
def P(*r): return PH+"".join(f'{b},{d},{c},"{a}","{t}"\n' for b,d,c,a,t in r)
class T(unittest.TestCase):
    maxDiff=2000
    def eq(s,i,p,**k):
        a,b=go(i,p,**k)
        for x in(a,b): x["rejected"]=[(r["file"],r["line"]) for r in x["rejected"]]
        for key in b: s.assertEqual(a[key],b[key],key)
        return b
    def test_example(s): d=H+"/../brief/"; s.eq(open(d+"invoices.example.csv").read(),open(d+"payments.example.csv").read())
    def test_amount_formats(s):
        f=["1.234,56","1,234.56","1.234","1,234","12.5","12,50","1 234,5","1\u00a0234.50","1'234.50","1.234.567","1,234,567.8","0.99",".50","1.234.567,89","1000","0,125"]; s.eq(I(*[(n+1,"C","EUR",a) for n,a in enumerate(f)]),PH)
    def test_bad_amounts(s): s.eq(I(*[(n+1,"C","EUR",a) for n,a in enumerate(["","abc","-5","0","0.00","12-","1.2.3,4,5","NaN","1e3","Infinity","5"])]),P(("a","2026-01-01","EUR","x","INV-1"),("b","2026-01-01","","5","INV-11"),("c","2026-01-01","EUR","5","INV-11")))
    def test_reference_forms(s): s.eq(I(("00042","A","EUR","70"),("421","B","EUR","50")),P(*[(f"t{n}","2026-01-01","EUR","10",t) for n,t in enumerate(["INV-00042","inv 42","INV#0042","Inv/42","INV42","xx INV-042.","INV-421","INV-4","42","INV  42"])]))
    def test_several_invoices(s): s.eq(I((1,"A","EUR","100"),(2,"B","EUR","200"),(3,"A","EUR","50")),P(("x","2026-01-02","EUR","320","INV-2, INV-1 and INV-2 INV-3"),("y","2026-01-03","EUR","90","INV-3/INV-1")))
    def test_date_order(s): s.eq(I((1,"A","EUR","100"),(2,"B","EUR","100")),P(("x","2026-02-01","EUR","150","INV-1"),("y","2026-01-01","EUR","60","INV-1 INV-2"),("x","2026-01-15","EUR","20","INV-2")))
    def test_other_currency(s): s.eq(I((1,"A","EUR","100"),(2,"A","USD","100")),P(("x","2026-01-01","USD","100","INV-1"),("y","2026-01-01","USD","130","INV-1 INV-2")))
    def test_fees(s): s.eq(I((1,"A","EUR","1000"),(2,"A","EUR","1000"),(3,"A","EUR","9000"),(4,"A","EUR","9000"),(5,"A","EUR","0.01"),(6,"A","EUR","5000")),P(("a","2026-01-01","EUR","995","INV-1"),("b","2026-01-01","EUR","994.99","INV-2"),("c","2026-01-01","EUR","8975","INV-3"),("d","2026-01-01","EUR","8974.99","INV-4"),("e","2026-01-01","EUR","4970","INV-6"),("f","2026-01-02","EUR","10","INV-6")))
    def test_overpay_twice(s): s.eq(I((1,"Zed","EUR","10"),(2,"Abe","USD","10")),P(("a","2026-01-01","EUR","15","INV-1"),("b","2026-01-02","EUR","5.05","INV-1"),("c","2026-01-02","USD","10.10","INV-2")))
    def test_repeated_invoice(s): s.eq(I(("7","A","EUR","10"),("007","B","EUR","20"),("8","A","EUR","5")),P(("a","2026-01-01","EUR","10","INV-7")))
    def test_multiline_and_bom(s): s.eq(IH+'INV-1,"Two\nLines, Ltd",EUR,10,x\nINV-2,Q,EUR,bad,x\nINV-3,"Say ""hi""",EUR,5,x\n',P(("a","2026-01-01","EUR","9","INV-3\nINV-1"),("b","2026-01-01","EUR","0","x")),bom=b"\xef\xbb\xbf")
    def test_column_order(s): s.eq("due,amount,currency,customer,number,extra\nx,\"5,5\",EUR,A,INV-1,zz\n","text,amount,currency,date,bank_ref\nINV1,5.5,EUR,2026-01-01,q\n")
    def test_exact_decimals(s): b=s.eq(I(*[(n,"A","EUR","0.10") for n in range(1,31)]),P(*[(f"t{n}","2026-01-01","EUR","0.10",f"INV-{n}") for n in range(1,31)])); s.assertEqual(b["totals"][0]["applied"],"3.00")
    def test_empty(s): s.eq(IH,PH)
    def test_random(s):
        r=random.Random(5); inv=[(n,r.choice("ABCD"),r.choice(["EUR","USD","KES"]),f"{r.uniform(1,5000):.2f}") for n in range(1,300)]; s.eq(I(*inv),P(*[(f"t{r.randint(1,500)}",f"2026-0{r.randint(1,9)}-1{r.randint(0,9)}",r.choice(["EUR","USD","KES"]),f"{r.uniform(1,6000):.2f}"," ".join(f"INV{r.choice(['-',' ','#',''])}{r.randint(1,320)}" for _ in range(r.randint(0,3)))) for _ in range(600)]))
    def test_large_files(s):
        i=I(*[(n,f"C{n%900}","EUR","100.00") for n in range(1,100001)]); p=P(*[(f"t{n}","2026-01-01","EUR","100.00",f"INV-{n}") for n in range(1,100001)]); t=time.time(); r=go(i,p,raw=True); s.assertEqual(r.returncode,0); s.assertLess(time.time()-t,60); s.assertEqual(json.loads(r.stdout)["totals"][0]["outstanding"],"0.00")
    def test_errors(s):
        r=go("number,customer,currency\nINV-1,A,EUR\n",PH,raw=True); s.assertEqual(r.returncode,2); s.assertIn("error",json.loads(r.stdout)); r=subprocess.run([sys.executable,"reconcile.py","/nope.csv","/nope2.csv"],cwd=W,capture_output=True,text=True); s.assertEqual(r.returncode,2); s.assertIn("error",json.loads(r.stdout)); s.assertNotIn("Traceback",r.stderr)
if __name__=="__main__": unittest.main()
