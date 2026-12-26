import numpy as np

def load(name):
    a=np.loadtxt(name+'.csv',delimiter=',')
    assert np.isfinite(a).all()
    return a

ball,control,release,run=map(load,['ball','control','release','run'])
assert len(ball)==21600 and np.allclose(np.diff(ball[:,0]),.0005)
hits=np.flatnonzero(ball[:,14])
assert len(hits)==14 and np.diff(hits).min()>1000
assert np.max(np.abs(control[:,1:3]))<1e-5
assert np.array_equal(release[:7500],ball[:7500])
assert np.count_nonzero(release[:,14])==5 and 16<release[-1,1]<18
shot=hits[-1]
assert ball[shot-1,1]>=30
assert np.ptp(ball[:shot,2])>5
assert np.max(run[:900,99])>19 and np.min(run[1100:1350,99])<8 and run[1770,99]>16
goal=np.flatnonzero(ball[:,1]>42.17)[0]
assert abs(ball[goal,2])<3.55 and .11<=ball[goal,3]<2.33 and ball[-1,-1]==1
assert np.max(np.linalg.norm(np.diff(ball[:,1:4],axis=0),axis=1))<.014
print("Contacts",ball[hits,0]-.0005)
print("Advance, path length",ball[shot-1,1],np.linalg.norm(np.diff(ball[:shot,1:3],axis=0),axis=1).sum())
print("Sprint, braking, acceleration in km/h",run[:900,99].max(),run[1100:1350,99].min(),run[1500:1820,99].max())
print("Shot km/h",np.linalg.norm(ball[shot,8:11])*3.6)
print("Goal t x y z",ball[goal,:4])
print("Control displacement, release x",np.max(abs(control[:,1])),release[-1,1])
