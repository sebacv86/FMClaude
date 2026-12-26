import * as T from 'three'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {Ball,dt,r,goal,half,bar} from './physics.mjs'
const $=id=>document.getElementById(id), scene=new T.Scene(),cam=new T.PerspectiveCamera(50,1,.03,320)
const render=new T.WebGLRenderer({antialias:true})
document.body.append(render.domElement)
const orbit=new OrbitControls(cam,render.domElement)
orbit.maxPolarAngle=Math.PI/2-.01
function resize(){
 render.setSize(innerWidth,innerWidth<=620?innerHeight*.76:innerHeight)
 cam.aspect=render.domElement.width/render.domElement.height;cam.updateProjectionMatrix()
}
onresize=resize;resize()
scene.background=new T.Color(0xaad8f4);scene.fog=new T.FogExp2(0xc0dceb,.009)
scene.add(new T.HemisphereLight(0xfffaff,0xb1c0ac,1.85))
const light=new T.DirectionalLight(0xfff2ce,2.05)
light.position.set(-8,12,4);scene.add(light)
function mesh(g,color,x,y,z){
 const m=new T.Mesh(g,new T.MeshStandardMaterial({color,flatShading:true}))
 m.position.set(x,y,z);scene.add(m);return m
}
function box(x,y,z,w,h,d,c=0xffffff){return mesh(new T.BoxGeometry(w,h,d),c,x,y,z)}
for(let i=0;i<28;i++)box(0,-.06,-55+5*i,140,.12,5,i%2?0x348254:0x398b59)
for(const [w,d] of [[68,105],[40.32,16.5],[18.32,5.5]]){
 for(const x of [-w/2,w/2])box(x,.001,goal+d/2,.105,.004,d)
 box(0,.001,goal+d,w,.004,.105)
}
box(0,.001,goal,68,.004,.12)
mesh(new T.CylinderGeometry(.12,.12,.01,24),0xffffff,0,0,-9)
mesh(new T.RingGeometry(9.05,9.15,54,1,.645,Math.PI-1.29),0xffffff,0,.006,-9).rotation.x=-Math.PI/2
for(const end of [goal,85]){
 for(const x of [-half,half])mesh(new T.CylinderGeometry(.06,.06,bar,16),0xffffff,x,bar/2,end)
 mesh(new T.CylinderGeometry(.06,.06,2*half+.1,16),0xffffff,0,bar,end).rotation.z=Math.PI/2
}
for(let i=0;i<22;i++)box((i-10.5)*4, .59,-26,3.97,1.18,.18,i%4===0?0xa7cb48:0x163445)
for(let i=0;i<70;i++){
 const x=i*2-70,z=-33-4*Math.sin(i*3),h=3+2*Math.sin(i*17)
 box(x,1,z,.4,2,.4,0x564b38)
 mesh(new T.ConeGeometry(1.9,h+2,7),[0x246451,0x195847,0x487845][i%3],x,1+h/2,z)
 if(i%4===0)mesh(new T.ConeGeometry(26,26+18*Math.cos(i*4),6),0x628992,x,0,-74)
}
for(const x of [-21,21]){
 box(x,6,-29,.22,12,.22,0x314753)
 box(x,12,-29,3.7,1.8,.25,0x233344)
 for(let i=-2;i<=2;i++)for(let j of [-.38,.38])box(x+i*.68,12+j,-28.84,.55,.55,.1)
}
// Batch static geometry by material to reduce draw calls.
const batches=new Map()
for(const m of [...scene.children]){
 if(!m.isMesh)continue
 const key=m.material.color.getHex()
 if(!batches.has(key))batches.set(key,{mat:m.material,xyz:[]})
 const {xyz}=batches.get(key)
 m.updateMatrix()
 const geom=m.geometry.index?m.geometry.toNonIndexed():m.geometry
 xyz.push(...geom.applyMatrix4(m.matrix).attributes.position.array)
 scene.remove(m)
}
for(const {mat,xyz} of batches.values()){
 const geom=new T.BufferGeometry()
 geom.setAttribute('position',new T.Float32BufferAttribute(xyz,3))
 geom.computeVertexNormals()
 scene.add(new T.Mesh(geom,mat))
}
const ball=mesh(new T.SphereGeometry(r,32,20),0xffffff,0,r,0)
const verts=new T.IcosahedronGeometry(1).attributes.position
const used=new Set()
for(let i=0;i<verts.count;i++){
 const n=new T.Vector3().fromBufferAttribute(verts,i)
 if(used.has(n.toArray().join()))continue
 used.add(n.toArray().join())
 const patch=new T.Mesh(new T.CircleGeometry(.038,5),new T.MeshBasicMaterial({color:0x102036}))
 patch.position.copy(n).multiplyScalar(.1095);patch.lookAt(n);ball.add(patch)
}
const shadow=new T.Mesh(new T.CircleGeometry(.12,24),new T.MeshBasicMaterial({color:0x08261c,transparent:true}))
shadow.rotation.x=-Math.PI/2;scene.add(shadow)
const trace=new T.BufferGeometry(),coords=new T.BufferAttribute(new Float32Array(3000),3)
trace.setAttribute('position',coords)
const path=new T.Line(trace,new T.LineBasicMaterial({color:0xeeff70}))
path.frustumCulled=false;scene.add(path)
const presets=[[88,14,-7,8],[88,14,-7,0],[100,10,10.54,0],[44,0,2,0],[67,33,0,0]]
const sliders=['Velocidad','Elevación','Dirección','Efecto lateral'].map((name,i)=>{
 const label=document.createElement('label'),out=document.createElement('output'),s=document.createElement('input')
 Object.assign(s,{type:'range',min:[5,0,-30,-15][i],max:[145,65,30,15][i],step:[1,1,.01,.5][i]})
 label.append(name,out,s);$('controls').append(label)
 s.oninput=()=>{out.value=s.value+[' km/h','°','°',' rev/s'][i];$('preset').selectedIndex=-1;reset()}
 return s
})
let sim,running=false,count,acc,follow=true,scale=1
function view(){
 const i=$('cam').selectedIndex
 follow=i===0
 cam.position.set(...[[0,1.25,3.4],[23,4,-10],[0,28,-9.99]][i])
 orbit.target.set(0,.8,i===0?-5:-10);orbit.update()
}
orbit.addEventListener('start',()=>follow=false)
$('cam').onchange=view
function reset(run=false){
 sim=new Ball(...sliders.map(s=>+s.value));running=run;acc=count=0
 ball.quaternion.identity();trace.setDrawRange(0,0)
}
$('preset').onchange=()=>{
 const index=$('preset').selectedIndex
 sliders.forEach((s,i)=>{s.value=presets[index][i];s.oninput()})
 $('preset').selectedIndex=index
}
$('preset').onchange();view()
$('kick').onclick=()=>reset(true)
$('reset').onclick=()=>reset()
$('pause').onclick=()=>running=!running
$('slow').onclick=()=>{scale=scale===1?.25:1;$('slow').textContent=scale+'×'}
$('step').onclick=()=>{running=false;advance(10)}
onkeydown=e=>{
 if(e.code==='Space'){e.preventDefault();if(!e.repeat)reset(true)}
 if(e.code==='KeyP')running=!running
}
function advance(n){
 for(let i=0;i<n;i++){
  if(sim.crossed||sim.ticks>=9500||Math.abs(sim.p.z)>50||Math.abs(sim.p.x)>48){running=false;break}
  sim.step()
  
  const {p,w}=sim
  if(w.lengthSq()>0)ball.rotateOnWorldAxis(w.clone().normalize(),w.length()*dt)
  if(sim.crossed){running=false;break}
  if(sim.ticks%10===1){coords.setXYZ(count++,p.x,p.y,p.z);coords.needsUpdate=true;trace.setDrawRange(0,count)}
 }
}
let prev=performance.now(),start=prev,frames=0
function draw(now){
 const elapsed=Math.min(.5,(now-prev)/1000);prev=now
 if(running){acc+=elapsed*scale;const n=Math.floor(acc/dt);advance(n);acc-=n*dt}
 const {p,v,ticks,hits,scored,crossed,bounces}=sim
 if(follow){
  const z=Math.min(0,Math.max(-15,p.z*.84))
  cam.position.set(p.x*.6,1.25+Math.min(2,p.y*.45),3.4+z)
  orbit.target.set(p.x*.85,Math.max(.8,p.y),Math.min(z-5,p.z-1))
 }
 orbit.update()
 ball.position.copy(p)
 shadow.position.set(p.x,.009,p.z);shadow.material.opacity=.62/(1+p.y)
 $('time').textContent=(ticks*dt).toFixed(2)+' s'
 $('speed').textContent=(v.length()*3.6).toFixed(1)+' km/h'
 $('height').textContent=(p.y-r).toFixed(2)+' m'
 $('bounce').textContent=bounces
 $('pause').textContent=running?'Pausa':ticks?'Seguir':'Iniciar'
 $('result').textContent=scored?'Gol':hits?'Impacto en el arco':crossed?'Fuera':running?'En juego':ticks?'En pausa':'Listo para disparar'
 render.render(scene,cam)
 frames++
 if(now-start>=500){$('fps').textContent=Math.round(frames*1000/(now-start))+' FPS';start=now;frames=0}
 requestAnimationFrame(draw)
}
requestAnimationFrame(draw)
