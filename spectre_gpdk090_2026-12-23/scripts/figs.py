import numpy as np, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.size':9,'savefig.dpi':200,'axes.grid':True,'grid.alpha':.3,'lines.linewidth':1.6,'savefig.bbox':'tight'})
BC,PC,TC='#777777','#0b6fa4','#d9730d'
def save(n): plt.savefig('fig/%s.png'%n); plt.close()
C={l.split()[0]:np.array(l.split()[1:],float) for l in open('data/curves.txt')}
f=1e-3*10**(np.arange(45)/10)
for key,yl,name,log in (('zt','Transimpedance (dBΩ)','01_transimpedance',0),('in','Input noise (pA/√Hz)','02_noise_density',1),('zin','Input impedance (Ω)','03_input_impedance',0)):
    plt.figure(figsize=(5,3))
    plt.semilogx(f,C['base_'+key],'--',color=BC,label='Base'); plt.semilogx(f,C['prop_'+key],color=PC,label='New')
    if log: plt.yscale('log')
    plt.xlabel('Frequency (GHz)'); plt.ylabel(yl); plt.legend(); plt.xlabel({'11':'Data rate (Gb/s)','12':'Input amplitude (µA)'}.get(name[:2],'')); save(name)
def bars(name,cats,a,b,yl,size=(5,3),labels=('Base','New')):
    plt.figure(figsize=size); x=np.arange(len(cats)); w=.38
    plt.bar(x-w/2,a,w,color=BC,label=labels[0]); plt.bar(x+w/2,b,w,color=PC,label=labels[1]); plt.xticks(x,cats); plt.ylabel(yl); plt.legend(); plt.xlabel({'11':'Data rate (Gb/s)','12':'Input amplitude (µA)'}.get(name[:2],'')); save(name)
dev=['Mb','R1','M1','M2','R2','R3','M3','Rf','Mr3','Mdn']
bars('04_noise_contributions',dev,[59.1,13.5,3.7,9.0,1.3,.3,.2,0,0,13.0],[69.4,14.7,8.2,5.1,1.6,.4,.3,.2,.1,0],'Share of input noise power (%)')
H={tuple(l.split()[:2]):(float(l.split()[2]),float(l.split()[3]),np.array(l.split()[4].split(','),int)) for l in open('data/hist.txt')}
fig,ax=plt.subplots(1,2,figsize=(7,2.8))
for a,k,xl in zip(ax,('f3','irms'),('Bandwidth (GHz)','Input rms noise current (nA)')):
    for c,col,lab in (('base',BC,'Base'),('prop',PC,'New')):
        lo,w,h=H[(c,k)]; a.bar(lo+w*np.arange(25),h,w,align='edge',color=col,alpha=.8,label=lab)
    a.set_xlabel(xl); a.set_ylabel('Samples of 200'); a.legend()
plt.tight_layout(); save('05_monte_carlo')
P=[l.split() for l in open('data/pvt.txt')]
def pv(col): return {c:[float(r[col]) for r in P if r[0]==c] for c in ('NN','SS','FF')}
for name,cols,yl in (('06_pvt_bandwidth',(4,9,13),'Bandwidth (GHz)'),('07_pvt_noise',(6,11,15),'Average input noise (pA/√Hz)')):
    fig,ax=plt.subplots(1,3,figsize=(7.5,2.6),sharey=True)
    for a,c in zip(ax,('NN','SS','FF')):
        r=[r for r in P if r[0]==c]
        for i,lab,col,m in zip(cols,('New, Vc=0.1 V','New, Vc trimmed','Base'),(PC,TC,BC),'os^'):
            a.plot(range(9),[float(q[i]) for q in r],marker=m,color=col,label=lab,ms=4)
        a.set_title(c); a.set_xticks([1,4,7]); a.set_xticklabels(['-40 °C','35 °C','125 °C'])
    ax[0].set_ylabel(yl); ax[2].legend(fontsize=7); plt.tight_layout(); save(name)
S=[l.split() for l in open('data/sweeps.txt') if l[0]!='#']
v=[r for r in S if r[0]=='VC']; x=[float(r[2]) for r in v]
fig,ax=plt.subplots(1,3,figsize=(7.5,2.6))
for a,i,yl in zip(ax,(4,5,9),('Bandwidth (GHz)','AC peaking (dB)','Integrated noise to 2.5 GHz (nA)')):
    a.plot(x,[float(r[i]) for r in v],'o-',color=PC,ms=3); a.set_xlabel('Vc (V)'); a.set_ylabel(yl); a.axvspan(.45,.6,color='red',alpha=.12)
ax[0].text(.62,1.75,'0.45-0.6 V:\nringing or\noscillation',fontsize=7,color='darkred'); plt.tight_layout(); save('08_vc_tuning')
for kind,name,xl,i in (('CPD','09_input_capacitance','Photodiode capacitance (fF)',0),('CL','10_load_capacitance','Load capacitance (fF)',1)):
    fig,ax=plt.subplots(1,2,figsize=(7,2.6))
    for c,col,ls in (('base',BC,'--'),('prop',PC,'-')):
        r=[r for r in S if r[0]==kind and r[1]==c]; x=[float(q[2]) for q in r]
        ax[0].plot(x,[float(q[4]) for q in r],'o'+ls,color=col,label='Base' if c=='base' else 'New',ms=3)
        ax[1].plot(x,[float(q[9]) for q in r],'o'+ls,color=col,ms=3)
    ax[0].set_ylabel('Bandwidth (GHz)'); ax[1].set_ylabel('Noise to 2.5 GHz (nA)'); ax[0].legend()
    for a in ax: a.set_xlabel(xl)
    plt.tight_layout(); save(name)
r=['1','2.5','3','5']
bars('11_eye_height',r,[98,69,61,34],[99,78,72,40],'Eye height (% of swing)')
bars('12_thd',['10','20','50'],[.09,.24,1.40],[.06,.18,1.21],'THD at 100 MHz (%)')

# fig 13: equal-budget re-sizing (values from data/opt.txt, seed 1)
lab=['Current','Re-sized A\n(≥1.06 GHz)','Re-sized B\n(≥2.5 GHz)']
RS=[('Noise to 2.5 GHz (nA)',[519,472,571],[467,448,537]),('Bandwidth (GHz)',[.874,1.629,2.679],[1.059,1.244,2.571]),('Power (mW)',[.601,.838,.610],[1.243,.965,.556])]
fig,ax=plt.subplots(1,3,figsize=(8.5,2.8))
for x,(yl,b,n) in zip(ax,RS):
    i=range(3); x.bar([k-.2 for k in i],b,.4,color=BC,label='Base'); x.bar([k+.2 for k in i],n,.4,color=PC,label='New')
    x.set_xticks(list(i)); x.set_xticklabels(lab,fontsize=7); x.set_title(yl,fontsize=9)
ax[2].legend(); plt.tight_layout(); save('13_resizing')
