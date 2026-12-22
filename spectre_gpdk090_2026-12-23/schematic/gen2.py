def s(v): return '"%s"'%v
def pt(x,y): return '%g:%g'%(x,y)
def mp(w,l):
    a='%.4gp'%(0.2*w); p='%.4gu'%(2*w+0.4)
    return 'MP("%su" "%sn" "%s" "%s")'%(w,l,a,p)
def mos(n,w,l,term,x,y,ro='R0'): return '%s=N("%s" "gpdk090" "nmos1v" "%s" %s "%s" %s)'%(n,n,term,pt(x,y),ro,mp(w,l))
def two(n,cell,k,v,x,y,term='PLUS',ro='R0',extra=''):
    return '%s=N("%s" "analogLib" "%s" "%s" %s "%s" list(list("%s" "string" "%s")%s))'%(n,n,cell,term,pt(x,y),ro,k,v,extra)
P=lambda i,t:'Q(%s "%s")'%(i,t)
def W(*a): return 'W(%s)'%' '.join(pt(*p) if isinstance(p,tuple) else p for p in a)
def L(w,x,y,n): return 'Lb(%s %s "%s")'%(W(*w),pt(x,y),n)
C=[]
# devices, placed by pin position
C+=[two('Vdd','vdc','vdc','1',.5,5.25), two('Ibn','idc','idc','20u',3,5.25),
 mos('Mdn',1,200,'D',3,3.375), two('Cbn','cap','c','2p',1.75,3.375),
 two('Rf','res','r','100k',4.25,3.375), two('Cf','cap','c','10p',4.625,2.375,ro='R90'),
 two('R1','res','r','2.5185k',6,5.25), two('R2','res','r','302.9',9.375,5.25),
 mos('M1',9.87,100,'D',6,3,'MY'), mos('Mb',8.629,200,'D',6,1.625),
 two('Iin','idc','idc','0',7,1.75,'MINUS','R180',' list("acm" "string" "1")'),
 two('Cpd','cap','c','450f',7.75,1.75), mos('M2',27.7,100,'G',8.75,2.375),
 two('CL','cap','c','50f',13,3.375), mos('M3',6.595,100,'G',11.5,2.25),
 two('R3','res','r','425.16',11.75,1.25), two('C3','cap','c','238.81f',12.75,1.25),
 mos('Mr3',16.51,100,'D',13.75,1.25), two('Vc','vdc','vdc','100m',.5,1.5)]
# supply rail
C+=[L([(.5,6),(3,6)],1,6,'vdd'), W((3,6),(6,6)), W((6,6),(9.375,6))]
for i,x in [('Vdd',.5),('Ibn',3),('R1',6),('R2',9.375)]: C.append(W(P(i,'PLUS'),(x,6)))
# bias diode and RC filter
C+=[L([(3,3.75),(4.25,3.75)],3.5,3.75,'vbn'), W((3,3.5),(2.5,3.5)), W((2.5,3.5),(1.75,3.5)),
 W((1.75,3.5),P('Cbn','PLUS')), W(P('Ibn','MINUS'),(3,3.75)), W((3,3.75),(3,3.5)), W((3,3.5),P('Mdn','D')),
 W(P('Mdn','G'),(2.5,3.1875),(2.5,3.5)), W((4.25,3.75),P('Rf','PLUS')),
 W(P('Rf','MINUS'),(4.25,2.375)), W((4.25,2.375),P('Cf','PLUS')),
 L([(4.25,2.375),(4.25,1.4375),P('Mb','G')],4.5,1.4375,'vbf')]
# signal path
C+=[W(P('R1','MINUS'),(6,3.75)), W((6,3.75),P('M1','D')),
 L([(6,3.75),(11,3.75)],7,3.75,'out'), W((11,3.75),(13,3.75)), W((13,3.75),(13.5,3.75)), 'schCreatePin(cv dbOpenCellViewByType("basic" "opin" "symbol") "out" "output" nil 13.5:3.75 "R0")', W((13,3.75),P('CL','PLUS')),
 W(P('M1','S'),(6,2.125)), W((6,2.125),P('Mb','D')),
 L([(6,2.125),(7,2.125)],6.25,2.125,'in'), W((7,2.125),(7.75,2.125)), W((7,2.125),P('Iin','MINUS')),
 W((7.75,2.125),P('Cpd','PLUS')), W((7.75,2.125),(8.5,2.125),(8.5,2.375),P('M2','G')),
 L([P('M1','G'),(9,2.8125)],7.5,2.8125,'x'), W((9,2.8125),(9.375,2.8125)), W((9.375,2.8125),(11.75,2.8125)),
 W(P('R2','MINUS'),(9.375,2.8125)), W((9,2.8125),P('M2','D')), W((11.75,2.8125),P('M3','D')),
 W((11,3.75),(11,2.25),P('M3','G')),
 W(P('M3','S'),(11.75,1.625)), L([(11.75,1.625),(12.75,1.625)],12,1.625,'s3'), W((12.75,1.625),(13.75,1.625)),
 W((11.75,1.625),P('R3','PLUS')), W((12.75,1.625),P('C3','PLUS')), W((13.75,1.625),P('Mr3','D')),
 L([P('Mr3','G'),(13.25,1.0625),(13.25,.5)],13.25,.625,'vc'), L([P('Vc','PLUS'),(.5,1.875)],.5,1.75,'vc')]
