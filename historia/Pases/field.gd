extends Node3D
const white="fafff4"
const navy="101e38"
var poses=[]
var players=[]
var ball
var camera=Camera3D.new()
var clock=0.
var timer=Label.new()
var materials={}

func pivot(parent,p):
 var b=Node3D.new()
 parent.add_child(b)
 b.position=p
 return b

func shape(parent,p,size,c,kind=0):
 var b=MeshInstance3D.new()
 if kind==0:
  b.mesh=BoxMesh.new()
  b.mesh.size=size
 else:
  b.mesh=CylinderMesh.new()
  b.mesh.radial_segments=10
  b.mesh.rings=0
  b.mesh.top_radius=size.x
  b.mesh.bottom_radius=size.z
  b.mesh.height=size.y
 if not materials.has(c):
  var mat=StandardMaterial3D.new()
  mat.albedo_color=Color(c)
  mat.roughness=1
  materials[c]=mat
 b.material_override=materials[c]
 parent.add_child(b)
 b.position=p
 return b

func person(i):
 var jersey=["1564fe","e52c39"][i]
 var trim=["6bfffa","ffbc57"][i]
 var skin=["bb7148","804635"][i]
 var root=pivot(self,Vector3(6*i-3,.955,0))
 root.rotation.y=PI*i
 var chest=pivot(root,Vector3(0,0,-.1175))
 shape(chest,Vector3(0,0,0),Vector3(.234,.165,.386),navy)
 shape(chest,Vector3(0,.267,0),Vector3(.23,.465,.395),jersey)
 shape(chest,Vector3(0,.052,0),Vector3(.24,.027,.40),trim)
 shape(chest,Vector3(.118,.373,0),Vector3(.009,.04,.395),trim)
 shape(chest,Vector3(0,.51,0),Vector3(.079,.115,.08),skin,1)
 shape(chest,Vector3(0,.493,0),Vector3(.1,.026,.113),trim,1)
 var head=pivot(chest,Vector3(.027,.53,0))
 head.rotation.z=-.23
 shape(head,Vector3(0,.122,0),Vector3(.209,.234,.195),skin)
 shape(head,Vector3(.108,.098,0),Vector3(.039,.048,.049),skin)
 shape(head,Vector3(-.015,.236,0),Vector3(.244,.085,.215),"211922")
 shape(head,Vector3(-.081,.176,0),Vector3(.083,.105,.211),"211922")
 var arms=[]
 var joints=[]
 for side in [-1,1]:
  shape(head,Vector3(.105,.139,side*.055),Vector3(.012,.021,.023),navy)
  shape(head,Vector3(-.019,.098,side*.1),Vector3(.045,.058,.028),skin)
  var arm=pivot(chest,Vector3(0,.44,.214*side))
  arms.append(arm)
  shape(arm,Vector3(0,-.077,0),Vector3(.084,.217,.068),jersey,1)
  shape(arm,Vector3(0,-.18,0),Vector3(.07,.026,.07),trim,1)
  shape(arm,Vector3(0,-.25,0),Vector3(.059,.134,.052),skin,1)
  var elbow=pivot(arm,Vector3(0,-.305,0))
  elbow.rotation.z=.69
  shape(elbow,Vector3(0,-.127,0),Vector3(.056,.263,.038),skin,1)
  shape(elbow,Vector3(0,-.298,0),Vector3(.084,.122,.073),skin)
  var thigh=pivot(root,Vector3(0,0,-.235 if side<0 else 0.))
  var shin=pivot(thigh,Vector3(0,-.43,0))
  var shoe=pivot(shin,Vector3(0,-.43,0))
  if side>0: joints=[thigh,shin,shoe]
  shape(thigh,Vector3(0,-.109,0),Vector3(.114,.282,.1),navy,1)
  shape(thigh,Vector3(0,-.244,0),Vector3(.102,.02,.101),trim,1)
  shape(thigh,Vector3(0,-.336,0),Vector3(.085,.22,.067),skin,1)
  shape(shin,Vector3(0,-.024,0),Vector3(.067,.115,.066),skin,1)
  shape(shin,Vector3(0,-.244,0),Vector3(.071,.345,.043),white,1)
  shape(shin,Vector3(0,-.11,0),Vector3(.072,.04,.069),jersey,1)
  shape(shoe,Vector3(.052,-.018,0),Vector3(.278,.112,.116),navy)
  shape(shoe,Vector3(.052,-.058,0),Vector3(.28,.021,.119),"eeff56")
  for j in range(3):
   shape(shoe,Vector3(.039+j*.026,.008,0),Vector3(.013,.051,.12),white).rotation.z=-.34
 players.append([chest,arms,joints])

