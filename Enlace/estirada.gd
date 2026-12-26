extends RefCounted
# A committed lateral push. Only the observed incoming trajectory at takeoff
# determines side, reach and height. The ball never follows the hands.
var start:float
var direction:float
var travel:float
var lift:float
var origin:Vector2
var root:Basis
var initial=[]
var initial_y:float
var duration:float
const TOTAL=1.47

func _init(now,a,nodes,side,offset,height,eta):
 start=now
 origin=a.pos
 initial_y=nodes[0].position.y
 root=Basis(Vector3.UP,0. if side<0 else PI)
 direction=-side*signf(offset)
 travel=clampf(absf(offset)-.66,.27,1.28)
 lift=clampf(height-.18,0.,.86)
 duration=clampf(eta,.31,.5)
 for node in nodes:initial.append(node.basis)

func mix_bone(j,target,w):
 return initial[j].slerp(target,w).orthonormalized()

func pose(now,a,nodes):
 var t=now-start
 var push=smoothstep(.025,duration,t)
 var rise=smoothstep(.80,TOTAL,t)
 var fall=push*(1.-rise)
 var load=smoothstep(0.,.1,t)*(1.-push)
 var gather=smoothstep(.57,.93,t)*(1.-rise)
 var extend=smoothstep(.04,duration*.92,t)*(1.-smoothstep(.56,1.06,t))
 var blend=smoothstep(0.,.23,t)
 var reach=clampf((t-.04)/(duration+.16),0.,1.)
 var drift=reach*reach*(3.-2.*reach)
 a.pos=origin+Vector2(root.z.x,root.z.z)*direction*travel*drift
 var tilt=direction*fall
 var torso=mix_bone(7,root*Basis(Vector3.RIGHT,tilt*(1.52-lift*.51*(1.-smoothstep(duration,.69,t))))*Basis(Vector3.BACK,-.12-.46*gather-.17*load),blend)
 var pelvis=mix_bone(0,root*Basis(Vector3.RIGHT,tilt*1.49),blend)
 var hip=Vector3(a.pos.x,lerpf(initial_y,.85,blend)-.13*load-.60*fall-.05*gather+.36*lift*push*(1.-smoothstep(duration,.7,t)),a.pos.y)
 var floor_y=.24
 for k in range(2):
  var side=1-2*k
  var j=1+3*k
  var fold=.34+.32*load+.54*gather+side*direction*.14*fall
  var thigh=mix_bone(j,root*Basis(Vector3.RIGHT,tilt*1.56+side*.06)*Basis(Vector3.BACK,fold),blend)
  var shin=mix_bone(j+1,root*Basis(Vector3.RIGHT,tilt*1.56)*Basis(Vector3.BACK,-fold),blend)
  var boot=mix_bone(j+2,root*Basis(Vector3.RIGHT,tilt*1.56)*Basis(Vector3.BACK,-.24*fall),blend)
  var top=-pelvis.z*side*.095
  var knee=top-thigh.y*.435
  var ankle=knee-shin.y*.435
  floor_y=maxf(floor_y,maxf(.085-ankle.y,.078-knee.y))
  nodes[j].transform=Transform3D(thigh,top)
  nodes[j+1].transform=Transform3D(shin,knee)
  nodes[j+2].transform=Transform3D(boot,ankle)
 hip.y=maxf(lerpf(floor_y,.24,smoothstep(.71,.98,t)),hip.y)
 nodes[0].transform=Transform3D(pelvis,hip)
 nodes[7].transform=Transform3D(torso,hip+torso.y*.105)
 nodes[13].transform=Transform3D(torso,hip+torso.y*.071)
 nodes[8].transform=Transform3D(mix_bone(8,torso*Basis(Vector3.RIGHT,-tilt*.22),blend),hip+torso.y*.56)
 for k in range(2):
  var side=1-2*k
  var j=1+3*k
  for n in range(j,j+3):nodes[n].position+=hip
  # Tuck the lower leg first, load the instep and push up over it.
  var tuck=smoothstep(.59,.94,t) if side*direction<0 else smoothstep(.74,1.14,t)
  if tuck>0.:
   var planted=hip-root.z*side*.15+root.x*(.06+side*direction*.12*(1.-rise))
   planted.y=.085
   var ankle=nodes[j+2].position.lerp(planted,tuck)
   var leg=ankle-nodes[j].position
   var forward=root.x.slide(leg.normalized()).normalized()
   var knee=nodes[j].position+leg*.5+forward*sqrt(maxf(0.,.435*.435-leg.length_squared()*.25))
   nodes[j].basis=limb(knee-nodes[j].position)
   nodes[j+1].transform=Transform3D(limb(ankle-knee),knee)
   nodes[j+2].transform=Transform3D(nodes[j+2].basis.slerp(root,tuck),ankle)
  a.boots[1-k].transform=Transform3D(nodes[j+2].basis,nodes[j+2].position+nodes[j+2].basis.x*.05)
  var shoulder=hip+torso.y*.45-torso.z*side*.215
  var leading=side*direction<0
  var stretch=extend*(1. if leading else .76)
  var angle=lerpf(side*.36,-direction*1.52,stretch)
  var upper=mix_bone(9+k*2,root*Basis(Vector3.RIGHT,angle)*Basis(Vector3.BACK,.15+.48*gather+.26*extend),blend)
  var elbow=shoulder-upper.y*.294
  var lower=mix_bone(10+k*2,root*Basis(Vector3.RIGHT,angle)*Basis(Vector3.BACK,.86-.55*stretch),blend)
  # Keep the bracing palm above the turf when folding to stand.
  if elbow.y<.09:
   upper=raised(upper,shoulder.y,.294)
   elbow=shoulder-upper.y*.294
  if elbow.y-lower.y.y*.4<.08:lower=raised(lower,elbow.y,.4)
  nodes[9+k*2].transform=Transform3D(upper,shoulder)
  nodes[10+k*2].transform=Transform3D(lower,elbow)

func raised(frame,h,length):
 var y=clampf((h-.08)/length,-.98,.98)
 var flat=frame.y.slide(Vector3.UP).normalized()
 var desired=flat*sqrt(1.-y*y)+Vector3.UP*y
 return (Basis(Quaternion(frame.y,desired))*frame).orthonormalized()

func limb(line):
 var y=-line.normalized()
 var z=root.z.slide(y).normalized()
 return Basis(y.cross(z),y,z)
