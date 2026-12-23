# Post-layout netlist: geometry-based R and C estimate from the gpdk090 process stack (procfile, p2lvsfile, RCXspiceINIT)
import math,collections
from shapely.geometry import box
from shapely.ops import unary_union
s=open('gen_layout.py').read()
TAP=[];CUR=['','']
def K(a,b): CUR[:]=[a,b]
for a,b in [("drop(gt,gb,x-1.2);drop(d,db,xr+1.2)","K(nm,'G');drop(gt,gb,x-1.2);K(nm,'D');drop(d,db,xr+1.2)"),
 ("if q-.3>c(1): drop(d,db,q)","if q-.3>c(1): K(nm,'D');drop(d,db,q)"),("else: drop(s,sb,q)","else: K(nm,'S');drop(s,sb,q)"),
 ("    drop(p,r('Metal1',p","    K(nm,'P');drop(p,r('Metal1',p"),("    drop(m,r('Metal1',m","    K(nm,'M');drop(m,r('Metal1',m"),
 ("def drop(n,m,xc,w=.6):\n","def drop(n,m,xc,w=.6):\n    TAP.append((CUR[0],CUR[1],n,xc,m))\n"),("tb(A,-2.2,C,-1.8)","K('ring','B');tb(A,-2.2,C,-1.8)")]:
    assert s.count(a)==1,a; s=s.replace(a,b)
exec(s)
E0=8.854e-3 # fF/um
# height above substrate, thickness, series dielectric (um/eps)
LY={'Metal1':(.8,.3,.8/3.9),'Metal2':(1.4,.36,.8/3.9+.6/2.9),'Metal3':(2.06,.36,.8/3.9+1.26/2.9)}
sh=collections.defaultdict(list)
W10={round(10.98-.4,3),round(10.98+.6,3),round(10.73-.4,3),round(10.73+.6,3)}
for l,n,a,b,c_,d in R:
    if l in LY and round(c_-a,3) not in W10: sh[(l,n)].append(box(a,b,c_,d))
U={k:unary_union(v) for k,v in sh.items()}
nets=['in','x','out','s3','vc','vbf','vbn','vdd','gnd'];CC=collections.defaultdict(float)
def add(a,b,v):
    if a!=b: CC[tuple(sorted((a,b)))]+=v
for (l,n),p in U.items():
    h,t,ser=LY[l]; 
    below=[q for (l2,n2),q in U.items() if l2<l and n2!=n]
    free=p.difference(unary_union(below)) if below else p
    add(n,'gnd',E0*free.area/ser)
    # Sakurai fringe term 1.40*(t/h)^0.222 per edge
    add(n,'gnd',E0*(h/ser)*1.40*(t/h)**.222*p.length*(free.area/p.area))
    for (l2,n2),q in U.items():
        if n2==n: continue
        if l2<l:
            g_=.3 if (l,l2)!=('Metal3','Metal1') else .96
            o=p.intersection(q)
            if l=='Metal3' and l2=='Metal1':
                m=[z for (l3,_),z in U.items() if l3=='Metal2']; o=o.difference(unary_union(m))
            add(n,n2,E0*2.9*(o.area/g_+1.0*o.length*.5))
        if l2==l and n2>n:
            for sp,wt in ((.3,1),(.6,.5),(1.2,.25)):   # lateral coupling, by distance band
                e=p.buffer(sp,cap_style=3,join_style=2).intersection(q.boundary).length
                CC[('lat',sp)]+=0; add(n,n2,E0*3.2*t/sp*e*wt)
CC={k:v for k,v in CC.items() if k[0]!='lat' and v>.02}
# ---- resistances
RS={'Metal1':.08,'Metal2':.06,'Metal3':.06};wid=dict(N)
info={'Mdn':(1.,.2,1),'Mb':(1.08,.2,8),'M1':(1.975,.1,5),'M2':(1.98,.1,14),'M3':(1.65,.1,4),'Mr3':(2.065,.1,8)}
G_=collections.defaultdict(list)
for d,t,n,xc,m in TAP:
    lo=T[n][0]; L=max(lo-m[3],m[1]-T[n][1],0)+.4
    nv=2 if (m[3]-m[1])<.55 else 2; nv2=2*(5 if wid[n]>1 else 1)
    G_[(d,t,n)].append((xc,1.4/nv+.06*L/.6+1.4/nv2))
