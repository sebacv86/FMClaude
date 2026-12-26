extends Node3D
const white="fafff4"
const navy="101e38"
var poses=[]
var dots=[]
var runs=[]
var players=[]
var ball
var camera=Camera3D.new()
var clock=0.
var timer=Label.new()
var materials={}
var detail=Label.new()
var badge=ColorRect.new()
var clip="all"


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

var contact=Label.new()
var contact_bg=ColorRect.new()
func goal():
 for z in [-3.72,3.72]:
  shape(self,Vector3(42,1.25,z),Vector3(.06,2.5,.06),white,1)
  shape(self,Vector3(43.9,1.25,z),Vector3(.026,2.5,.026),white,1)
  shape(self,Vector3(42.95,2.47,z),Vector3(1.9,.036,.036),white)
 shape(self,Vector3(42,2.5,0),Vector3(.06,7.56,.06),white,1).rotation.x=PI/2
 var net=ImmediateMesh.new()
 var wire=StandardMaterial3D.new()
 wire.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
 wire.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
 wire.albedo_color=Color(1,1,1,.47)
 net.surface_begin(Mesh.PRIMITIVE_LINES,wire)
 for i in range(51):
  var z=lerpf(-3.72,3.72,i/50.)
  for p in [Vector3(42,2.47,z),Vector3(43.9,2.47,z),Vector3(43.9,2.47,z),Vector3(43.9,0,z)]:net.surface_add_vertex(p)
 for i in range(17):
  var y=lerpf(0,2.47,i/16.)
  for z in [-3.72,3.72]:
   net.surface_add_vertex(Vector3(42,y,z))
   net.surface_add_vertex(Vector3(43.9,y,z))
  net.surface_add_vertex(Vector3(43.9,y,-3.72))
  net.surface_add_vertex(Vector3(43.9,y,3.72))
 for i in range(1,14):
  var x=lerpf(42,43.9,i/13.)
  for z in [-3.72,3.72]:
   net.surface_add_vertex(Vector3(x,0,z))
   net.surface_add_vertex(Vector3(x,2.47,z))
  net.surface_add_vertex(Vector3(x,2.47,-3.72))
  net.surface_add_vertex(Vector3(x,2.47,3.72))
 net.surface_end()
 var mi=MeshInstance3D.new()
 mi.mesh=net
 add_child(mi)

func _ready():
 var args=OS.get_cmdline_user_args()
 if args.size():clip=args[0]

 for name in ["uno","dos","tres"]:
  var file=FileAccess.open("res://"+name+"_run.csv",FileAccess.READ)
  var data=[]
  while not file.eof_reached():
   var row=file.get_line()
   if row.length():data.append(row.split_floats(","))
  runs.append(data)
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
 sun.directional_shadow_max_distance=33
 for j in range(-12,21):
  shape(self,Vector3(j*3,-.06,0),Vector3(3,.12,52),["226b3d","29763f"][j%2])
 for x in [0.,20.,30.]:
  for z in [-7.5,7.5]:
   shape(self,Vector3(x,.008,z),Vector3(.055,.01,1.08),white)
   shape(self,Vector3(x,.032,z),Vector3(.24,.055,.24),"ff4312")
   shape(self,Vector3(x,.17,z),Vector3(.027,.26,.095),"ff6b17",1)
   shape(self,Vector3(x,.19,z),Vector3(.043,.046,.064),white,1)
 for z in [-8.5,8.5]:
  shape(self,Vector3(15,.002,z),Vector3(95,.004,.085),white)
 shape(self,Vector3(42,.002,0),Vector3(.105,.005,44),white)
 shape(self,Vector3(31,.006,0),Vector3(.11,.009,.11),white,1)
 for dim in [Vector2(16.5,20.16),Vector2(5.5,9.16)]:
  shape(self,Vector3(42-dim.x,.003,0),Vector3(.095,.005,dim.y*2),white)
  for z in [-dim.y,dim.y]:
   shape(self,Vector3(42-dim.x*.5,.003,z),Vector3(dim.x,.005,.095),white)
 for j in range(-27,28):
  var a=j*.033
  shape(self,Vector3(31-9.15*cos(a),.002,9.15*sin(a)),Vector3(.095,.004,.315),white).rotation.y=a
 for j in range(-16,26):
  var x=j*2.
  shape(self,Vector3(x,.55,-10.3),Vector3(1.99,1.10,.2),[navy,"173d49","235364"][j%3])
  shape(self,Vector3(x,1.1,-10.3),Vector3(1.99,.04,.21),"ccff69")
  for row in range(2):
   var z=-13-row*6
   shape(self,Vector3(x,1,z),Vector3(.34,2,.34),"68563c")
   shape(self,Vector3(x,2.8,z),Vector3(.18,4.9+sin(j*8)+row*2.,2.1),["215036","256744","428851"][abs(j+row)%3],1)
  shape(self,Vector3(x,2,-10.5),Vector3(.039,4,.039),navy)
 for y in [1.4,2.6,3.95]:
  shape(self,Vector3(18,y,-10.5),Vector3(65,.03,.03),navy)
 for j in range(-12,13):
  var z=j*2.
  shape(self,Vector3(48,.57,z),Vector3(.2,1.14,1.99),[navy,"173d49","235364"][abs(j)%3])
  shape(self,Vector3(48,1.15,z),Vector3(.21,.042,1.99),"ccff69")
  shape(self,Vector3(51,2.1,z),Vector3(.16,5.+sin(j*7),2.1),["235c38","307446"][abs(j)%2],1)
 goal()
 person(0)
 person(1)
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
 for j in range(17):
  dots.append(shape(self,Vector3.ZERO,Vector3(.065,.012,.065),"ddfc58"))
 badge.position=Vector2(32,30)
 badge.size=Vector2(396,80)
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
 contact_bg.position=Vector2(950,30)
 contact_bg.size=Vector2(298,56)
 add_child(contact_bg)
 contact_bg.add_child(contact)
 contact.position=Vector2(16,13)
 contact.add_theme_font_size_override("font_size",21)
