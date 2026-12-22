import t,re,glob,math,random,shutil,multiprocessing as mp
P=['R1','R2','R3','C3','M1','M2','M3','Mb']
LO=[.3,.3,.1,.1,.3,.3,.2,.2]
HI=[2.,4.,4.,5.,4.,4.,4.,3.]
MODE={'A':(1.06,1.25),'B':(2.5,1.5)}
def sw(k):
    def f(l):
        return re.sub(r'\b(w|as|ad|ps|pd)=(\([^)]*\)|\S+)',lambda m:'%s=%s'%(m.group(1),('(%.6g)' if m.group(1)=='w' else '%.6g')%(t.num(m.group(2))*k)),l)
    return f
def sv(key,k):
    def f(l):
        return re.sub(r'\b'+key+r'=(\S+)',lambda m:'%s=%.6g'%(key,t.num(m.group(1))*k),l)
    return f
def mk(x):
    s={}
    for n,k in zip(P,x):
        s[n]=sv('r',k) if n[0]=='R' else sv('c',k) if n[0]=='C' else sw(k)
    return s
def step(tag,c,sub,**k):
    raw=t.run(tag,t.deck(c,['tr tran stop=40n strobeperiod=10p maxstep=10p'],iin='type=pwl wave=[0 0 1n 0 1.02n 20u]',extra=['save out'],sub=sub,**k))
    D=t.psf(glob.glob(raw+'/tr.tran*')[0])[0];x=D['time'];y=D['out']
    y0=[v for u,v in zip(x,y) if 0.5e-9<u<1e-9][-1];b=[v for u,v in zip(x,y) if u>35e-9]
    yf=sum(b)/len(b)
    return 100*(max(y)-yf)/((yf-y0) or 1e-9),1e3*(max(b)-min(b))
def full(c,x,**k):
    w=mp.current_process().name
    s=mk(x)
    m=t.meas('o_'+w,c,sub=s,**k)
    raw=t.run('p_'+w,t.deck(c,t.DC+['op info what=oppoint where=rawfile'],sub=s,extra=['save Vdd:p'],**k))
    D,ty,kd=t.psf(raw+'/op.info')
    bad=0
    for n in ('M1','M2','M3','Mb'):
        o=dict(zip(ty.get(kd.get(n,''),[]),D[n][0]))
        if int(o.get('region',-1))!=2:bad+=1
    i=t.psf(raw+'/dcOp.dc')[0]
    return dict(g=m['g'],f3=m['f3']/1e9,pk=m['pk'],n25=m['i25'],avg=m['avg'],irms=m['irms'],p=abs(i['Vdd:p'][0])*1000*k.get('V',1.0),bad=bad)
def cost(r,mode):
    fm,pm=MODE[mode]
    return (r['n25']/500.0+10*max(0,(fm-r['f3'])/fm)+max(0,67.7-r['g'])+max(0,r['pk']-1.0)+10*max(0,(r['p']-pm)/pm)+r['bad'])
def ev(a):
    c,x,mode,par=a
    try:
        r=full(c,x);j=cost(r,mode)
        if j<par:
            r['os'],r['tail']=step('s_'+mp.current_process().name,c,mk(x))
            if r['os']>15 or r['tail']>1:j+=10
        return j,r
    except Exception:
        return 1e9,None
def fm(r):
    return 'g=%(g).2f f3=%(f3).3f pk=%(pk).2f n25=%(n25).0f avg=%(avg).2f irms=%(irms).0f P=%(p).3f bad=%(bad)d' % r
def clip(x):
    return [min(HI[i],max(LO[i],x[i])) for i in range(len(x))]
