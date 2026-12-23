import os,sys
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as p
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import gen_layout as g   # note: also writes lay.il to the current folder
C={'Oxide':'#66bb66','Poly':'#cc3333','Metal1':'#3f6fd8','Metal2':'#c94f7c','Metal3':'#3aa27a'}
f,a=p.subplots(2,1,figsize=(13,17),gridspec_kw={'height_ratios':[1.75,1]})
for ax in a:
    for q in g.R:
        if q[0] in C: ax.add_patch(p.Rectangle(q[2:4],q[4]-q[2],q[5]-q[3],fc=C[q[0]],alpha=.45,lw=0))
    for n,c,x,y,pr in g.I:
        d=dict(pr)
        if c.startswith('res'):
            for k in range(d['segments']): ax.add_patch(p.Rectangle((x+k*(d['segW']+.6),y-.4),d['segW'],d['segL']+.8,fc=C['Poly'],alpha=.35,lw=0))
        if c=='nmos1v': ax.add_patch(p.Rectangle((x-.28,0),d['fingers']*(d['l']+.32)+.24,d['fw'],fc=C['Oxide'],alpha=.5,lw=0))
    ax.set_aspect('equal');ax.set_xlabel('µm');ax.spines[['top','right']].set_visible(False)
    for t in g.TX: ax.text(t[1],t[2],t[0],ha='center',va='center',fontsize=9,weight='bold',clip_on=True)
    for q in g.PIN: ax.text(q[1]-.4 if q[0]!='out' else q[3]+.4,(q[2]+q[4])/2,q[0],ha='right' if q[0]!='out' else 'left',va='center',fontsize=9,clip_on=True)
a[0].set_xlim(-14,170);a[0].set_ylim(-6,163);a[1].set_xlim(-10,72);a[1].set_ylim(-5,40)
a[0].set_title('TIA_NOISELESS_LAY, full cell');a[1].set_title('Core: NMOS row, routing channel, resistors')
f.legend(handles=[p.Rectangle((0,0),1,1,fc=C[k],alpha=.6,label=k) for k in C],loc='upper center',frameon=False,ncol=5)
p.tight_layout(rect=(0,0,1,.98));p.savefig(sys.argv[1],dpi=80)
