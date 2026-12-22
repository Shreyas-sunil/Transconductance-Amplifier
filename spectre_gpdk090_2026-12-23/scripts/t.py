import os,sys,re,glob,math,subprocess,shutil,multiprocessing as mp
H=os.environ['HOME'];W='/dev/shm/nt';OUT=H+'/nt_results'
MOD=H+'/cadence/gpdk090_v4.6/models/spectre/gpdk090.scs'
NL={'prop':H+'/simulation/TIA_NOISELESS_231226/spectre/schematic/netlist/netlist',
    'base':H+'/tia_sim/ade/base_nom/spectre/schematic/netlist/netlist'}
def load(p):
    t=re.sub(r'\\\s*\n',' ',open(p).read());dev=[];vdd='vdd'
    for l in t.split('\n'):
        l=l.strip()
        if not l or l.startswith('//'):continue
        n=l.split()[0]
        if n=='Vdd':vdd=re.search(r'\(\s*(\S+)',l).group(1)
        if n in('Vdd','Vc','Iin') or n in('simulator','global','include','parameters'):continue
        dev.append(l)
    return dev,vdd
C=dict((k,load(v)) for k,v in NL.items() if os.path.exists(v))
def deck(c,an,cor='NN',T=35,V=1.0,vc=0.1,iin='dc=0 mag=1',vm=0,extra=(),rs=1.0,cs=1.0,sub={}):
    dev,vdd=C[c];L=['// t','simulator lang=spectre','global 0','include "%s" section=%s'%(MOD,cor),'o options temp=%g tnom=27'%T]
    for l in dev:
        n=l.split()[0]
        l=re.sub(r'(resistor\s+r=)(\S+)',lambda m:m.group(1)+'%.6g'%(num(m.group(2))*rs),l)
        if n!='Cpd' and n!='CL':l=re.sub(r'(capacitor\s+c=)(\S+)',lambda m:m.group(1)+'%.6g'%(num(m.group(2))*cs),l)
        if n in sub:
            if sub[n] is None:continue
            l=sub[n](l)
        L.append(l)
    L.append('Vdd (%s 0) vsource dc=%g mag=%g'%(vdd,V,vm))
    if c=='prop':L.append('Vc (vc 0) vsource dc=%g'%vc)
    L.append('Iin (0 in) isource '+iin)
    return '\n'.join(L+list(extra)+an)+'\n'
def num(s):
    s=s.strip('()');m={'f':1e-15,'p':1e-12,'n':1e-9,'u':1e-6,'m':1e-3,'k':1e3,'K':1e3,'M':1e6,'G':1e9}
    if s[-1] in m:return float(s[:-1])*m[s[-1]]
    return float(s)
def run(tag,txt):
    d=W+'/r/'+tag;shutil.rmtree(d,True);os.makedirs(d)
    open(d+'/in.scs','w').write(txt)
    rc=subprocess.call('cd %s && spectre in.scs -format psfascii -raw raw =log log >/dev/null 2>&1'%d,shell=True)
    if rc:sys.stderr.write('FAIL %s %s\n'%(tag,open(d+'/log').read()[-600:]))
    return d+'/raw'
TOK=re.compile(r'"[^"]*"|\(|\)|[^\s()"]+')
def psf(f):
    t=open(f).read();hd,_,v=t.partition('\nVALUE\n');ty={}
    tt=hd.partition('\nTYPE\n')[2].split('STRUCT(')
    for i in range(1,len(tt)):
        nm=re.findall(r'"([^"]+)"',tt[i-1])
        mem=re.findall(r'"([^"]+)"\s+(?:FLOAT|INT|STRING)',tt[i])
        head=re.findall(r'"([^"]+)"\s*$',tt[i-1])
        if head:ty[head[0]]=mem
    tk=TOK.findall(v);i=0;n=len(tk);D={};kinds={}
    def skip(i):
        dp=0
        while True:
            if tk[i]=='(':dp+=1
            elif tk[i]==')':
                dp-=1
                if dp==0:return i+1
            i+=1
    while i<n and tk[i]!='END':
        if tk[i]=='PROP':i=skip(i+1);continue
        name=tk[i].strip('"');i+=1
        if tk[i].startswith('"'):kinds[name]=tk[i].strip('"');i+=1
        if tk[i]=='(':
            j=skip(i);val=[]
            for x in tk[i+1:j-1]:
                try:val.append(float(x))
                except ValueError:val.append(x)
            i=j
        else:
            try:val=float(tk[i])
            except ValueError:val=tk[i]
            i+=1
        D.setdefault(name,[]).append(val)
    return D,ty,kinds
