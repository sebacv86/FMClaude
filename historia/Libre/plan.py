import os
os.environ['MUJOCO_GL']='disable'
import mujoco as mj, numpy as np
from scipy.linalg import solve_banded
from pathlib import Path
axes=['1 0 0','0 1 0','0 0 1']
def joint(i,l,h):
 return f'<joint axis="{axes[i]}" range="{l} {h}" />'
def body(name,pos,spec,geom):
 return f'<body name="{name}" pos="{pos}">'+''.join(joint(*j) for j in spec)+geom
def cap(to,r,m):
 return f'<geom type="capsule" fromto="0 0 0 {to}" size="{r}" mass="{m}"/>'
def player(n,x=0,y=0,rot=0):
 b=f'<body name="hip{n}" pos="{x} {y} 0" euler="0 0 {rot}"><freejoint/><geom type="box" size=".09 .145 .081" mass="10"/>'
 for s in [1,-1]:
  b+=body(f'thigh{n}{s}',f'0 {s*.095} 0',[(0,-.65,.65),(1,-2,1)],cap('0 0 -.435',.072,7.5))
  b+=body(f'shin{n}{s}','0 0 -.435',[(1,0,2.45)],cap('0 0 -.36',.048,3.65))
  b+=body(f'foot{n}{s}','0 0 -.435',[(1,-.83,.93),(0,-.53,.53)],f'<geom name="boot{n}{s}" type="box" pos=".052 0 -.032" size=".138 .055 .051" mass="1.1" friction="1.25 .01 .001"/>')
  b+='</body>'*3
 b+=body(f'torso{n}','0 0 .092',[(1,-.4,.55),(2,-.65,.65)],'<geom type="box" pos="0 0 .208" size=".105 .162 .205" mass="27"/>')
 b+=body(f'head{n}','0 0 .45',[(1,-.55,.8)],'<geom type="ellipsoid" pos=".017 0 .124" size=".103 .081 .121" mass="5.4"/>')+'</body>'
 for s in [1,-1]:
  b+=body(f'arm{n}{s}',f'0 {s*.203} .36',[(0,-1.6,1.6),(1,-2.5,1.2)],cap('0 0 -.294',.05,2.05))
  b+=body(f'elbow{n}{s}','0 0 -.294',[(1,-2.5,0)],cap('0 0 -.36',.043,1.72))+'</body></body>'
 return b+'</body></body>'
header="""<mujoco><compiler angle="radian"/><option timestep=".0005" integrator="implicitfast" cone="elliptic" impratio="10"/>
<default><joint armature=".035" damping="1"/><geom solref=".004 1" solimp=".96 .99 .001"/></default><worldbody>
<geom type="plane" size="20 20 .1" friction="1.1 .004 .001"/>"""
ball="""<body name="ball" pos="-1.57 0 .11"><freejoint/><inertial pos="0 0 0" mass=".43" diaginertia=".00347 .00347 .00347"/><geom name="ball" type="sphere" size=".11" priority="1" solref=".002 .38" friction=".56 .002 .003" condim="6"/></body>"""
Path("pitch.xml").write_text(header+ball+player(0,-2.6,.095)+player(1,2.6,-.095,np.pi)+'</worldbody></mujoco>')
m=mj.MjModel.from_xml_string(header+player(0)+'</worldbody></mujoco>')
d=mj.MjData(m)
dt=.005
t=np.arange(0,5,dt)
def ease(a,b):
 u=np.clip((t-a)/(b-a),0,1)
 return u**3*(10+u*(-15+6*u))
# Left, right, left, strike with right.
steps=[(.69,1.06,.20),(1.22,1.60,.42),(1.76,2.14,.68),(2.32,3.05,.81)]
x=np.zeros((2,len(t)));z=x.copy()
left=np.full(len(t),.5)
for j,(a,b,target) in enumerate(steps):
 i=j%2
 x[i]+=(target-x[i,-1])*ease(a,b)
 z[i]+=.061*np.sin(np.pi*np.clip((t-a)/(b-a),0,1))**2
 left+=(-.5 if j==0 else (-1)**(j+1))*ease(a-(.36 if not j else .16),a)
left-=.5*ease(3.05,3.38)
x[1]=.42*ease(1.22,1.60)-.085*ease(2.32,2.50)+.635*ease(2.50,2.78)-.16*ease(2.78,3.05)
z[1]=.061*np.sin(np.pi*np.clip((t-1.22)/.38,0,1))**2+.127*ease(2.32,2.50)-.099*ease(2.50,2.66)+.096*ease(2.66,2.80)-.124*ease(2.80,3.05)
cop=np.stack([x[0]*left+x[1]*(1-left)+.041,.095*(2*left-1)],1)
q=np.zeros((len(t),m.nq));q[:,3]=1
q[:,2]=.907+.009*np.sum(z,0)/.061*(1-.85*ease(2.14,2.32))
q[:,17]=.116+.088*ease(2.1,2.4)-.12*ease(2.45,2.8)+.032*ease(2.86,3.22)
q[:,18]=.28*(x[0]-x[1]);q[:,19]=.22
for i,s in enumerate([1,-1]):
 q[:,20+3*i]=s*(.21+.32*(ease(2.18,2.56)-ease(2.79,3.26)))
 q[:,21+3*i]=.26+s*.92*(x[0]-x[1])
 q[:,22+3*i]=-.68
# Solve (1 - h/g * d²/dt²) correction with zero endpoint velocities.
k=.101/dt**2
A=np.full((3,len(t)),-k);A[1]=1+2*k;A[1,[0,-1]]=1+k
q[:,:2]=solve_banded((1,1),A,cop)
def grad(y):return np.gradient(y,dt,axis=0)
for it in range(8):
 for i,s in enumerate([1,-1]):
  h=q[:,2]-.083-z[i]
  dx=x[i]-q[:,0]
  r=np.arctan2(-q[:,1],h)
  length=np.sqrt(dx**2+h**2+q[:,1]**2)
  knee=2*np.arccos(np.clip(length/.87,0,.9999))
  hip=-np.arcsin(dx/length)-knee/2
  q[:,7+5*i:12+5*i]=np.stack([r,hip,knee,-hip-knee,-r],1)
 v=np.delete(grad(q),3,1);acc=grad(v)
 forces=np.zeros_like(v)
 for j in range(len(t)):
  d.qpos[:]=q[j];d.qvel[:]=v[j];mj.mj_forward(m,d);d.qacc[:]=acc[j]
  mj.mj_rne(m,d,1,forces[j])
  if it==7:
   F=forces[j,:3].copy()
   yaw=forces[j,5]-np.cross(np.r_[cop[j]-q[j,:2],-q[j,2]],F)[2]
   for i,s in enumerate([1,-1]):
    w=left[j] if not i else 1-left[j]
    mj.mj_applyFT(m,d,-F*w,np.array([0,0,-yaw*w]),np.array([x[i,j]+.041,s*.095,0]),m.body(f'foot0{s}').id,forces[j])
 if it==7:break
 err=q[:,:2]-cop+np.stack([-forces[:,4],forces[:,3]],1)/forces[:,2,None]-q[:,2:3]*forces[:,:2]/forces[:,2,None]
 err*=forces[:,2,None]/735
 print(it,length.max(),abs(err).max(),forces[:,2].min(),forces[:,2].max())
 if it!=7:q[:,:2]-=.82*solve_banded((1,1),A,err)
np.savetxt('plan.txt',np.column_stack([q,v,forces[:,6:]+v[:,6:],left]),fmt='%.10g')
