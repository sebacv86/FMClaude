from pathlib import Path
import numpy as np
import xml.etree.ElementTree as ET
world=ET.parse("pitch.xml")
assert len(world.findall('.//freejoint'))==2 and not world.findall('.//equality')
ys=[]
for name in ['blue','red']:
 data=np.loadtxt(name+'.csv',delimiter=',')
 t=data[:,0]
 b=data[:,1:].reshape(len(t),14,7)
 assert len(t)==1101 and np.isfinite(b).all()
 assert np.allclose(np.linalg.norm(b[:,:,3:],axis=-1),1,atol=2e-5)
 logs=Path(name+'.log').read_text().splitlines()
 hit,=[line.split() for line in logs if line.startswith('CONTACT')]
 assert hit[2]=='foot0-1'
 k=np.searchsorted(t,float(hit[1]))
 ball=b[:,0,:2]
 incoming=(ball[k-1]-ball[k-11])/.05
 outgoing=(ball[k+11]-ball[k+1])/.05
 assert incoming[1]>.6 and outgoing[0]>4.
 ys.append(b[k,4,1])
 hip=b[:,1,:]
 assert hip[:,2].min()>.74
 u,g,vx,vy=np.loadtxt(name+'_support.csv',delimiter=',').T
 speed=np.hypot(vx,vy)
 flight=np.where(np.diff(np.r_[0,g==0,0]))[0].reshape(-1,2)
 durations=np.diff(flight,axis=1).flatten()*.5
 assert sum(durations>=10)>=4
 assert speed.max()>1.7 and speed[-1]<.1
 angle=np.degrees(2*np.arctan2(hip[:,6],hip[:,3]))
 assert angle[0]-angle[-1]>30
 print(name,'max m/s',speed.max(),'mean braking window',speed[(u>3.8)&(u<4.2)].mean(),'final',speed[-1])
 print('rotation',angle[0]-angle[-1],'flight ms',durations[durations>=5])
 print('ball m/s',np.linalg.norm(incoming),np.linalg.norm(outgoing),'foot y',ys[-1])
assert ys[1]-ys[0]>.4
print('support adjustment',ys[1]-ys[0])