func _ready():
 var f=FileAccess.open("res://motion.csv",FileAccess.READ)
 while not f.eof_reached():
  var line=f.get_line()
  if line.length(): poses.append(line.split_floats(","))
 var env=Environment.new()
 env.background_mode=Environment.BG_COLOR
 env.background_color=Color("bde6ff")
 env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
 env.ambient_light_color=Color("fffaff")
 env.ambient_light_energy=.47
 camera.environment=env
 add_child(camera)
 var sun=DirectionalLight3D.new()
 add_child(sun)
 sun.rotation_degrees=Vector3(-48,-39,0)
 sun.shadow_enabled=true
 sun.directional_shadow_max_distance=23
 sun.light_energy=.88
 for j in range(-9,9):
  shape(self,Vector3(j*2,-.06,0),Vector3(2,.12,35),["236e39","297841"][j%2])
 for z in [-4,2.3]:
  shape(self,Vector3(0,.001,z),Vector3(32,.005,.074),white)
 shape(self,Vector3(0,.001,0),Vector3(.064,.005,29),white)
 for j in range(72):
  var a=TAU*j/72.
  shape(self,Vector3(2.05*sin(a),.002,2.05*cos(a)),Vector3(.184,.004,.055),white).rotation.y=a
 for x in [-3.55,3.55]:
  for z in [-1.16,1.16]:
   shape(self,Vector3(x,.025,z),Vector3(.27,.048,.27),"ff4e0c")
   shape(self,Vector3(x,.117,z),Vector3(.02,.18,.12),"ff6111",1)
   shape(self,Vector3(x,.121,z),Vector3(.057,.04,.083),white,1)
 for j in range(-10,11):
  shape(self,Vector3(j*2,.44,-7),Vector3(1.985,.88,.18),[navy,"173d49","235364"][j%3])
  shape(self,Vector3(j*2,.865,-7),Vector3(1.99,.033,.2),"ccff69")
  shape(self,Vector3(j*2,1,-10),Vector3(.33,2,.33),"624a32")
  shape(self,Vector3(j*2,3,-10),Vector3(.15,4+sin(j*8),1.94),["246044","377f46"][j%2],1)
 for i in range(2): person(i)
 ball=pivot(self,Vector3.ZERO)
 var orb=shape(ball,Vector3.ZERO,Vector3.ONE,white)
 orb.mesh=SphereMesh.new()
 orb.mesh.radius=.11
 orb.mesh.height=.22
 for j in range(12):
  var patch=shape(ball,Vector3.ZERO,Vector3(.035,.009,.035),navy,1)
  patch.mesh.radial_segments=5
  patch.rotation=Vector3(0,PI*(j%5)*.4+(.63 if j>=6 else 0.),[0,1.107,2.035,PI][0 if j==0 else (1 if j<6 else (2 if j<11 else 3))])
  patch.position=patch.basis.y*.108
 timer.position=Vector2(29,22)
 timer.add_theme_font_size_override("font_size",18)
 timer.add_theme_constant_override("outline_size",5)
 timer.add_theme_color_override("font_outline_color",Color("102637"))
 add_child(timer)

func _process(delta):
 var slow=clock>=6.45
 var t=(1.31+(clock-6.45)*.25) if slow else clock
 var a=t*200
 var k=int(a)
 var p=poses[k].duplicate()
 for j in range(14): p[j]=lerpf(p[j],poses[k+1][j],a-k)
 ball.position=Vector3(p[1],p[3],-p[2])
 ball.quaternion=Quaternion(p[5],p[7],-p[6],p[4]).normalized()
 for i in range(2):
  var rig=players[i]
  var h=p[8+3*i]
  for j in range(3): rig[2][j].rotation.z=p[8+3*i+j]*(-1 if j==1 else 1)
  rig[0].rotation.z=-.14+.23*h+.018*sin(t*5+i)
  rig[0].rotation.y=.23*h
  for j in range(2):
   var s=2*j-1
   rig[1][j].rotation.x=-s*(.22+.39*abs(h))
   rig[1][j].rotation.z=-.36-s*(.23+1.05*h)
 camera.fov=32 if slow else 29
 camera.position=Vector3(1.25,1.04,3.4) if slow else Vector3(.76*cos(t*.75),2.13,9.0)
 camera.look_at(Vector3(2.45,.84,0) if slow else Vector3(0,.8,0))
 timer.text=("REPETICIÓN    /    0,25×" if slow else "PASES    /    6 m") + "      •      %.2f s"%t
 clock=fmod(clock+delta,10.4)
