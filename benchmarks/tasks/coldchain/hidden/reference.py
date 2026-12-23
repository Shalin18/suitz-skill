import itertools,json,math,sys
def seg(T,q,env,tau,dt,s):
    n=max(8,int(dt/2)+1)*2; k,a=s["k_ref_per_min"],math.log(s["q10"])/10; h=dt/n
    f=lambda x:k*math.exp(a*(env+(T-env)*math.exp(-x/tau)-s["t_ref_c"]))
    I=h/3*(f(0)+f(dt)+4*sum(f(h*i) for i in range(1,n,2))+2*sum(f(h*i) for i in range(2,n,2))) if dt else 0
    return env+(T-env)*math.exp(-dt/tau),max(0.0,q-I)
def run(s,dep,order):
    t,T,q,p,out,tot=dep,s["cargo_start_c"],1.0,0,[],0
    for o in order:
        sh=s["shops"][o-1]; arr=t+s["travel_min"][p][o]
        if arr>sh["deadline_min"]: return None
        st=max(arr,sh["open_min"]); T,q=seg(T,q,s["setpoint_c"],s["tau_closed_min"],st-t,s); t=st; end=st+sh["service_min"]
        while t<end:
            nx=min(end,(math.floor(t/60)+1)*60); T,q=seg(T,q,s["ambient_c"][int(t//60)%24],s["tau_open_min"],nx-t,s); t=nx
        w=sh["demand_kg"]*(1-q) if q>=s["min_quality"] else sh["demand_kg"]; tot+=w; p=o
        out.append(dict(shop=o,arrive_min=arr,start_min=st,end_min=end,temp_c=T,quality=q,waste_kg=w))
    return tot,out
def solve(s):
    best=[None]; n=len(s["shops"])
    def step(t,T,q,p,o):
        sh=s["shops"][o-1]; arr=t+s["travel_min"][p][o]
        if arr>sh["deadline_min"]: return None
        st=max(arr,sh["open_min"]); T,q=seg(T,q,s["setpoint_c"],s["tau_closed_min"],st-t,s); t=st; end=st+sh["service_min"]
        while t<end:
            nx=min(end,(math.floor(t/60)+1)*60); T,q=seg(T,q,s["ambient_c"][int(t//60)%24],s["tau_open_min"],nx-t,s); t=nx
        return end,T,q,sh["demand_kg"]*(1-q) if q>=s["min_quality"] else sh["demand_kg"]
    def walk(d,order,t,T,q,tot):
        left=[o for o in range(1,n+1) if o not in order]
        # quality only falls, so everything still on board loses at least this much
        floor=tot+sum(s["shops"][o-1]["demand_kg"]*(1-q) for o in left)
        if best[0] and floor>=best[0][0]-1e-6: return
        if not left: best[0]=(tot,d,list(order)); return
        for o in left:
            r=step(t,T,q,order[-1] if order else 0,o)
            if r: walk(d,order+[o],r[0],r[1],r[2],tot+r[3])
    for d in sorted(s["departures_min"]): walk(d,[],d,s["cargo_start_c"],1.0,0)
    if not best[0]: return dict(feasible=False)
    tot,d,o=best[0]; return dict(feasible=True,departure_min=d,order=o,total_waste_kg=tot,stops=run(s,d,o)[1])
if __name__=="__main__": print(json.dumps(solve(json.load(open(sys.argv[1])))))
