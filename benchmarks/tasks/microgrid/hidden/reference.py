"""True minimum by mixed-integer programming (needs scipy; used for grading only)."""
import numpy as np
from scipy.optimize import milp,LinearConstraint,Bounds
from scipy.sparse import lil_matrix
def best(s):
    L,S,b,g=s["load_kw"],s["solar_kw"],s["battery"],s["generator"]; n=len(L); N=9*n; ix=lambda k,t:k*n+t  # sol die chg dis uns soc on start chgmode
    c=np.zeros(N); c[n:2*n]=g["cost_per_kwh"]; c[4*n:5*n]=s["unserved_cost_per_kwh"]; c[6*n:7*n]=g["fixed_cost"]; c[7*n:8*n]=g["start_cost"]
    lo=np.zeros(N); hi=np.concatenate([S,[g["max_kw"]]*n,[b["max_charge_kw"]]*n,[b["max_discharge_kw"]]*n,L,[b["capacity_kwh"]]*n,[1]*(3*n)]).astype(float); lo[5*n:6*n]=b["soc_min_kwh"]; lo[6*n-1]=max(b["soc_min_kwh"],b["soc_end_min_kwh"])
    if lo[6*n-1]>hi[6*n-1]: return None
    A=lil_matrix((7*n,N)); l=np.full(7*n,-np.inf); u=np.zeros(7*n)
    for t in range(n):
        for k,v in((0,1),(1,1),(2,-1),(3,1),(4,1)): A[t,ix(k,t)]=v
        l[t]=u[t]=L[t]; r=n+t; A[r,ix(5,t)]=1; A[r,ix(2,t)]=-b["charge_eff"]; A[r,ix(3,t)]=1/b["discharge_eff"]
        if t: A[r,ix(5,t-1)]=-1
        l[r]=u[r]=0 if t else b["soc_start_kwh"]
        A[2*n+t,ix(1,t)]=1; A[2*n+t,ix(6,t)]=-g["max_kw"]; A[3*n+t,ix(1,t)]=-1; A[3*n+t,ix(6,t)]=g["min_kw"]
        A[4*n+t,ix(6,t)]=1; A[4*n+t,ix(7,t)]=-1
        if t: A[4*n+t,ix(6,t-1)]=-1
        A[5*n+t,ix(2,t)]=1; A[5*n+t,ix(8,t)]=-b["max_charge_kw"]; A[6*n+t,ix(3,t)]=1; A[6*n+t,ix(8,t)]=b["max_discharge_kw"]; u[6*n+t]=b["max_discharge_kw"]
    q=np.zeros(N); q[6*n:]=1; r=milp(c,constraints=LinearConstraint(A.tocsr(),l,u),bounds=Bounds(lo,hi),integrality=q,options=dict(mip_rel_gap=1e-4,time_limit=60))
    return None if r.x is None else (r.mip_dual_bound,r.fun)