def acz(f,node='out'):
    D=psf(f)[0];fr=D['freq']
    return fr,[complex(a[0],a[1]) for a in D[node]]
def db(x):return 20*math.log10(max(abs(x),1e-30))
def acm(fr,z):
    g=[db(x) for x in z];g0=g[0];f3=0
    for i in range(1,len(fr)):
        if g[i]<g0-3.0103:
            f3=fr[i-1]*(fr[i]/fr[i-1])**((g[i-1]-g0+3.0103)/(g[i-1]-g[i]));break
    pk=max(g)-g0;dip=g0-min([g[i] for i in range(len(fr)) if fr[i]<=0.6*f3] or [g0])
    ph=[math.atan2(x.imag,x.real) for x in z]
    for i in range(1,len(ph)):
        while ph[i]-ph[i-1]>math.pi:ph[i]-=2*math.pi
        while ph[i]-ph[i-1]<-math.pi:ph[i]+=2*math.pi
    gd=[-(ph[i+1]-ph[i])/(2*math.pi*(fr[i+1]-fr[i])) for i in range(len(fr)-1) if 1e8<=fr[i]<=f3]
    return dict(g=g0,f3=f3,pk=pk,dip=dip,gdv=(max(gd)-min(gd))*1e12 if gd else 0)
def interp(x,xs,ys):
    if x<=xs[0]:return ys[0]
    for i in range(1,len(xs)):
        if xs[i]>=x:return ys[i-1]+(ys[i]-ys[i-1])*(math.log(x/xs[i-1])/math.log(xs[i]/xs[i-1]))
    return ys[-1]
def integ(f,y,a,b):
    s=0;pts=[a]+[x for x in f if a<x<b]+[b]
    v=[interp(x,f,y) for x in pts]
    for i in range(1,len(pts)):s+=(v[i]+v[i-1])/2*(pts[i]-pts[i-1])
    return s
def noise(raw,fr,z,f3):
    D=psf(raw+'/nz.noise')[0];f=D['freq'];vo=D['out']
    az=[interp(x,fr,[abs(k) for k in z]) for x in f]
    ino=[(vo[i]/az[i])**2 for i in range(len(f))]
    vrms=math.sqrt(integ(f,[x*x for x in vo],f[0],f[-1]))
    r=dict(avg=math.sqrt(integ(f,ino,1e6,f3)/f3)*1e12,i25=math.sqrt(integ(f,ino,1e6,2.5e9))*1e9,
           spot={},vrms=vrms*1e6,irms=vrms/abs(z[0])*1e9)
    for s in(1e7,1e8,5e8,1e9,2e9,2.5e9):r['spot'][s]=math.sqrt(interp(s,f,ino))*1e12
    r['sens']=14.07*r['irms']*1e-3
    r['curve']=(f,[math.sqrt(x)*1e12 for x in ino])
    con=[]
    for k,val in D.items():
        if k in('freq','out','in','gain'):continue
        y=[(q[-1] if isinstance(q,list) else q) for q in val]
        con.append((integ(f,[y[i]/az[i]**2 for i in range(len(f))],1e6,f3),k))
    tot=sum([c[0] for c in con]) or 1
    r['con']=[(k,100*v/tot) for v,k in sorted(con,reverse=True)]
    return r
AC=['ac1 ac start=1M stop=100G dec=60']
NZ=['nz (out 0) noise start=1M stop=100G dec=25 iprobe=Iin']
DC=['dcOp dc']
def meas(tag,c,noisey=True,**k):
    raw=run(tag,deck(c,DC+AC+(NZ if noisey else []),**k))
    fr,z=acz(raw+'/ac1.ac');m=acm(fr,z);m['fr']=fr;m['z']=z
    d=psf(raw+'/dcOp.dc')[0];m['vout']=d.get('out',[0])[0];m['dc']=d
    if noisey:m.update(noise(raw,fr,z,m['f3'] or 1e11))
    return m
