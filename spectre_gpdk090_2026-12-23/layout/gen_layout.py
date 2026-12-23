import itertools,collections
R=[]   # (layer,net,x0,y0,x1,y1)
I=[]   # (name,cell,x,y,params)
dev=[] # device terminals: (name,term,net,layer,box)
g=lambda v:round(round(v/.005)*.005,3)
def r(l,n,x0,y0,x1,y1):
    b=(g(min(x0,x1)),g(min(y0,y1)),g(max(x0,x1)),g(max(y0,y1))); R.append((l,n)+b); return b
CUT={'Via1':.14,'Via2':.14,'Cont':.12}; SP={'Via1':.2,'Via2':.2,'Cont':.16}
def cuts(l,n,x0,y0,x1,y1,e=.06,ey=None):
    ey=e if ey is None else ey; s=CUT[l];p=s+SP[l]
    nx=int((x1-x0-2*e-s)/p+1e-6)+1; ny=int((y1-y0-2*ey-s)/p+1e-6)+1
    assert nx>0 and ny>0,(l,n,x0,y0,x1,y1)
    ox=g((x0+x1-(nx-1)*p-s)/2); oy=g((y0+y1-(ny-1)*p-s)/2)
    for i in range(nx):
        for j in range(ny): r(l,n,ox+i*p,oy+j*p,ox+i*p+s,oy+j*p+s)
# ---- trunk channel (Metal3)
T={};y=5.0
for n,w in [('in',.8),('x',.8),('out',.8),('s3',.8),('gnd',2.4),('vdd',2.4),('vbf',.8),('vbn',.8),('vc',.8)]:
    T[n]=(g(y),g(y+w)); y+=w+.8
CH=y; ext=collections.defaultdict(list)
def drop(n,m1,xc,w=.6,layer='M1'):
    """M1 box -> Metal2 vertical -> trunk"""
    t0,t1=T[n]; x0,x1=xc-w/2,xc+w/2
    if layer=='M1':
        cuts('Via1',n,x0,m1[1],x1,m1[3],.06,.03)
    ylo=min(m1[1]-.1,t0); yhi=max(m1[3]+.1,t1)
    if m1[3]<t0: ylo,yhi=m1[1]-.1,t1
    else: ylo,yhi=t0,m1[3]+.1
    r('Metal2',n,x0,ylo,x1,yhi); cuts('Via2',n,x0,t0,x1,t1); ext[n]+=[x0,x1]
# ---- NMOS
def nmos(name,x,fw,l,nf,d,gt,s,staps=1,dtaps=0):
    p=l+.32; I.append((name,'nmos1v',x,0,[('fw','float',fw),('l','float',l),('fingers','float',float(nf))]))
    c=lambda k:x+k*p-.16
    for k in range(nf+1):
        n=s if k%2==0 else d
        dev.append((name,'S' if k%2==0 else 'D',n,'Metal1',(g(c(k)-.06),0,g(c(k)+.06),g(fw))))
        if k%2==0: r('Metal1',n,c(k)-.06,0,c(k)+.06,fw+.6)
        else: r('Metal1',n,c(k)-.06,-.6,c(k)+.06,fw)
    xl,xr=x-.22,c(nf)+.06
    sb=r('Metal1',s,min(xl,xl),fw+.2,max(xr,xl+1.0),fw+.6)
    db=r('Metal1',d,c(1)-.06,-.6,xr+1.6,-.2)
    pl,pr=x,x+(nf-1)*p+l
    for k in range(nf): r('Poly',gt,x+k*p,-1.2,x+k*p+l,-.1)
    r('Poly',gt,pl-1.6,-1.2,pr,-.8); gb=r('Metal1',gt,pl-1.6,-1.15,pr,-.85)
    cuts('Cont',gt,pl-1.6,-1.2,pr,-.8,.08,.14)
    drop(gt,gb,pl-1.2); drop(d,db,xr+1.2)
    # taps over the device
    slots=[xl+.4+i*1.0 for i in range(int((xr-xl-.8)/1.0)+1)] or [xl+.4]
    want=['S'] if len(slots)==1 else [('S','D')[i%2] if dtaps else 'S' for i in range(len(slots))]
    for q,w in zip(slots,want):
        if w=='S': drop(s,sb,q)
        elif q-.3>c(1): drop(d,db,q)
    return pl-1.6,xr+1.6
