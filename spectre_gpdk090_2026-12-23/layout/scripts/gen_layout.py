import math
R=[];I=[];X={};S={}
def g(v): return round(math.floor(v/.005+.5)*.005,3)
def r(l,n,a,b,c,d):
    q=(g(min(a,c)),g(min(b,d)),g(max(a,c)),g(max(b,d)));R.append((l,n)+q);return q
def cuts(l,n,a,b,c,d,e=.06,f=None):
    if f is None: f=e
    s,p={'Via1':(.14,.34),'Via2':(.14,.34),'Cont':(.12,.28)}[l]
    nx=int((c-a-2*e-s)/p+1e-6)+1;ny=int((d-b-2*f-s)/p+1e-6)+1
    x=g((a+c-(nx-1)*p-s)/2);y=g((b+d-(ny-1)*p-s)/2)
    for i in range(nx):
        for j in range(ny): r(l,n,x+i*p,y+j*p,x+i*p+s,y+j*p+s)
N=[('in',.8),('x',.8),('out',.8),('s3',.8),('gnd',2.4),('vdd',2.4),('vbf',.8),('vbn',.8),('vc',.8)]
T={};y=5.
for n,w in N: T[n]=(g(y),g(y+w));y+=w+.8;X[n]=[]
CH=y
def drop(n,m,xc,w=.6):
    t,u=T[n];a=xc-w/2;c=xc+w/2
    cuts('Via1',n,a,m[1],c,m[3],.06,.03)
    if m[3]<t: r('Metal2',n,a,m[1]-.1,c,u)
    else: r('Metal2',n,a,t,c,m[3]+.1)
    cuts('Via2',n,a,t,c,u);X[n]+=[a,c]
def nmos(nm,x,fw,l,nf,d,gt,s,dt=0):
    p=l+.32;I.append((nm,'nmos1v',x,0,[('fw',fw),('l',l),('fingers',nf)]))
    c=lambda k:x+k*p-.16
    for k in range(nf+1):
        if k%2: r('Metal1',d,c(k)-.06,-.6,c(k)+.06,fw)
        else: r('Metal1',s,c(k)-.06,0,c(k)+.06,fw+.6)
    xl=x-.22;xr=c(nf)+.06
    sb=r('Metal1',s,xl,fw+.2,max(xr,xl+1.),fw+.6);db=r('Metal1',d,c(1)-.06,-.6,xr+1.6,-.2)
    pr=x+(nf-1)*p+l
    for k in range(nf): r('Poly',gt,x+k*p,-1.2,x+k*p+l,-.1)
    r('Poly',gt,x-1.6,-1.2,pr,-.8);gb=r('Metal1',gt,x-1.6,-1.15,pr,-.85)
    cuts('Cont',gt,x-1.6,-1.2,pr,-.8,.08,.14)
    drop(gt,gb,x-1.2);drop(d,db,xr+1.2)
    for i in range(max(1,int((xr-xl-.8)/1.)+1)):
        q=xl+.4+i
        if dt and i%2:
            if q-.3>c(1): drop(d,db,q)
        else: drop(s,sb,q)
    S[nm]=x-1.6;return xr+1.6
xs=0
for a in [('Mdn',1.,.2,1,'vbn','vbn','gnd'),('Mb',1.08,.2,8,'in','vbf','gnd'),('M1',1.975,.1,5,'out','x','in'),('M2',1.98,.1,14,'x','in','gnd',1),('M3',1.65,.1,4,'x','out','s3'),('Mr3',2.065,.1,8,'s3','vc','gnd')]:
    xs=nmos(a[0],xs+1.6,*a[1:])+.9
A=-1.2;C=xs+.3
def tb(a,b,c,d):
    for l,e in ('Oxide',0),('Metal1',0),('Pimp',.08),('PWdummy',.04): r(l,'gnd',a-e,b-e,c+e,d+e)
    cuts('Cont','gnd',a,b,c,d,[.5,.14][c-a<.5],[.5,.14][d-b<.5])
tb(A,-2.2,C,-1.8);tb(A,3.2,C,3.6);tb(A,-2.2,A+.4,3.6);tb(C-.4,-2.2,C,3.6)
drop('gnd',(0,3.2,0,3.6),A+.3);drop('gnd',(0,3.2,0,3.6),C-.3)
Y=CH+1.2
def res(nm,c,x,w,l,p,m,k=1):
    I.append((nm,c,x,Y,[('segW',w),('segL',l),('segments',k)]));Q=x+(k-1)*(w+.6)
    drop(p,r('Metal1',p,x,Y-.65,x+w,Y-.25),x+w/2)
    drop(m,r('Metal1',m,Q,Y+l+.25,Q+w+1.6,Y+l+.65),Q+w+1.2);return Q+w+3.1
q=R1=res('Rf','resnsppoly',1.,1.5,15.,'vbn','vbf',25)
q=res('R1','resnsppoly',q,.8,5.035,'out','vdd')
q=res('R2','resnsnpoly',q,1.5,4.545,'x','vdd')
q=res('R3','resnsnpoly',q,2.,8.5,'s3','gnd')
P=14.1;CX=.5;CY=Y+21.5
def mim(nm,x,y,w,n):
    I.append((nm,'mimcap',x,y,[('w',w),('l',w)]))
    r('Metal3',n,x+.2,y+.2,x+w-.2,y+w-.2);r('Metal2','gnd',x-.3,y-.3,x+w+.3,y+w+.3)
