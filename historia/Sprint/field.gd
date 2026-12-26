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
var marker
var obstacle
var detail=Label.new()
var badge=ColorRect.new()
var clip="all"
var target=[]
var line=[]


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

# Cross sections in metres: height, front radius, side radius, forward offset.
func form(parent,c,profile):
 var st=SurfaceTool.new()
 st.begin(Mesh.PRIMITIVE_TRIANGLES)
 var last=[]
 for row in profile:
  var ring=[]
  for k in range(12):
   var a=(k+.5)*TAU/12
   ring.append(Vector3(row[1]*cos(a)+row[3],row[0],row[2]*sin(a)))
  if last:
   for k in range(12):
    var n=(k+1)%12
    for v in [last[k],last[n],ring[k],last[n],ring[n],ring[k]]:st.add_vertex(v)
  last=ring
 st.generate_normals()
 var b=MeshInstance3D.new()
 parent.add_child(b)
 b.mesh=st.commit()
 var mat=StandardMaterial3D.new()
 mat.albedo_color=Color(c)
 b.material_override=mat
 return b

func person(i):
 var shirt=["1649cd","ce1f34"][i]
 var accent=["67f2fa","ffc253"][i]
 var shorts=["112859","391831"][i]
 var skin=["b96942","79432f"][i]
 var hair=["251815","170f15"][i]
 var nodes=[]
 for j in range(13):nodes.append(pivot(self,Vector3.ZERO))
 players.append(nodes)
 form(nodes[0],shorts,[[-.102,.085,.148,0],[-.016,.119,.17,-.011],[.104,.108,.154,0]])
 var chest=nodes[7]
 form(chest,shirt,[[-.04,.118,.166,0],[.046,.115,.158,0],[.21,.121,.192,0],[.324,.14,.211,.009],[.393,.103,.204,0],[.442,.077,.087,0],[.442,0,0,0]])
 form(chest,accent,[[.414,.097,.133,0],[.442,.08,.088,0]])
 form(chest,skin,[[.428,.069,.069,0],[.535,.066,.061,0]])
 shape(chest,Vector3(.143,.31,-.047),Vector3(.009,.04,.039),accent)
 for s in [-1,1]:
  shape(chest,Vector3(.14,.323,s*.077),Vector3(.005,.012,.033),white)
 var head=nodes[8]
 form(head,skin,[[.009,.001,.001,.06],[.019,.058,.049,.047],[.071,.092,.077,.02],[.16,.104,.084,.014],[.217,.081,.076,.009],[.239,0,0,0]])
 form(head,hair,[[.077,.06,.073,-.042],[.179,.114,.093,.012],[.219,.102,.089,.01],[.249+.012*i,.076,.062,.014],[.258+.012*i,0,0,.014]])
 shape(head,Vector3(.11,.097,0),Vector3(.032,.039,.027),skin).rotation.z=.27
 shape(head,Vector3(.106,.056,0),Vector3(.01,.007,.045),"65372e")
 for s in [-1,1]:
  shape(head,Vector3(.11,.13,s*.035),Vector3(.009,.013,.019),hair)
  shape(head,Vector3(.109,.148,s*.037),Vector3(.015,.009,.033),hair)
  shape(head,Vector3(-.006,.1,s*.081),Vector3(.032,.044,.017),skin)
 for j in range(2):
  var thigh=nodes[1+j*3]
  var calf=nodes[2+j*3]
  var boot=nodes[3+j*3]
  var arm=nodes[9+j*2]
  var forearm=nodes[10+j*2]
  form(thigh,skin,[[-.477,0,0,.01],[-.436,.065,.061,0],[-.35,.067,.064,0],[-.185,.097,.082,0]])
  form(thigh,shorts,[[-.241,.108,.091,0],[-.128,.117,.092,-.005],[.023,.113,.092,-.006],[.076,.06,.058,0]])
  form(thigh,accent,[[-.24,.109,.092,0],[-.225,.11,.093,0]])
  form(calf,skin,[[-.14,.054,.053,0],[-.032,.062,.061,0],[.025,.062,.058,.003],[.049,0,0,0]])
  form(calf,white,[[-.46,.039,.035,0],[-.34,.043,.041,-.005],[-.198,.062,.053,-.012],[-.151,.066,.062,-.011],[-.078,.065,.061,0]])
  form(calf,shirt,[[-.117,.067,.063,-.006],[-.083,.067,.063,0]])
  form(boot,navy,[[-.076,.14,.057,.052],[-.023,.144,.057,.051],[.004,.117,.055,.027],[.04,.069,.049,-.01],[.043,0,0,-.01]])
  form(boot,accent,[[-.083,0,0,.052],[-.082,.141,.058,.052],[-.064,.143,.058,.052]])
  for n in range(3):
   shape(boot,Vector3(.029+n*.023,-.018,0),Vector3(.011,.051,.109),white).rotation.z=-.44
  form(arm,skin,[[-.323,.036,.043,0],[-.26,.048,.046,0],[-.167,.059,.056,0],[-.035,.059,.053,0]])
  form(arm,shirt,[[-.159,.074,.07,0],[-.054,.086,.077,0],[.027,.077,.069,0],[.057,.046,.047,0],[.063,0,0,0]])
  form(arm,accent,[[-.162,.075,.071,0],[-.143,.077,.073,0]])
  form(forearm,skin,[[-.43,0,0,.009],[-.409,.04,.021,.008],[-.329,.046,.027,0],[-.263,.029,.029,0],[-.104,.048,.042,0],[-.045,.051,.049,0],[.02,.039,.043,0]])
  form(forearm,white,[[-.258,.033,.032,0],[-.233,.035,.033,0]])