xs=0; gap=.9; span={}
for a in [('Mdn',1.0,.2,1,'vbn','vbn','gnd'),('Mb',1.08,.2,8,'in','vbf','gnd'),('M1',1.975,.1,5,'out','x','in'),
          ('M2',1.98,.1,14,'x','in','gnd',1,1),('M3',1.65,.1,4,'x','out','s3'),('Mr3',2.065,.1,8,'s3','vc','gnd')]:
    lo,hi=nmos(a[0],xs+1.6,*a[1:]); span[a[0]]=(lo,hi); xs=hi+gap
xe=xs-gap
# ---- p-tap guard ring, tied to gnd
rx0,rx1,ry0,ry1=-1.2,xe+1.2,-2.2,3.6
tap=[]
def tapbar(x0,y0,x1,y1):
    r('Oxide','gnd',x0,y0,x1,y1); r('Metal1','gnd',x0,y0,x1,y1); r('Pimp','gnd',x0-.08,y0-.08,x1+.08,y1+.08)
    r('PWdummy','gnd',x0-.04,y0-.04,x1+.04,y1+.04); cuts('Cont','gnd',x0,y0,x1,y1,.14 if x1-x0<.5 else .5,.14 if y1-y0<.5 else .5)
tapbar(rx0,ry0,rx1,ry0+.4); tapbar(rx0,ry1-.4,rx1,ry1); tapbar(rx0,ry0,rx0+.4,ry1); tapbar(rx1-.4,ry0,rx1,ry1)
drop('gnd',(rx0,ry1-.4,rx0+.6,ry1),rx0+.3); drop('gnd',(rx1-.6,ry1-.4,rx1,ry1),rx1-.3)
# ---- resistors above the channel
Y=CH+1.2
def res(name,cell,x,w,l,n,plus,minus,seg=1):
    pr=[('segW','float',w),('segL','float',l)]+([('segments','int',seg)] if seg>1 else [])
    I.append((name,cell,x,Y,pr)); pit=w+.6
    a=(x,Y-.37,x+w,Y-.25); X=x+(seg-1)*pit; b=(X,Y+l+.25,X+w,Y+l+.37)
    dev.append((name,'PLUS',plus,'Metal1',tuple(map(g,a)))); dev.append((name,'MINUS',minus,'Metal1',tuple(map(g,b))))
    pa=r('Metal1',plus,x,Y-.65,x+w,Y-.25); drop(plus,pa,x+w/2)
    pb=r('Metal1',minus,X,Y+l+.25,X+w+1.6,Y+l+.65); drop(minus,pb,X+w+1.2)
    return X+w+1.6
q=res('Rf','resnsppoly',1.0,1.5,15.0,1,'vbn','vbf',25)
R1X=q+1.5
q=res('R1','resnsppoly',q+1.5,1.5,9.445,1,'out','vdd')
q=res('R2','resnsnpoly',q+1.5,3.0,9.085,1,'x','vdd')
q=res('R3','resnsnpoly',q+1.5,2.0,8.5,1,'s3','gnd')
RX=q
# ---- MIM capacitors
def mim(name,x,y,w,top,bot):
    I.append((name,'mimcap',x,y,[('w','float',w),('l','float',w)]))
    dev.append((name,'PLUS',top,'Metal3',(g(x+.2),g(y+.2),g(x+w-.2),g(y+w-.2)))); dev.append((name,'MINUS',bot,'Metal2',(g(x-.3),g(y-.3),g(x+w+.3),g(y+w+.3))))
    r('Metal3',top,x+.2,y+.2,x+w-.2,y+w-.2); r('Metal2',bot,x-.3,y-.3,x+w+.3,y+w+.3)
