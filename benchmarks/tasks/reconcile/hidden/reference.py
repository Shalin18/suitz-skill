import csv,json,re,sys
from decimal import Decimal as D
def amt(t):
    t=re.sub(r"[\s\u00a0\u202f'\u2019]","",t or "")
    d,c=t.count("."),t.count(",")
    if d and c: dec="." if t.rfind(".")>t.rfind(",") else ","
    elif d+c==1: m="." if d else ","; dec=None if re.search(r"[.,]\d{3}$",t) else m
    else: dec=None
    if dec and t.count(dec)>1: return None
    t=t.replace("," if dec=="." else "." if dec else "\0","").replace(",","." if dec=="," else "") if dec else t.replace(".","").replace(",","")
    return D(t) if re.fullmatch(r"\d+(\.\d+)?|\.\d+",t) and D(t)>0 else None
def rows(p,need):
    f=open(p,encoding="utf-8-sig",newline=""); r=csv.reader(f); h=next(r); assert not set(need)-set(h); at=r.line_num+1
    for x in r:
        if x: yield at,dict(zip(h,x))
        at=r.line_num+1
def main(a,b):
    q=lambda v:str(v.quantize(D("0.01"))); inv={};rej=[];Z=D(0)
    for n,r in rows(a,["number","customer","currency","amount"]):
        m=re.fullmatch(r"INV-(\d+)",(r.get("number") or "").strip()); v=amt(r.get("amount")); k=int(m[1]) if m else None
        why="number" if k is None else "repeated number" if k in inv else "amount" if v is None else "currency" if not (r.get("currency") or "").strip() else None
        if why: rej.append(dict(file="invoices",line=n,reason=why))
        else: inv[k]=dict(r=r,cur=r["currency"].strip(),amt=v,paid=Z,fee=Z)
    P=[]
    for n,r in rows(b,["bank_ref","date","currency","amount","text"]):
        v=amt(r.get("amount")); why="amount" if v is None else "currency" if not (r.get("currency") or "").strip() else None
        if why: rej.append(dict(file="payments",line=n,reason=why))
        else: P.append((r["date"],n,r,v))
    T={};tot=lambda c:T.setdefault(c,dict.fromkeys(["invoiced","received","applied","fees","credit","unmatched","outstanding"],Z)); seen=set();dup=[];un=[];cr={}
    for d,n,r,v in sorted(P,key=lambda x:x[:2]):
        if r["bank_ref"] in seen: dup.append(r["bank_ref"]); continue
        seen.add(r["bank_ref"]); c=r["currency"].strip(); t=tot(c); t["received"]+=v
        ks=[k for k in dict.fromkeys(int(x) for x in re.findall(r"(?<![A-Za-z0-9])INV[ \-/#]?(\d+)",r.get("text") or "",re.I)) if k in inv and inv[k]["cur"]==c]
        if not ks: un.append(r["bank_ref"]); t["unmatched"]+=v; continue
        for k in ks: x=min(v,inv[k]["amt"]-inv[k]["paid"]); inv[k]["paid"]+=x; v-=x; t["applied"]+=x
        if v: key=(inv[ks[0]]["r"]["customer"],c); cr[key]=cr.get(key,Z)+v; t["credit"]+=v
    out=[]
    for i in inv.values():
        o=i["amt"]-i["paid"]
        if o and i["paid"] and o<=i["amt"]*D("0.005") and o<=25: i["fee"]=o; o=Z
        t=tot(i["cur"]); t["invoiced"]+=i["amt"]; t["fees"]+=i["fee"]; t["outstanding"]+=o
        out.append(dict(number=i["r"]["number"].strip(),customer=i["r"]["customer"],currency=i["cur"],amount=q(i["amt"]),paid=q(i["paid"]),fee_written_off=q(i["fee"]),outstanding=q(o),status="paid" if not o else "partial" if i["paid"] else "open"))
    return dict(invoices=out,credits=[dict(customer=a,currency=c,amount=q(v)) for (a,c),v in sorted(cr.items())],unmatched=un,duplicates=dup,rejected=rej,totals=[dict(currency=c,**{k:q(v) for k,v in T[c].items()}) for c in sorted(T)])
if __name__=="__main__": print(json.dumps(main(*sys.argv[1:3])))