def fmt(m):
    s='g=%.2f f3=%.3f pk=%.2f dip=%.2f gdv=%.1f vout=%.3f'%(m['g'],m['f3']/1e9,m['pk'],m['dip'],m['gdv'],m['vout'])
    if 'avg' in m:s+=' In=%.2f N25=%.0f irms=%.0f sens=%.2f'%(m['avg'],m['i25'],m['irms'],m['sens'])
    return s
def log(f,s):
    f.write(s+'\n');f.flush()
def nominal(c):
    f=open(W+'/%s_nom.txt'%c,'w')
    raw=run(c+'_op',deck(c,DC+['op info what=oppoint where=rawfile']))
    D,ty,kd=psf(raw+'/op.info')
    dd=psf(raw+'/dcOp.dc')[0]
    log(f,'NODES '+' '.join(['%s=%.4f'%(k,v[0]) for k,v in sorted(dd.items()) if isinstance(v[0],float) and ':' not in k]))
    for k,val in sorted(D.items()):
        names=ty.get(kd.get(k,''),[])
        o=dict(zip(names,val[0])) if isinstance(val[0],list) else {}
        if k.startswith('M') and 'ids' in o:
            log(f,'OP %s id=%.1fu gm=%.3fm gds=%.3fm vgs=%.3f vds=%.3f vdsat=%.3f vth=%.3f region=%s'%(k,o['ids']*1e6,o.get('gm',0)*1e3,o.get('gds',0)*1e3,o.get('vgs',0),o.get('vds',0),o.get('vdsat',0),o.get('vth',0),o.get('region',-1)))
    m=meas(c+'_nom',c)
    d=m['dc'];p=[(k,v[0]) for k,v in d.items() if k.lower().startswith('vdd') and ':' in k]
    log(f,'NOM '+fmt(m)+' Vrms_out=%.1fuV'%m['vrms'])
    log(f,'SPOT '+' '.join(['%.2gG=%.2f'%(k/1e9,v) for k,v in sorted(m['spot'].items())]))
    log(f,'NOISE%% '+' '.join(['%s=%.1f'%(k,v) for k,v in m['con'][:10]]))
    raw=run(c+'_pw',deck(c,DC,extra=['save Vdd:p out in']))
    i=psf(raw+'/dcOp.dc')[0]
    ip=[v[0] for k,v in i.items() if k=='Vdd:p']
    if ip:log(f,'POWER %.3f mW'%(abs(ip[0])*1000))
    ra=run(c+'_zin',deck(c,AC));fr,zi=acz(ra+'/ac1.ac','in')
    ra=run(c+'_zo',deck(c,AC,iin='dc=0 mag=0',extra=['Io (0 out) isource dc=0 mag=1']));fr2,zo=acz(ra+'/ac1.ac')
    ra=run(c+'_ps',deck(c,AC,iin='dc=0 mag=0',vm=1));fr3,ps=acz(ra+'/ac1.ac')
    for x in(1e6,1e9,2.5e9):
        log(f,'Z@%.2gG Zin=%.1f Zout=%.1f vdd2out=%.1fdB'%(x/1e9,interp(x,fr,[abs(k) for k in zi]),interp(x,fr2,[abs(k) for k in zo]),interp(x,fr3,[db(k) for k in ps])))
    g=open(W+'/%s_curves.csv'%c,'w');nf,ni=m['curve']
    log(g,'f_GHz,Zt_dBohm,In_pA,Zin_ohm')
    for i in range(0,len(m['fr']),6):
        x=m['fr'][i]
        if x<=3e10:log(g,'%.4g,%.2f,%.2f,%.1f'%(x/1e9,db(m['z'][i]),interp(x,nf,ni),abs(zi[i])))
def prbs():
    r=[1]*7;o=[]
    for i in range(127):
        o.append(r[6]);b=r[6]^r[5];r=[b]+r[:6]
    return o
def wave(bits,T,amp,edge):
    p=['0 0'];last=0
    for i,b in enumerate(bits):
        v=b*amp
        if v!=last:p.append('%.6g %.6g %.6g %.6g'%(i*T,last,i*T+edge,v));last=v
    return ' '.join(p)