func pose(node,p,j):
 node.position=Vector3(p[j],p[j+2],-p[j+1])
 node.quaternion=Quaternion(p[j+4],p[j+6],-p[j+5],p[j+3]).normalized()

func at(t):
 return poses[clampi(roundi(t*200),0,poses.size()-1)]

func _process(delta):
 var sec=clock+.00001
 var chapter=0 if sec<5 else (1 if sec<13.5 else 2)
 poses=runs[chapter]
 var slow=(sec>=9 and sec<13.5) or sec>=18.5
 var t=sec
 if chapter==1:t=2.53+(sec-9)*.4 if slow else 1.+(sec-5.)
 if chapter==2:t=5.04+(sec-18.5)*.4 if slow else 2.65+(sec-13.5)
 var victim=0 if chapter==1 else 1
 var fall=poses[-1][201+8*victim]
 if fall<0:fall=100.
 var down=smoothstep(fall-.05,fall+.85,t)
 var k=clampi(int(t*200),0,poses.size()-2)
 var p=poses[k].duplicate()
 for j in range(p.size()):p[j]=lerpf(p[j],poses[k+1][j],clampf(t*200-k,0.,1.))
 pose(ball,p,1)
 for i in range(2):
  for j in range(13):pose(players[i][j],p,8+91*i+7*j)
 var center=Vector3.ZERO
 var spread=0.
 for n in range(-44,45,2):
  var f=at(t+n*.005)
  var a=Vector3(f[8],0,-f[9])
  var d=Vector3(f[99],0,-f[100])
  var mid=(a+d)*.5
  var tracked=a if victim==0 else d
  var focus=mid.lerp(tracked,.76 if slow else .93*down)
  if chapter==0:focus=mid.lerp(d,1.-smoothstep(1.23,2.68,t))
  center+=focus/45.
  spread+=a.distance_to(d)/45.
 var wide=smoothstep(1.7,9.,spread)*(1.-down)
 if chapter==0:wide*=smoothstep(.72,1.7,t)
 var view=[Vector3(-1.15,2.4,5.65),Vector3(-1.5,2.3,5.9),Vector3(-3.8,3.75,3.44)][chapter]
 camera.position=center+view*(1.+wide*.93)
 camera.fov=35.
 camera.look_at(center+Vector3(0,.79-.39*down,0))
 if slow:
  camera.position=center+(Vector3(-2.15,1.65,3.82) if chapter==1 else Vector3(-4.35,1.82,-1.46))
  camera.look_at(center+Vector3(0,.81-.47*down,0))
  camera.fov=34.
 timer.text=["01    FRENO Y GIRO","02    APOYO FALLIDO","03    CHOQUE EN CARRERA"][chapter]
 var speed="Cámara lenta   ×0,4" if slow else "Tiempo real"
 var who="Azul" if victim==0 else "Rojo"
 var velocity=p[194+victim]*3.6
 if t>=fall:
  var prev=at(t-.025)
  var root=8+91*victim
  velocity=Vector2(p[root]-prev[root],p[root+1]-prev[root+1]).length()*144.
 detail.text=("%s    /    %s  %.1f km/h"%[speed,who,velocity]).replace(".",",")
 var loss=p[200+8*victim]
 contact_bg.color=Color("102239ef")
 contact.modulate=Color.WHITE
 contact.text="EN CARRERA"
 if t>=fall:
  contact.text="CAÍDA" if p[10+91*victim]>.22 or p[66+91*victim]>.39 else "EN EL SUELO"
  contact_bg.color=Color("c83934")
 elif loss>.28:
  contact.text="TROPIEZO" if chapter!=2 else "DESEQUILIBRIO"
  contact_bg.color=Color("ffbc53")
  contact.modulate=Color(navy)
 elif chapter==0 and t>3.3:
  contact.text="RECUPERA EL PASO"
  contact_bg.color=Color("dafa68")
  contact.modulate=Color(navy)
 elif p[194+victim]<at(t-.13)[194+victim]-.48:contact.text="FRENADA"
 clock=snappedf(clock+delta,.00000001)
 if clock>=22.99999:clock=0.
