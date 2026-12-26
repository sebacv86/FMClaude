import numpy as np
from pathlib import Path
import xml.etree.ElementTree as ET
world=ET.parse("pitch.xml")
assert len(world.findall('.//freejoint'))==3 and not world.findall('.//equality')
data=np.loadtxt('motion.csv',delimiter=',')
t=data[:,0]
bodies=data[:,1:].reshape(len(t),27,7)
assert np.isfinite(data).all()
assert np.allclose(np.linalg.norm(bodies[:,:,3:],axis=-1),1,atol=2e-5)
events=[line.split() for line in Path("contacts.log").read_text().splitlines() if line.startswith("CONTACT")]
assert [e[2] for e in events]==['foot0-1','foot1-1','foot0-1']
x=bodies[:,0,0]
assert np.ptp(x[t<2.65])<1e-6
for i,(_,when,foot) in enumerate(events):
 k=np.searchsorted(t,float(when))
 v=(x[k+10]-x[k+1])/.045
 assert (-1)**i *v >.4
 print('Impact',when,foot,'vx after',round(v,2))
for i in range(2):
 base=1+i*13
 hip=bodies[:,base,:3]
 advance=(hip[-1,0]-hip[0,0])*(-1)**i
 assert advance>.68 and hip[:,2].min()>.87
 print('Player',i,'advance',round(advance,3),'hip height',hip[:,2].min(),hip[:,2].max())
 for index in (3,6):
  foot=bodies[:,base+index]
  lifted=foot[:,2]>.11
  assert np.count_nonzero(np.diff(lifted.astype(int))==1)==2
  assert abs(foot[-1,2]-.083)<.002
  print('Ankle max height',foot[:,2].max())
