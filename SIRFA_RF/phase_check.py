"""Run with KiCad Python. Estimate phase skew of the four SIRFA output pairs."""
import sys,math,re,csv,collections
from pathlib import Path
import pcbnew as pcb
root=Path(__file__).resolve().parent
board=Path(sys.argv[1]) if len(sys.argv)>1 else root/'SIRFA_RF.kicad_pcb'
sys.path.insert(0,str(root.parent/'SIRFA_RF'/'calc'))
sys.argv=[sys.argv[0],'rogers']
from microstrip import disp
b=pcb.LoadBoard(str(board))
polys=collections.defaultdict(list)
for poly in board.read_text(encoding='utf8').split('\n\t(gr_poly')[1:]:
 poly=poly.split('\n\t)')[0]
 if '(layer "F.Mask")' in poly:continue
 name=re.search(r'\(net "([^"]+)"',poly)[1]
 points=[complex(float(x),float(y)) for x,y in re.findall(r'\(xy ([-.0-9]+) ([-.0-9]+)\)',poly)]
 h=len(points)//2
 sections=[((a+c)/2,abs(a-c)) for a,c in zip(points[:h],points[::-1])]
 for (a,w),(c,v) in zip(sections,sections[1:]):
  polys[name].append((a,c-a,w,v))
def xy(z):return complex(*pcb.ToMM(z))
widths=collections.defaultdict(collections.Counter)
for t in b.GetTracks():
 n=t.GetNetname()
 if not ('RF_DIFF' in n or 'RFAUX8' in n or '/Sintetizador/P' in n):continue
 assert t.GetLayer()==pcb.F_Cu and t.GetClass()!='PCB_VIA'
 a=xy(t.GetStart());end=xy(t.GetEnd())
 length=t.GetLength()/1e6
 steps=math.ceil(length/.02)
 if t.GetClass()=='PCB_ARC':
  center=xy(t.GetCenter())
  rad=a-center
  angle=math.copysign(length/abs(rad),((xy(t.GetMid())-center)/rad).imag)
 for k in range(steps):
  f=(k+.5)/steps
  pos=center+rad*complex(math.cos(angle*f),math.sin(angle*f)) if t.GetClass()=='PCB_ARC' else a+(end-a)*f
  w=t.GetWidth()/1e6
  for start,delta,w1,w2 in polys[n]:
   if abs(delta)<1e-8:continue
   u=(pos-start)/delta
   if 0<=u.real<=1 and abs(u.imag*abs(delta))<.012:w=max(w,w1+u.real*(w2-w1))
  widths[n.split('/')[-1]][round(w,4)]+=length/steps
def calc(names,f):
 L=ps=0
 for n in names:
  assert widths[n],n
  for w,l in widths[n].items():
   L+=l
   ps+=l*math.sqrt(disp(w,f,3.48,.51,.035)[1])/.299792458
 return L,ps
rows=[]
for name,low,hi,jp,jn in [('AUX',4,8,None,None),('8',4,8,7,6),('16',8,16,1,2),('32',16,32,12,11)]:
 def nets(s,j):
  return ['Net-(U1-RFAUX8'+s+')','RF_DIFF_BAL_'+s] if not j else ['RF_DIFF_'+name+s,'P%d'%j]
 for f in (low,(low+hi)/2,hi):
  lp,p=calc(nets('P',jp),f);ln,n=calc(nets('N',jn),f)
  rows.append([name,f,*[round(x,6) for x in (lp,ln,lp-ln,p-n,.36*f*(p-n))]])
  print(rows[-1])
with board.with_suffix('.phase.csv').open('w',newline='') as stream:
 w=csv.writer(stream);w.writerow(['pair','GHz','P_mm','N_mm','P_minus_N_mm','phase_delay_P_minus_N_ps','extra_lag_P_deg']);w.writerows(rows)