# grounds
for i in ['Mdn','Mb','M2','Mr3']: C+=[W(P(i,'B'),P(i,'S')), 'G(%s)'%P(i,'S')]
for i in ['Vdd','Cbn','Iin','Cpd','CL','R3','C3','Vc']:
    C.append('G(%s)'%P(i,'PLUS' if i=='Iin' else 'MINUS'))
C+=['G(Ad(%s .25 0))'%P('Cf','MINUS'), W(P('Cf','MINUS'),'Ad(%s .25 0)'%P('Cf','MINUS')),
 W(P('M1','B'),(5.625,2.8125)), 'G(list(5.625 2.8125))',
 W(P('M3','B'),(12.25,2.25)), 'G(list(12.25 2.25))']
# netlist check: terminal order per device type
E={'Vdd':'vdd gnd!','Vc':'vc gnd!','Ibn':'vdd vbn','Iin':'gnd! in','Cbn':'vbn gnd!','Rf':'vbn vbf','Cf':'vbf gnd!',
 'R1':'vdd out','R2':'vdd x','Cpd':'in gnd!','CL':'out gnd!','R3':'s3 gnd!','C3':'s3 gnd!'}
M={'Mdn':'vbn vbn gnd!','Mb':'in vbf gnd!','M1':'out x in','M2':'x in gnd!','M3':'x out s3','Mr3':'s3 vc gnd!'}
for n,v in E.items():
    a,b=v.split(); C.append('K(%s "PLUS" "%s") K(%s "MINUS" "%s")'%(n,a,n,b))
for n,v in M.items():
    d,g,so=v.split(); C.append('K(%s "D" "%s") K(%s "G" "%s") K(%s "S" "%s") K(%s "B" "gnd!")'%(n,d,n,g,n,so,n))
pre=('cv=dbOpenCellViewByType("IMCD_PROJ" "TIA_NOISELESS_231226" "schematic" "schematic" "a") '
 'foreach(i cv~>instances dbDeleteObject(i)) while(cv~>shapes dbDeleteObject(car(cv~>shapes))) bad=nil '
 'procedure(Q(i n) dbTransformPoint(centerBox(car(dbFindTermByName(i~>master n)~>pins)~>fig~>bBox) i~>transform)) '
 'procedure(N(nm lib cell tn p ro pr) let((m o) m=dbOpenCellViewByType(lib cell "symbol") o=dbTransformPoint(centerBox(car(dbFindTermByName(m tn)~>pins)~>fig~>bBox) list(0:0 ro)) dbCreateParamInst(cv m nm list(car(p)-car(o) cadr(p)-cadr(o)) ro 1 pr))) '
 'procedure(MP(w l a p) list(list("w" "string" w) list("fw" "string" w) list("l" "string" l) list("fingers" "string" "1") list("m" "string" "1") list("ad" "string" a) list("as" "string" a) list("pd" "string" p) list("ps" "string" p))) '
 'procedure(W(@rest pts) car(schCreateWire(cv "draw" "full" pts 0.0625 0.0625 0.0))) '
 'procedure(Lb(w p nm) schCreateWireLabel(cv w p nm "lowerLeft" "R0" "stick" 0.0625 nil)) '
 'procedure(Ad(p dx dy) list(car(p)+dx cadr(p)+dy)) '
 'procedure(G(p) W(p Ad(p 0 -0.25)) dbCreateInst(cv dbOpenCellViewByType("analogLib" "gnd" "symbol") nil Ad(p 0 -0.25) "R0")) '
 'procedure(K(i tn net) let((z) z=car(setof(q i~>instTerms q~>name==tn)) unless(z && z~>net~>name==net bad=cons(list(i~>name tn z~>net~>name) bad)))) ')
out=pre+" ".join(C)+' r=schCheck(cv) foreach(mapcar q E_ q) ' if False else pre+" ".join(C[:-len(E)-len(M)])+' r=schCheck(cv) '+" ".join(C[-len(E)-len(M):])+' printf("DRAWN %d BAD %L CHECK %L SAVED %L\\n" length(cv~>instances) bad r dbSave(cv))'
assert out.count('(')==out.count(')') and "\n" not in out
open("draw2.il","w").write(out); print(len(out)); print(out)