W=10.98
for i in range(12):
    for j in range(8):
        n=['vbf','vbn'][i<2];x=CX+i*P;y=CY+j*P;mim('C%s_%d_%d'%(['f','bn'][i<2],i,j),x,y,W,n)
        if i<11: r('Metal2','gnd',x+W,y+4.5,x+P,y+6.5)
        if i<11 and i!=1: r('Metal3',n,x+W-.4,y+7.5,x+P+.4,y+9)
        if j<7: r('Metal2','gnd',x+4.5,y+W,x+6.5,y+P);r('Metal3',n,x+7.5,y+W-.4,x+9,y+P+.4)
def cd(n,xc,t):
    r('Metal2',n,xc-.6,T[n][0],xc+.6,t);cuts('Via2',n,xc-.6,t-1.2,xc+.6,t);cuts('Via2',n,xc-.6,T[n][0],xc+.6,T[n][1]);X[n]+=[xc-.6,xc+.6]
r('Metal3','vbn',-2.2,CY+5,CX+.6,CY+6.2);r('Metal3','vbn',-2.2,CY-2.4,-1,CY+6.2);cd('vbn',-1.6,CY-1.2)
v=CX+2*P+1;r('Metal3','vbf',v,CY-4.6,v+1.2,CY+.6);r('Metal3','vbf',-4.6,CY-4.6,v+1.2,CY-3.4);cd('vbf',-4.,CY-3.4)
G=max(q+.5,CX+5*P+4.5)
r('Metal2','gnd',G,T['gnd'][0],G+2,CY);cuts('Via2','gnd',G,T['gnd'][0],G+2,T['gnd'][1]);X['gnd']+=[G,G+2]
c=G+5;y=CH+1.5;s=c+2*P-.5
for k in 0,1: mim('C3_%d'%k,c+k*P,y,10.73,'s3')
r('Metal2','gnd',G+1,y+4.5,c,y+6.5);r('Metal2','gnd',c+10.7,y+4.5,c+P,y+6.5);r('Metal3','s3',c+10.3,y+7.5,c+P+.4,y+9)
r('Metal3','s3',c+P+10.3,y+7.5,s+1.2,y+9);r('Metal2','s3',s,T['s3'][0],s+1.2,y+9);cuts('Via2','s3',s,y+7.5,s+1.2,y+9);cuts('Via2','s3',s,T['s3'][0],s+1.2,T['s3'][1]);X['s3']+=[s,s+1.2]
PIN=[]
for n,w in N:
    a,b=T[n];x0=min(X[n])-.1;x1=max(X[n])+.1
    if n in('in','vbn','vdd','vc','gnd'): x0=-7;PIN.append((n,-7,a,-6,b))
    if n=='gnd': x1=s+3
    if n=='out': x1+=2
    if n=='out': PIN.append((n,x1-1,a,x1,b))
    r('Metal3',n,x0,a,x1,b)
TX=[('Mdn',1,-3.2,.6),('Mb',7,-3.2,.8),('M1',14.5,-3.2,.8),('M2',22,-3.2,.8),('M3',30.5,-3.2,.8),('Mr3',37,-3.2,.8),('Rf 100k',26,Y+7,2),('R1',R1+.7,Y+4,.8),('R2',R1+5,Y+4,.8),('R3',R1+10,Y+4,.8),('C3',c+12,y+13,2),('Cbn 2p',CX+12,CY+8*P,3),('Cf 10p',CX+98,CY+8*P,4)]
def main():
    o=['L=dbOpenCellViewByType("IMCD_PROJ" "TIA_NOISELESS_LAY" "layout" "maskLayout" "w")',
'procedure(D(l b) dbCreateRect(L list(l "drawing") b))',
'procedure(V(n c p r) dbCreateParamInst(L dbOpenCellViewByType("gpdk090" c "layout") n p "R0" 1 r))',
'procedure(Z(n b) let((w) w=dbMakeNet(L n) dbCreateTerm(w n "inputOutput") dbCreatePin(w dbCreateRect(L list("Metal3" "drawing") b) n) dbCreateLabel(L list("Metal3" "label") centerBox(b) n "centerCenter" "R0" "roman" 0.8)))']
    for n,c,x,y,p in I:
        o.append('V("%s" "%s" %g:%g list(%s))'%(n,c,g(x),g(y),' '.join([k=='segments' and 'list("segments" "int" %d)'%v or k=='fingers' and 'list("fingers" "float" %d.0)'%v or 'list("%s" "float" %.4fe-6)'%(k,v) for k,v in p])))
    for a in R: o.append('D("%s" list(%g:%g %g:%g))'%((a[0],)+a[2:]))
    for a in PIN: o.append('Z("%s" list(%g:%g %g:%g))'%((a[0],)+tuple(map(g,a[1:]))))
    for t in TX: o.append('dbCreateLabel(L list("text" "drawing") %g:%g "%s" "centerCenter" "R0" "roman" %g)'%(g(t[1]),g(t[2]),t[0],t[3]))
    o.append('printf("LAYOUT insts %d shapes %d bbox %L saved %L\\n" length(L~>instances) length(L~>shapes) L~>bBox dbSave(L))');o.append('exit()')
    open('lay.il','w').write('\n'.join(o)+'\n')
main()