def eye(c,rate,amp=20e-6,seed=None,cor='NN',T_=35,V=1.0,vc=0.1,tag=''):
    T=1.0/rate;bits=prbs()+prbs()[:20];n=40;dt=T/n
    an='tr tran stop=%.6g strobeperiod=%.6g maxstep=%.6g'%(len(bits)*T,dt,min(dt,4e-12))
    if seed:an+=' noisefmax=30G noiseseed=%d'%seed
    raw=run('%s_eye%d%s%s'%(c,rate/1e8,'n' if seed else '',tag),deck(c,[an],cor=cor,T=T_,V=V,vc=vc,iin='type=pwl wave=[%s]'%wave(bits,T,amp,0.15*T),extra=['save out']))
    D=psf(glob.glob(raw+'/tr.tran*')[0])[0];t=D['time'];y=D['out']
    ys=[];j=0
    for k in range(len(bits)*n):
        x=k*dt
        while j<len(t)-2 and t[j+1]<x:j+=1
        ys.append(y[j]+(y[j+1]-y[j])*max(0,min(1,(x-t[j])/(t[j+1]-t[j] or 1))))
    best=None;hs=[]
    for d in range(0,3*n):
        one=[];zero=[]
        for b in range(10,len(bits)-4):
            (one if bits[b] else zero).append(ys[b*n+d])
        h=min(one)-max(zero);hs.append(h)
    h=max(hs);d=hs.index(h);wdt=len([x for x in hs[max(0,d-n/2):d+n/2+1] if x>0])/float(n)
    th=(sum(ys[10*n:])/len(ys[10*n:]))
    cr=[]
    for k in range(10*n,len(ys)-1):
        if (ys[k]-th)*(ys[k+1]-th)<0:cr.append(((k+(th-ys[k])/(ys[k+1]-ys[k]))%n))
    jit=0
    if cr:
        c0=cr[0];r=[((x-c0+n/2)%n)-n/2 for x in cr];jit=(max(r)-min(r))*dt*1e12
    sw=amp*10**(acg[c]/20.0)
    return '%.2gG %s h=%.2fmV (%.0f%% of swing) w=%.2fUI jpp=%.1fps'%(rate/1e9,'noisy' if seed else 'clean',h*1e3,100*h/sw,wdt,jit)
acg={}
def timedom(c):
    f=open(W+'/%s_tran.txt'%c,'w')
    raw=run(c+'_step',deck(c,['tr tran stop=8n strobeperiod=2p maxstep=2p'],iin='type=pwl wave=[0 0 1n 0 1.02n 20u]',extra=['save out']))
    D=psf(glob.glob(raw+'/tr.tran*')[0])[0];t=D['time'];y=D['out']
    y0=[y[i] for i in range(len(t)) if t[i]<1e-9][-1];yf=y[-1];s=yf-y0
    u=[(a-y0)/s for a in y];os_=(max(u)-1)*100
    ts=max([t[i] for i in range(len(t)) if abs(u[i]-1)>0.02])-1e-9
    a=min([t[i] for i in range(len(t)) if u[i]>0.1]);b=min([t[i] for i in range(len(t)) if u[i]>0.9])
    log(f,'STEP overshoot=%.1f%% settle2%%=%.0fps rise=%.0fps'%(os_,ts*1e12,(b-a)*1e12))
    for r in(1e9,2.5e9,3e9,5e9):log(f,'EYE '+eye(c,r))
    for r in(2.5e9,5e9):log(f,'EYE '+eye(c,r,seed=7))
    raw=run(c+'_lin',deck(c,['dc1 dc param=idc start=-50u stop=600u step=2u'],iin='dc=idc',extra=['parameters idc=0','save out']))
    D=psf(raw+'/dc1.dc')[0];x=D.get('idc') or D.get('dc');y=D['out']
    gn=[(y[i+1]-y[i])/(x[i+1]-x[i]) for i in range(len(x)-1)]
    z0=gn[min(range(len(x)-1),key=lambda i:abs(x[i]))]
    ov=[x[i] for i in range(len(gn)) if x[i]>0 and abs(gn[i])<abs(z0)*10**(-1/20.0)]
    log(f,'LIN dcgain=%.0f 1dB_overload=%.0fuA vout(0/100u/300u)=%.3f/%.3f/%.3f'%(z0,(ov[0]*1e6 if ov else 600),interp2(0,x,y),interp2(1e-4,x,y),interp2(3e-4,x,y)))
    for amp in(10,20,50,100):
        P=1e-8;N=128
        raw=run(c+'_thd%d'%amp,deck(c,['tr tran stop=%g strobeperiod=%g maxstep=%g'%(6*P,P/N,P/N/2)],iin='type=sine sinedc=%du ampl=%du freq=100M'%(amp,amp),extra=['save out']))
        D=psf(glob.glob(raw+'/tr.tran*')[0])[0];t=D['time'];y=D['out']
        s=[interp2(3*P+k*P/N,t,y) for k in range(3*N)];m=[]
        for h in range(1,6):
            re_=sum([s[k]*math.cos(2*math.pi*h*k/N) for k in range(3*N)]);im=sum([s[k]*math.sin(2*math.pi*h*k/N) for k in range(3*N)])
            m.append(math.hypot(re_,im))
        log(f,'THD %duA=%.2f%%'%(amp,100*math.sqrt(sum([q*q for q in m[1:]]))/m[0]))
