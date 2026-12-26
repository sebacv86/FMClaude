extends RefCounted
# Two independent cupped gloves. Their pads and rendered volumes coincide.
# All coordinates below are relative to the keeper, facing local +X.
var start:float
var impact=-1.
var open_at=-1.
var secured=false
var stable=0.
var root:Basis
var pads=[]
var initial=[]
var center:Vector3
var offset:float
var index:int
var reach=.57

func _init(game,i,delta):
 start=game.elapsed
 index=i
 root=Basis(Vector3.UP,0. if i==4 else PI)
 offset=clampf(delta*root.z.z,-.22,.22)
 for node in game.host.players[i]:initial.append(node.transform)
 for side in [-1,1]:
  var hand=AnimatableBody3D.new()
  hand.sync_to_physics=false
  hand.collision_mask=0
  hand.set_meta("keeper",i)
  hand.set_meta("palm",side)
  game.body(hand,initial[0].origin,Vector3(.175,.105,.032),.01)
  hand.physics_material_override.friction=.86
  game.host.shape(hand,Vector3.ZERO,Vector3(.175,.105,.032),"eaff86")
  pads.append(hand)
  # Heel of palm, curled fingers and sloped underside.
  add_pad(game,hand,Vector3(-.146,0,-side*.071),Vector3(.035,.123,.14),Basis(Vector3.UP,-side*.34))
  add_pad(game,hand,Vector3(.141,0,-side*.04),Vector3(.038,.084,.098),Basis(Vector3.UP,side*.53))
  add_pad(game,hand,Vector3(.01,-.076,-side*.045),Vector3(.18,.035,.109),Basis(Vector3.RIGHT,-side*.69))

func add_pad(game,hand,p,size,rotation):
 var c=CollisionShape3D.new()
 c.shape=BoxShape3D.new()
 c.shape.size=size
 hand.add_child(c)
 c.transform=Transform3D(rotation,p)
 game.host.shape(hand,p,size,"dbf672").basis=rotation

func close():
 for hand in pads:hand.queue_free()

func limb(delta):
 var y=-delta.normalized()
 var z=root.z.slide(y).normalized()
 return Basis(y.cross(z),y,z)

func pose(game,dt):
 var a=game.squad[index]
 var nodes=game.host.players[index]
 var now=game.elapsed
 var t=now-start
 var pos=game.at(a.pos,0.)
 var local=root.inverse()*(game.ball.position-pos)
 var speed=game.ball.linear_velocity.dot(root.x)
 if impact<0 and local.x<reach+.09 and t>.15:impact=now
 if open_at<0 and (t>2.38 or local.x<.12 or (local.x<1.1 and absf(local.z-offset)>.54) or (speed>1. and local.x>.83)):open_at=now
 var after=now-impact if impact>=0 else 0.
 var release=now-open_at if open_at>=0 else 0.
 var scoop=smoothstep(.0,.29,t)
 var close_grip=smoothstep(0.,.082,after)*(1.-smoothstep(.0,.18,release))
 var lift=smoothstep(.12,.56,after)*(1.-smoothstep(.0,.32,release))
 var stand=smoothstep(.15,.5,release)
 var bend=scoop*(1.-stand)*(1.-.9*lift)
 var hip=pos+Vector3.UP*lerpf(.84,.40,bend)
 hip=initial[0].origin.lerp(hip,scoop)
 var pelvis=initial[0].basis.slerp(root,scoop)
 var chest=initial[7].basis.slerp(root*Basis(Vector3.BACK,-.14-.91*bend),scoop)
 nodes[0].transform=Transform3D(pelvis,hip)
 nodes[7].transform=Transform3D(chest,hip+chest.y*.105)
 nodes[13].transform=Transform3D(chest,hip+chest.y*.071)
 nodes[8].transform=Transform3D(initial[8].basis.slerp(root*Basis(Vector3.BACK,-.17-.43*bend),scoop),hip+chest.y*.56)
 center=pos+root*Vector3(reach-.13*lift+.13*smoothstep(0.,.23,release),.11+.89*lift,offset*(1.-lift))
 var width=.214-.057*close_grip+.09*smoothstep(.0,.18,release)
 for k in range(2):
  var side=1-2*k
  var j=1+3*k
  var socket=hip-pelvis.z*side*.095
  var ankle=initial[j+2].origin.lerp(pos-root.z*side*.22+Vector3.UP*.085,scoop)
  var leg=(ankle-socket).limit_length(.868)
  var knee=socket+leg*.5+root.x.slide(leg.normalized()).normalized()*sqrt(maxf(0.,.435*.435-leg.length_squared()*.25))
  nodes[j].transform=Transform3D(limb(knee-socket),socket)
  nodes[j+1].transform=Transform3D(limb(socket+leg-knee),knee)
  nodes[j+2].transform=Transform3D(initial[j+2].basis.slerp(root,scoop),socket+leg)
  a.boots[1-k].transform=Transform3D(nodes[j+2].basis,nodes[j+2].position+nodes[j+2].basis.x*.05)
  var shoulder=hip+chest.y*.45-chest.z*side*.215
  var hand=center-root.z*side*width
  var idle=hip+root*Vector3(.24,-.13,-.30*side)
  var old=initial[10+k*2]
  hand=(old.origin-old.basis.y*.35).lerp(hand.lerp(idle,stand),scoop)
  var arm=(hand-shoulder).limit_length(.643)
  var extension=arm.normalized()
  var along=(.294*.294-.35*.35+arm.length_squared())/(2.*arm.length())
  var bend_dir=(-root.x-root.z*side*.68-Vector3.UP*.55).slide(extension).normalized()
  var elbow=shoulder+extension*along+bend_dir*sqrt(maxf(0.,.294*.294-along*along))
  hand=shoulder+arm
  nodes[9+k*2].transform=Transform3D(limb(elbow-shoulder),shoulder)
  nodes[10+k*2].transform=Transform3D(limb(hand-elbow),elbow)
  pads[k].transform=Transform3D(root,hand)
 if after>.53 and open_at<0 and game.ball.position.distance_to(center)<.16 and game.ball.position.y>.48 and game.ball.linear_velocity.length()<2.:
  stable+=dt
  if stable>.15 and not secured:
   secured=true
   game.collect(index)
 else:stable=0.
 if after>.89 and not secured and open_at<0:open_at=now
 return release>.50