func _ready():
 var args=OS.get_cmdline_user_args()
 if args.size():clip=args[0]
 var estimates=FileAccess.open("res://target1.csv",FileAccess.READ)
 while not estimates.eof_reached():
  var row=estimates.get_line()
  if row.length():target.append(row.split_floats(","))
 for name in ["fast","trial1","trial2"]:
  if not FileAccess.file_exists("res://"+name+".csv"):
   poses.append([])
   continue
  var f=FileAccess.open("res://"+name+".csv",FileAccess.READ)
  var frames=[]
  while not f.eof_reached():
   var line=f.get_line()
   if line.length(): frames.append(line.split_floats(","))
  poses.append(frames)
 var env=Environment.new()
 env.background_mode=Environment.BG_COLOR
 env.background_color=Color("bde6ff")
 env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
 env.ambient_light_color=Color("fffaff")
 env.ambient_light_energy=.57
 camera.environment=env
 add_child(camera)
 var sun=DirectionalLight3D.new()
 add_child(sun)
 sun.rotation_degrees=Vector3(-48,-39,0)
 sun.shadow_enabled=true
 sun.directional_shadow_max_distance=23
 sun.light_energy=.79
 for j in range(-9,21):
  shape(self,Vector3(j*2,-.06,0),Vector3(2,.12,35),["236e39","297841"][j%2])
 for z in [-5.1,5.3]:
  shape(self,Vector3(10,.001,z),Vector3(50,.005,.074),white)
 shape(self,Vector3(2,.001,0),Vector3(.064,.005,29),white)
 for j in range(72):
  var a=TAU*j/72.
  shape(self,Vector3(2+2.05*sin(a),.002,2.05*cos(a)),Vector3(.184,.004,.055),white).rotation.y=a
 for x in [-.68,4.8]:
  for z in [-1.88,1.31]:
   shape(self,Vector3(x,.025,z),Vector3(.27,.048,.27),"ff4e0c")
   shape(self,Vector3(x,.117,z),Vector3(.02,.18,.12),"ff6111",1)
   shape(self,Vector3(x,.121,z),Vector3(.057,.04,.083),white,1)
 for j in range(-10,23):
  shape(self,Vector3(j*2,.44,-7),Vector3(1.985,.88,.18),[navy,"173d49","235364"][j%3])
  shape(self,Vector3(j*2,.865,-7),Vector3(1.99,.033,.2),"ccff69")
  shape(self,Vector3(j*2,1,-10),Vector3(.33,2,.33),"624a32")
  shape(self,Vector3(j*2,2,-10),Vector3(.15,4+sin(j*8),1.94),["246044","377f46"][j%2],1)
 for x in [6,10,14,18,22]:
  for z in [-4.55,2.15]:
   shape(self,Vector3(x,.008,z),Vector3(.07,.01,1.05),white)
   shape(self,Vector3(x,.032,z),Vector3(.17,.055,.17),"ff4312")
   shape(self,Vector3(x,.17,z),Vector3(.024,.26,.085),"ff6b17",1)
 for j in range(-4,19):
  shape(self,Vector3(j*2,1.9,-7.23),Vector3(.037,3.8,.037),navy)
 for y in [1.12,2.5,3.78]:
  shape(self,Vector3(10,y,-7.23),Vector3(45,.023,.04),navy)
 marker=pivot(self,Vector3.ZERO)
 for j in range(24):
  var a=TAU*j/24
  shape(marker,Vector3(.23*sin(a),.01,.23*cos(a)),Vector3(.062,.007,.026),"ffdf35").rotation.y=a
 obstacle=pivot(self,Vector3(4.249,0,1.73))
 shape(obstacle,Vector3(0,.20,0),Vector3(.05,.40,.05),"ff5c12",1)
 shape(obstacle,Vector3(0,.32,0),Vector3(.051,.06,.051),white,1)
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
 badge.position=Vector2(32,30)
 badge.size=Vector2(422,80)
 badge.color=Color("102239ed")
 add_child(badge)
 var stripe=ColorRect.new()
 stripe.color=Color("ddfc58")
 stripe.size=Vector2(5,80)
 badge.add_child(stripe)
 for lb in [timer,detail]:
  badge.add_child(lb)
  lb.add_theme_font_size_override("font_size",22 if lb==timer else 18)
  lb.position=Vector2(21,9 if lb==timer else 43)
 detail.modulate=Color("ddfc68")