def de(pool,c,mode,seed,NP=24,G=40):
    R=random.Random(seed);n=len(P)
    X=[[1.0]*n]+[[math.exp(R.uniform(math.log(LO[i]),math.log(HI[i]))) for i in range(n)] for j in range(NP-1)]
    E=pool.map(ev,[(c,x,mode,1e18) for x in X],1)
    J=[e[0] for e in E];M=[e[1] for e in E]
    for g in range(G):
        T=[]
        for i in range(NP):
            a,b,d=R.sample([k for k in range(NP) if k!=i],3);jr=R.randrange(n)
            T.append(clip([X[a][k]*(X[b][k]/X[d][k])**0.6 if (R.random()<0.8 or k==jr) else X[i][k] for k in range(n)]))
        E=pool.map(ev,[(c,T[i],mode,J[i]) for i in range(NP)],1)
        for i in range(NP):
            if E[i][0]<J[i]:X[i],J[i],M[i]=T[i],E[i][0],E[i][1]
    i=J.index(min(J))
    return J[i],X[i],M[i]
def stab(a):
    p,T,V,vc,tag=a
    o,tl=step('st_'+mp.current_process().name,'prop',{},cor=p,T=T,V=V,vc=vc)
    return '%s,%s,%d,%.1f,%.2f,%.1f,%.3f'%(tag,p,T,V,vc,o,tl)
def pv(a):
    c,x,p,T,V=a
    try:
        r=full(c,x,cor=p,T=T,V=V)
        r['os'],r['tail']=step('s_'+mp.current_process().name,c,mk(x),cor=p,T=T,V=V)
        return r
    except Exception:
        return None
def out(s):
    f.write(s+'\n');f.flush()
if __name__=='__main__':
    pool=mp.Pool(4)
    jobs=[]
    for l in open(t.W+'/pvt.txt').read().split('\n')[1:]:
        if not l.strip():continue
        q=l.split('|');p,T,V=q[0].split();vc=float(q[2].split()[0])
        jobs.append((p,int(T),float(V),0.1,'fixed'));jobs.append((p,int(T),float(V),vc,'trim'))
    open(t.W+'/stab.csv','w').write('tag,corner,T,V,vc,overshoot,tail_mVpp\n'+'\n'.join(pool.map(stab,jobs,1))+'\n')
    f=open(t.W+'/opt.txt','w')
    for c in ('base','prop'):
        r=full(c,[1.0]*8);r['os'],r['tail']=step('s_cur',c,mk([1.0]*8))
        out('CUR %s %s os=%.1f tail=%.3f'%(c,fm(r),r['os'],r['tail']))
    best={}
    for mode in ('A','B'):
        for seed in (1,2):
            for c in ('base','prop'):
                J,x,r=de(pool,c,mode,seed)
                r['os'],r['tail']=step('s_fin',c,mk(x))
                out('RUN %s %s %d J=%.3f %s os=%.1f tail=%.3f x=%s'%(c,mode,seed,J,fm(r),r['os'],r['tail'],','.join(['%.3f'%v for v in x])))
                if (c,mode) not in best or J<best[(c,mode)][0]:best[(c,mode)]=(J,x)
    for key in sorted(best):
        c,mode=key;x=best[key][1]
        for l in t.C[c][0]:
            n=l.split()[0]
            if n in P:
                s=mk(x)[n](l)
                out('SIZE %s %s %s %s'%(c,mode,n,' '.join(re.findall(r'\b(?:r|c|w|l|m)=\S+',s))))
        V_=pool.map(pv,[(c,x,p,T,V) for p in ('NN','SS','FF') for T in (-40,35,125) for V in (0.9,1.0,1.1)],1)
        ok=[r for r in V_ if r]
        out('PVT %s %s n=%d '%(c,mode,len(ok))+' '.join(['%s=%.3f..%.3f'%(k,min([r[k] for r in ok]),max([r[k] for r in ok])) for k in ('g','f3','pk','n25','p','os','tail','bad')]))
    shutil.copy(t.W+'/opt.txt',t.OUT);shutil.copy(t.W+'/stab.csv',t.OUT)
    print('OPT DONE')