W=10.98;P=14.1;CX=0.5;CY=Y+15+6.5
for i in range(12):
    for j in range(8):
        n='vbn' if i<2 else 'vbf'; x,yy=CX+i*P,CY+j*P; nm=('Cbn_%d'%(j+8*i)) if i<2 else 'Cf_%d'%(j+8*(i-2))
        mim(nm,x,yy,W,n,'gnd')
        if i<11:
            r('Metal2','gnd',x+W,yy+4.5,x+P,yy+6.5)
            if i!=1: r('Metal3',n,x+W-.4,yy+7.5,x+P+.4,yy+9)
        if j<7:
            r('Metal2','gnd',x+4.5,yy+W,x+6.5,yy+P)
            r('Metal3',n,x+7.5,yy+W-.4,x+9,yy+P+.4)
def capdrop(n,xc,ytop):   # Metal3 pad -> Metal2 -> trunk, left of the resistor bank
    r('Metal2',n,xc-.6,T[n][0],xc+.6,ytop); cuts('Via2',n,xc-.6,ytop-1.2,xc+.6,ytop); cuts('Via2',n,xc-.6,*[T[n][0],xc+.6,T[n][1]]); ext[n]+=[xc-.6,xc+.6]
yb=CY+5; r('Metal3','vbn',-2.2,yb,CX+.6,yb+1.2); r('Metal3','vbn',-2.2,CY-2.4,-1.0,yb+1.2); capdrop('vbn',-1.6,CY-1.2)
vx=CX+2*P+1.0; r('Metal3','vbf',vx,CY-4.6,vx+1.2,CY+.6); r('Metal3','vbf',-4.6,CY-4.6,vx+1.2,CY-3.4); capdrop('vbf',-4.0,CY-3.4)
# ground: bottom plates straight down to trunk at the right
gx=max(RX+2,CX+5*P+4.5)
r('Metal2','gnd',gx,T['gnd'][0],gx+2,CY); cuts('Via2','gnd',gx,T['gnd'][0],gx+2,T['gnd'][1]); ext['gnd']+=[gx,gx+2]
# C3, two units near s3
c3x=gx+5; c3y=CH+1.5
for k in range(2):
    mim('C3_%d'%k,c3x+k*P,c3y,10.73,'s3','gnd')
r('Metal2','gnd',gx+1,c3y+4.5,c3x,c3y+6.5); r('Metal2','gnd',c3x+10.7,c3y+4.5,c3x+P,c3y+6.5); r('Metal3','s3',c3x+10.3,c3y+7.5,c3x+P+.4,c3y+9)
sx=c3x+2*P-1.0
r('Metal3','s3',c3x+P+10.3,c3y+7.5,sx+1.2,c3y+9); r('Metal2','s3',sx,T['s3'][0],sx+1.2,c3y+9); cuts('Via2','s3',sx,c3y+7.5,sx+1.2,c3y+9); cuts('Via2','s3',sx,T['s3'][0],sx+1.2,T['s3'][1]); ext['s3']+=[sx,sx+1.2]
# trunks and pins
PIN={}
for n,(a,b) in T.items():
    x0,x1=min(ext[n])-.1,max(ext[n])+.1
    if n in('in','vbn','vdd','vc'): x0=-7
    if n in('out','gnd'): x1=max(x1,sx+3.0)
    if n=='gnd': x0=-7
    r('Metal3',n,x0,a,x1,b)
    if n in('in','vbn','vdd','vc','gnd'): PIN[n]=(-7,a,-6,b)
    if n=='out': PIN[n]=(x1-1,a,x1,b)
# ---- offline check: connectivity and spacing
L=['Metal1','Metal2','Metal3','Poly']; S={'Metal1':.18,'Metal2':.2,'Metal3':.2,'Poly':.12}
A=R+[(l,n)+b for _,_,n,l,b in dev]
bad=0; par=list(range(len(A)))
def f(i):
    while par[i]!=i: par[i]=par[par[i]]; i=par[i]
    return i
by=collections.defaultdict(list)
for i,a in enumerate(A): by[a[0]].append(i)
def hit(a,b,s=0): return a[2]<b[4]+s-1e-6 and b[2]<a[4]+s-1e-6 and a[3]<b[5]+s-1e-6 and b[3]<a[5]+s-1e-6
def dist(a,b):
    dx=max(a[2]-b[4],b[2]-a[4],0);dy=max(a[3]-b[5],b[3]-a[5],0);return (dx*dx+dy*dy)**.5