def interp2(x,xs,ys):
    if x<=xs[0]:return ys[0]
    lo,hi=0,len(xs)-1
    while hi-lo>1:
        md=(lo+hi)/2
        if xs[md]<=x:lo=md
        else:hi=md
    return ys[lo]+(ys[hi]-ys[lo])*min(1,(x-xs[lo])/(xs[hi]-xs[lo]))
CONDS=[(p,T,V) for p in('NN','SS','FF','SF','FS') for T in(-40,35,125) for V in(0.9,1.0,1.1)]
VCS=[i*0.05 for i in range(21)]
def pvt1(a):
    c,(p,T,V),vc=a
    tg='pv_%s_%s_%d_%d_%d'%(c,p,T,int(round(V*10)),int(round(vc*100)))
    m=meas(tg,c,noisey=False,cor=p,T=T,V=V,vc=vc)
    shutil.rmtree(W+'/r/'+tg,True)
    return (c,p,T,V,vc,m['g'],m['f3'],m['pk'],m['dip'],m['vout'])
def pvtn(a):
    c,(p,T,V),vc=a
    m=meas('pn_%s'%mp.current_process().name,c,cor=p,T=T,V=V,vc=vc)
    return (c,p,T,V,vc,m['avg'],m['irms'],m['sens'])
def pvt(pool):
    jobs=[(c,k,v) for c in C for k in CONDS for v in (VCS if c=='prop' else [0])]
    jobs+=[('prop',k,0.1) for k in CONDS]
    R=pool.map(pvt1,jobs,1)
    g=open(W+'/pvt_all.csv','w')
    for r in R:log(g,'%s,%s,%d,%.1f,%.2f,%.2f,%.3f,%.2f,%.2f,%.3f'%(r[0],r[1],r[2],r[3],r[4],r[5],r[6]/1e9,r[7],r[8],r[9]))
    D=dict(((r[0],r[1],r[2],r[3],round(r[4],2)),r) for r in R);best={}
    for k in CONDS:
        cand=[D[('prop',)+k+(round(v,2),)] for v in VCS]
        ok=[r for r in cand if r[7]<=1.0 and r[5]>55]
        best[k]=max(ok,key=lambda r:r[6]) if ok else min(cand,key=lambda r:r[7])
    N=pool.map(pvtn,[(c,k,v) for k in CONDS for c,v in [('prop',0.1),('prop',best[k][4])]+([('base',0)] if 'base' in C else [])],1)
    ND=dict(((r[0],r[1],r[2],r[3],round(r[4],2)),r) for r in N)
    f=open(W+'/pvt.txt','w')
    log(f,'cond | fixed g f3 pk In | trim vc g f3 pk In | base g f3 pk In')
    for k in CONDS:
        def s(c,v):
            r=D[(c,)+k+(round(v,2),)];n=ND[(c,)+k+(round(v,2),)]
            return '%.1f %.2f %.1f %.2f'%(r[5],r[6]/1e9,r[7],n[5])
        line='%s %d %.1f | %s | %.2f %s'%(k+(s('prop',0.1),best[k][4],s('prop',best[k][4])))
        if 'base' in C:line+=' | '+s('base',0)
        log(f,line)
def stats(v):
    v=sorted(v);n=len(v);mu=sum(v)/n;sd=math.sqrt(sum([(x-mu)**2 for x in v])/max(1,n-1))
    return 'mean=%.3f sd=%.3f min=%.3f p5=%.3f p95=%.3f max=%.3f'%(mu,sd,v[0],v[int(.05*n)],v[min(n-1,int(.95*n))],v[-1])