term={};pts=collections.defaultdict(list)
for (d,t,n),v in G_.items():
    g_=sum(1/q for _,q in v); x_=sum(a/q for a,q in v)/g_; res_=1/g_
    if d in info:
        fw,l,nf=info[d]; wd=nf*(l+.32)
        if t=='G': res_+=10/max(1,int((wd+1.6)/.28))+10*((.8+fw/3)/l)/nf
        else:
            k=len(v); nn=(nf//2+1) if t=='S' else (nf+1)//2
            res_+=.08*(wd/.4)/(3 if k==1 else 12)+.08*fw/.12/3/nn+15/max(1,int(fw/.28))/nn
    term[(d,t)]=(n,res_); pts[n].append((x_,d+'_'+t))
PX=dict((a[0],a[1] if a[0]!='out' else a[3]) for a in PIN)
o=['// post-layout netlist, estimated parasitics']; pin=lambda n:'0' if n=='gnd' else n
extra={'s3':[(c+20,'C3_P')],'gnd':[(G+1,'C3_M'),(G+1,'CB_M')],'vbf':[(-4,'Cf_P')],'vbn':[(-1.6,'Cbn_P')]}
for n,e in extra.items(): pts[n]+=e
RP=[];nodes=collections.defaultdict(list);at={}
for n in nets:
    P_=sorted(pts[n]); w=wid[n]
    if n in PX:
        ch=[(PX[n],None)]+P_ if n!='out' else P_[::-1]
        if n=='out': ch=[(PX[n],None)]+ch
    else: ch=P_
    prev=None
    for i,(x_,nm) in enumerate(ch):
        if nm is None: nd=pin(n)
        else: nd='%s_%d'%(n,i) if (prev is not None) else n
        if prev is not None: RP.append((prev[1],nd,max(.06*abs(x_-prev[0])/w,1e-3)))
        if nm: at[nm]=nd
        nodes[n].append(nd); prev=(x_,nd)
def con(d,t):   # device node behind its terminal resistance
    n,rr=term[(d,t)]; nd='%s_%s'%(d,t.lower()); RP.append((at[d+'_'+t],nd,rr)); return nd
for d,(fw,l,nf) in info.items():
    nS=nf//2+1;nD=(nf+1)//2; ends_S=2 if nf%2==0 else 1; ends_D=2-ends_S
    aS=((nS-ends_S)*.32+ends_S*.28)*fw;aD=((nD-ends_D)*.32+ends_D*.28)*fw
    pS=(nS-ends_S)*2*(.32+fw)+ends_S*2*(.28+fw);pD=(nD-ends_D)*2*(.32+fw)+ends_D*2*(.28+fw)
    o.append('%s (%s %s %s 0) gpdk090_nmos1v w=%gu l=%gu as=%.4gp ad=%.4gp ps=%.4gu pd=%.4gu m=%d simM=%d'%(d,con(d,'D'),con(d,'G'),con(d,'S'),fw,l,aS/nf,aD/nf,pS/nf,pD/nf,nf,nf))
dv=list(o[1:])
for d,mod,w,l in [('R1','resnsppoly',.8,5.035),('R2','resnsnpoly',1.5,4.545),('R3','resnsnpoly',2,8.5),('Rf','resnsppoly',1.5,375)]:
    o.append('%s (%s %s 0) gpdk090_%s w=%gu l=%gu'%(d,con(d,'P'),con(d,'M'),mod,w,l))
def cap(d,p,m,w,k): return '%s (%s %s) gpdk090_mimcap area=%.5gp perim=%.5gu m=%d'%(d,p,m,w*w,4*w,k)
o+=[cap('Cf',at['Cf_P'],at['CB_M'],10.98,80),cap('Cbn',at['Cbn_P'],at['CB_M'],10.98,16),cap('C3',at['C3_P'],at['C3_M'],10.73,2)]
for i,(a,b,v) in enumerate(RP): o.append('Rp%d (%s %s) resistor r=%.4g'%(i,a,b,v))
k=0
for (a,b),v in sorted(CC.items()):
    if {a,b}=={'vdd','gnd'}: continue
    A_=nodes[a];B_=nodes[b]
    if b=='gnd' or a=='gnd':
        q=A_ if b=='gnd' else B_
        for nd in q: o.append('Cp%d (%s 0) capacitor c=%.4gf'%(k,nd,v/len(q)));k+=1
    else: o.append('Cp%d (%s %s) capacitor c=%.4gf'%(k,A_[len(A_)//2],B_[len(B_)//2],v));k+=1
o+=['Cpd (in 0) capacitor c=450f','CL (out 0) capacitor c=50f','Ibn (vdd vbn) isource dc=20u type=dc','Vdd (vdd 0) vsource dc=1 type=dc','Vc (vc 0) vsource dc=100m type=dc']
open('post.scs','w').write('\n'.join(o)+'\n')
# device-only netlist (PDK devices, fingered, no wiring parasitics)
D=dict((d,t) for d,t in [])
NT={'M1':'out x in','M2':'x in 0','M3':'x out s3','Mb':'in vbf 0','Mdn':'vbn vbn 0','Mr3':'s3 vc 0','R1':'out vdd','R2':'x vdd','R3':'s3 0','Rf':'vbn vbf','Cf':'vbf 0','Cbn':'vbn 0','C3':'s3 0'}
q=[]
for l in o[1:]:
    d=l.split()[0]
    if d in NT:
        tail=l[l.index(')')+1:]; q.append('%s (%s%s)%s'%(d,NT[d],'' if d[0]=='C' else ' 0',tail))
    elif d[:2] not in('Rp','Cp') or d=='Cpd': q.append(l)
open('dev.scs','w').write('\n'.join(q)+'\n')
with open('parasitic_C.csv','w') as f:
    f.write('net_a,net_b,C_fF\n'); [f.write('%s,%s,%.3f\n'%(a,b,v)) for (a,b),v in sorted(CC.items())]
with open('parasitic_R.csv','w') as f:
    f.write('node_a,node_b,R_ohm\n'); [f.write('%s,%s,%.4g\n'%z) for z in RP]
for n in ['in','x','out','s3']: print(n,'total C %.1f fF'%sum(v for k_,v in CC.items() if n in k_),{('/'.join(k_)):round(v,1) for k_,v in CC.items() if n in k_ and v>1})
print({k_:round(v[1],2) for k_,v in term.items()}); print(len(o),'lines')
