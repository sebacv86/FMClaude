import {Vector3 as V} from 'three'
export const dt=.001,r=.11,goal=-20,post=.06,half=3.66+post,bar=2.44+post
const up=new V(0,1,0), mass=.43, inertia=2*mass*r*r/3
export class Ball {
 constructor(speed,pitch,yaw,spin){
  const a=pitch*Math.PI/180,b=yaw*Math.PI/180
  this.p=new V(0,r,0)
  this.v=new V(Math.sin(b)*Math.cos(a),Math.sin(a),-Math.cos(b)*Math.cos(a)).multiplyScalar(speed/3.6)
  this.w=new V(0,-spin*2*Math.PI,0)
  this.ticks=0;this.scored=false;this.hits=0;this.bounces=0
 }
 contact(n,depth,e,mu){
  this.p.addScaledVector(n,depth)
  const vn=this.v.dot(n)
  if(vn>=0)return
  const j=-(1+e)*vn*mass
  this.v.addScaledVector(n,j/mass)
  // Tangential impulse limited by Coulomb friction and the impulse to stop slip.
  const arm=n.clone().multiplyScalar(-r)
  const slip=this.w.clone().cross(arm).add(this.v)
  slip.addScaledVector(n,-slip.dot(n))
  const impulse=slip.multiplyScalar(-1/(1/mass+r*r/inertia)).clampLength(0,mu*j)
  this.v.addScaledVector(impulse,1/mass)
  this.w.addScaledVector(arm.cross(impulse),1/inertia)
 }
 step(){
  const {p,v,w}=this
  const drag=.5*1.225*Math.PI*r*r/mass
  const lift=w.clone().cross(v).multiplyScalar(.55*drag*r).clampLength(0,.32*drag*v.lengthSq())
  v.multiplyScalar(1-.24*drag*v.length()*dt).addScaledVector(lift,dt)
  v.y-=9.81*dt
  w.multiplyScalar(Math.exp(-.12*dt))
  p.addScaledVector(v,dt)
  if(Math.abs(p.z-goal)<r+post){
   const clamp=(x,l,h)=>Math.max(l,Math.min(x,h))
   for(const c of [new V(-half,clamp(p.y,0,bar),goal),new V(half,clamp(p.y,0,bar),goal),new V(clamp(p.x,-half,half),bar,goal)]){
    const n=p.clone().sub(c), depth=r+post-n.length()
    if(depth>0){
     if(v.dot(n)<0)this.hits++
     this.contact(n.normalize(),depth,.72,.28)
    }
   }
  }
  if(p.y<=r){
   const bounce=v.y<-.35
   if(bounce)this.bounces++
   this.contact(up,r-p.y,bounce?.59:0,.55)
   if(!bounce){
    const factor=Math.max(0,1-.85*dt/Math.max(.00001,v.length()))
    v.multiplyScalar(factor);w.x*=factor;w.z*=factor;w.y*=.996
   }
  }
  if(!this.crossed && p.z<goal-r-.06){
   this.crossed=true
   this.scored=Math.abs(p.x)<=3.66-r && p.y<=2.44-r
  }
  this.ticks++
 }
}