def mc(a):
    c,N=a
    f=open(W+'/%s_mc.txt'%c,'w')
    an=['mc1 montecarlo variations=mismatch numruns=%d seed=12345 savefamilyplots=yes {'%N]+DC+AC+NZ+['}']
    raw=run(c+'_mc',deck(c,an))
    acs=sorted(glob.glob(raw+'/*ac1.ac'));R={}
    g=open(W+'/%s_mc.csv'%c,'w');log(g,'g,f3,pk,In,irms,vout')
    for a_ in acs:
        pre=a_[:-len('ac1.ac')]
        fr,z=acz(a_);m=acm(fr,z)
        try:
            shutil.copy(pre+'nz.noise',raw+'/nz.noise')
            m.update(noise(raw,fr,z,m['f3'] or 1e11))
            m['vout']=psf(pre+'dcOp.dc')[0]['out'][0]
        except Exception,e:
            log(f,'ERR %s'%e);break
        m['f3']/=1e9
        for k in('g','f3','pk','avg','irms','vout'):R.setdefault(k,[]).append(m[k])
        log(g,'%.2f,%.3f,%.2f,%.2f,%.0f,%.4f'%(m['g'],m['f3'],m['pk'],m['avg'],m['irms'],m['vout']))
    log(f,'MC files=%d'%len(acs))
    for k in('g','f3','pk','avg','irms','vout'):
        if k in R:log(f,'MC %s %s'%(k,stats(R[k])))
    if R:log(f,'MC yield f3>=2.5: %.1f%% ; f3>=2.3: %.1f%% ; pk<=1.5: %.1f%%'%tuple(100.0*len([1 for x in R[k] if cnd(x)])/len(R[k]) for k,cnd in(('f3',lambda x:x>=2.5),('f3',lambda x:x>=2.3),('pk',lambda x:x<=1.5))))
def setw(w):return lambda l:re.sub(r'w=\(?[^\s)]+\)?',w,l)
def sweeps():
    f=open(W+'/sweeps.txt','w')
    def one(n,c='prop',**k):
        try:log(f,n+' '+fmt(meas('sw',c,**k)))
        except Exception,e:log(f,n+' ERR %s'%e)
    for rs in(0.85,1.0,1.15):
        for cs in(0.9,1.0,1.1):
            for c in C:one('PASSIVE %s R=%.2f C=%.2f'%(c,rs,cs),c,rs=rs,cs=cs)
    for v in(0,0.05,0.08,0.1,0.12,0.15,0.2,0.3,0.42,0.5,0.6,0.8,1.0):one('VC %.2f'%v,vc=v)
    for x in('200f','300f','450f','600f','800f','1p'):
        for c in C:one('CPD %s %s'%(c,x),c,sub={'Cpd':lambda l:re.sub(r'c=\S+','c='+x,l)})
    for x in('20f','50f','100f'):
        for c in C:one('CL %s %s'%(c,x),c,sub={'CL':lambda l:re.sub(r'c=\S+','c='+x,l)})
    for x in('18u','22u'):one('IBN %s'%x,sub={'Ibn':lambda l:re.sub(r'dc=\S+','dc='+x,l)})
    one('ABL no_bias_filter(Rf=1,Cf=1f)',sub={'Rf':lambda l:re.sub(r'r=\S+','r=1',l),'Cf':lambda l:re.sub(r'c=\S+','c=1f',l)})
    one('ABL no_Mr3',sub={'Mr3':None})
    one('ABL no_C3',sub={'C3':None})
if __name__=='__main__':
    if not os.path.isdir(W+'/r'):os.makedirs(W+'/r')
    st=sys.argv[1] if len(sys.argv)>1 else 'all'
    print 'circuits',sorted(C.keys())
    for c in C:
        nominal(c);acg[c]=meas(c+'_g',c,noisey=False)['g'];print 'nominal done',c
    if st=='nom':sys.exit(0)
    pool=mp.Pool(4)
    j=[pool.apply_async(timedom,(c,)) for c in C]+[pool.apply_async(mc,((c,200),)) for c in C]
    for x in j:
        try:x.get()
        except Exception,e:print 'JOBERR',e
    print 'tran+mc done'
    sweeps();print 'sweeps done'
    pvt(pool);print 'pvt done'
    if not os.path.isdir(OUT):os.makedirs(OUT)
    for x in glob.glob(W+'/*.txt')+glob.glob(W+'/*.csv'):shutil.copy(x,OUT)
    print 'ALL DONE'