for l in L:
    for i,j in itertools.combinations(by[l],2):
        a,b=A[i],A[j]
        if a[1]==b[1]:
            if hit(a,b,.001): par[f(i)]=f(j)
        elif hit(a,b,S[l]) and dist(a,b)<S[l]-1e-6: bad+=1; print('SPACE',l,a[1:],b[1:]) if bad<25 else 0
for c,(u,v) in {'Via1':('Metal1','Metal2'),'Via2':('Metal2','Metal3'),'Cont':('Poly','Metal1')}.items():
    for i in by[c]:
        for l in (u,v):
            ok=0
            for j in by[l]:
                if hit(A[i],A[j]):
                    if A[i][1]!=A[j][1]: bad+=1; print('VIASHORT',A[i],A[j])
                    else: par[f(i)]=f(j); ok=1
            if not ok and not(c=='Cont' and A[i][1]=='gnd'): bad+=1; print('VIAOPEN',A[i])
comp=collections.defaultdict(set)
for i,a in enumerate(A):
    if a[0] in L: comp[a[1]].add(f(i))
print('components per net',{n:len(c) for n,c in comp.items()},'violations',bad)
bx=[min(a[2] for a in A),min(a[3] for a in A),max(a[4] for a in A),max(a[5] for a in A)]
print('size',bx,len(R),'rects',len(I),'instances')
# ---- emit SKILL
o=['procedure(tlR(l b) dbCreateRect(tlcv list(l "drawing") b))',
'procedure(tlI(n c x y pr) let((m) m=dbOpenCellViewByType("gpdk090" c "layout") dbCreateParamInst(tlcv m n list(x y) "R0" 1 pr)))',
'procedure(tlP(n b) let((q w) q=dbCreateRect(tlcv list("Metal3" "drawing") b) w=dbMakeNet(tlcv n) dbCreateTerm(w n "inputOutput") dbCreatePin(w q n) dbCreateLabel(tlcv list("Metal3" "label") centerBox(b) n "centerCenter" "R0" "roman" 0.8)))',
'tlcv=dbOpenCellViewByType("IMCD_PROJ" "TIA_NOISELESS_LAY" "layout" "maskLayout" "w")']
for n,c,x,y,p in I: o.append('tlI("%s" "%s" %g %g list(%s))'%(n,c,g(x),g(y),' '.join('list("%s" "%s" %s)'%(a,b,('%d'%v if b=='int' else '%.4f'%v if a=='fingers' else '%.5ge-6'%v)) for a,b,v in p)))
grp=collections.defaultdict(list)
for a in R: grp[a[0]].append(a[2:])
for l,bs in grp.items():
    for i in range(0,len(bs),40): o.append('foreach(b list(%s) tlR("%s" b))'%(' '.join('list(%g:%g %g:%g)'%b for b in bs[i:i+40]),l))
for n,b in PIN.items(): o.append('tlP("%s" list(%g:%g %g:%g))'%((n,)+tuple(map(g,b))))
TX=[('Mdn',span['Mdn'][0]+1,-3.2,.6),('Mb',7,-3.2,.8),('M1',14.5,-3.2,.8),('M2',22,-3.2,.8),('M3',30.5,-3.2,.8),('Mr3',37,-3.2,.8),
 ('Rf 100k',26,Y+7,2),('R1',R1X+.7,Y+4,.8),('R2',R1X+7,Y+4,.8),('R3',R1X+13,Y+4,.8),('C3',c3x+12,c3y+13,2),('Cbn 2p',CX+12,CY+8*P,3),('Cf 10p',CX+98,CY+8*P,4)]
for n,x,y,h in TX: o.append('dbCreateLabel(tlcv list("text" "drawing") %g:%g "%s" "centerCenter" "R0" "roman" %g)'%(g(x),g(y),n,h))
o.append('printf("LAYOUT insts %d shapes %d bbox %L saved %L\\n" length(tlcv~>instances) length(tlcv~>shapes) tlcv~>bBox dbSave(tlcv))'); o.append('dbClose(tlcv)'); o.append('exit()')
open('lay.il','w').write('\n'.join(o)+'\n'); import os; print(os.path.getsize('lay.il'),max(map(len,o)))
import json; json.dump([R,dev,PIN],open('geo.json','w'))