func pose(node,p,j):
 node.position=Vector3(p[j],p[j+2],-p[j+1])
 node.quaternion=Quaternion(p[j+4],p[j+6],-p[j+5],p[j+3]).normalized()

func _process(delta):
 var at=clock
 if clip=="react":at+=8.6
 if clip=="slow":at+=4.26
 var fast=at<8.6
 var slow=at>=4.26 and fast
 var close=at>=14.0
 var i=0 if fast else 1
 var t=at
 if slow:t=.26+(at-4.26)*.45
 elif close:t=3.77+(at-14.0)*.38
 elif not fast:t=at-8.6
 var compare=clip=="compare"
 if compare:
  i=1
  fast=false
  close=true
  t=3.49+.44*fmod(clock,4.5)
 var frames=poses[2 if compare and clock<4.5 else i]
 var a=minf(t*200,frames.size()-1.001)
 var k=int(a)
 var p=frames[k].duplicate()
 for j in range(p.size()):p[j]=lerpf(p[j],frames[k+1][j],a-k)
 marker.visible=not fast and not close and t<4.47
 obstacle.visible=not fast
 ball.visible=not fast
 for team in range(2):
  for j in range(13):players[team][j].visible=team==i
 for j in range(13):pose(players[i][j],p,8+7*j)
 if fast:
  var center=Vector3.ZERO
  for n in range(-16,17):
   var f=frames[clampi(k+n,0,frames.size()-1)]
   center+=Vector3(f[8],0,-f[9])/33.
  camera.fov=34
  if slow:
   camera.position=center+Vector3(1.2,1.12,4.54)
   camera.look_at(center+Vector3(.35,.87,0))
  else:
   var lift=smoothstep(.66,2.67,t)
   camera.position=center+Vector3(1.05-lift*4.1,1.55+lift*4.65,6.05-lift*.26)
   camera.look_at(center+Vector3(.86,.74,-.55*lift))
  timer.text="01    /    CARRERA Y FRENADA"
  detail.text=("%.1f km/h"%p[1]).replace(".",",")+("     •     Repetición a 0,45×" if slow else "     •     Trayectoria calculada")
 else:
  pose(ball,p,1)
  var r=target[mini(int(t*20),target.size()-1)]
  marker.position=Vector3(r[1],0,-r[2])
  var run=smoothstep(.27,3.94,t)
  var shot=smoothstep(4.38,5.49,t)
  if close:
   camera.fov=32
   camera.position=Vector3(4.75,1.12,3.65)
   camera.look_at(Vector3(3.61+shot*.98,.82,-.38))
  else:
   camera.fov=38
   camera.position=Vector3(-.86+run*3.28,5.8-2.85*run,7.95-2.8*run)
   camera.look_at(Vector3(2+1.18*run+shot*1.64,.51,1.77-run*1.65))
  timer.text="02    /    DESVÍO Y REMATE"
  detail.text="Aro amarillo  ·  encuentro previsto" if t<2.05 else ("Ajuste de pasos  ·  20 lecturas/s" if t<4.46 else "Contacto con el pie derecho")
  if close:detail.text="Repetición a 0,38×"
 if compare:
  camera.position=Vector3(4.01,4.2,2.66)
  camera.fov=36
  camera.look_at(Vector3(3.94,.45,-.72))
  badge.position=Vector2(360,29)
  badge.size.x=455
  timer.text="SIN CORRECCIÓN" if clock<4.5 else "CON CORRECCIÓN"
  detail.text="Mismo desvío    /    0,44×"
 clock=fmod(clock+delta,18.3)
