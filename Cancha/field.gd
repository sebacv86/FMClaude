extends Node3D
const white="fafff4"
const navy="101e38"
var poses=[]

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
var cones=[]
var meter=ColorRect.new()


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
 for j in range(14):nodes.append(pivot(self,Vector3.ZERO))
 players.append(nodes)
 form(nodes[0],shorts,[[-.102,.085,.148,0],[-.016,.119,.17,-.011],[.104,.108,.154,0]])
 var chest=nodes[7]
 form(nodes[13],shirt,[[-.051,.115,.153,0],[.007,.125,.166,0],[.075,.115,.161,0],[.177,.119,.182,0],[.18,0,0,0]])
 form(chest,shirt,[[.084,0,0,0],[.088,.117,.169,0],[.21,.121,.192,0],[.324,.14,.211,.009],[.393,.103,.204,0],[.442,.077,.087,0],[.442,0,0,0]])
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
  var hand=pivot(forearm,Vector3(0,-.267,0))
  hand.rotation.z=-.14
  form(hand,skin,[[-.151,0,0,.012],[-.131,.033,.023,.011],[-.079,.043,.029,.003],[-.026,.037,.026,0],[.014,.024,.026,0]])
  shape(hand,Vector3(.035,-.069,0),Vector3(.026,.067,.029),skin).rotation.z=.26
  form(forearm,skin,[[-.287,.025,.025,0],[-.263,.029,.029,0],[-.104,.048,.042,0],[-.045,.051,.049,0],[.02,.039,.043,0]])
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
 for name in ["ritmo","zig","pulso","uno","dos","tres"]:
  if not FileAccess.file_exists("res://"+name+"_run.csv"):continue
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
 for j in [10,12]:
  var glove=shape(players[1][j],Vector3(0,-.359,0),Vector3(.061,.155,.065),"d7fc69",1)
  glove.visible=false
  glove.name="Glove"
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
 meter.color=Color("ddfc58")
 badge.add_child(meter)
 meter.position=Vector2(0,79)
 for n in range(1,6):
  var point=Vector3(3.75*n,0,0)
  var c=pivot(self,point)
  cones.append(c)
  shape(c,Vector3(0,.012,0),Vector3(.245,.023,.245),"f35b18")
  shape(c,Vector3(0,.13,0),Vector3(.024,.24,.105),"ff681c",1)
  shape(c,Vector3(0,.143,0),Vector3(.055,.05,.072),"fff5cd",1)

func pose(node,p,j):
 node.position=Vector3(p[j],p[j+2],-p[j+1])
 node.quaternion=Quaternion(p[j+4],p[j+6],-p[j+5],p[j+3]).normalized()

func at(t):
 return poses[clampi(roundi(t*200),0,poses.size()-1)]

func sample_pose(data,t):
 var k=clampi(int(t*200),0,data.size()-2)
 var p=data[k].duplicate()
 for j in range(p.size()):p[j]=lerpf(p[j],data[k+1][j],clampf(t*200-k,0.,1.))
 return p

func _process(delta):
 var sec=clock+.00001

 var ch=0
 if clip=="all":
  ch=0 if sec<7. else (1 if sec<20. else (2 if sec<26. else 3))
  sec-=[0.,7.,20.,26.][ch]
 else:ch=["ritmo","zig","pulso","arco"].find(clip)
 for j in [10,12]:players[1][j].get_node("Glove").visible=ch==3
 var t=sec
 var rate=1.
 var view=Vector3(0,1.45,4.65)
 var label=""
 var note=""
 var idx=ch
 var height=.83
 match ch:
  0:
   view=Vector3(3.6,1.52,3.2).lerp(Vector3(.5,1.37,4.75),smoothstep(.8,3.6,t))
   view=view.lerp(Vector3(-2.,1.77,4.9),smoothstep(4.75,6.95,t))
   label="01    CARRERA SIN PELOTA"
   note="TROTE" if t<2.65 else ("ACELERACIÓN" if t<3.9 else "VELOCIDAD MÁXIMA")
  1:
   label="02    ZIGZAG    /    5 CONOS"
   view=Vector3(-3.7,4.1,5.2).lerp(Vector3(1.3,4.94,5.5),smoothstep(1.,5.8,t))
   view=view.lerp(Vector3(-2.5,2.65,5.1),smoothstep(7.,11.,t))
  2:
   label="03    CONTACTO DE BRAZOS"
   if sec>3.5:
    rate=.28
    t=2.1+(sec-3.5)*rate
    view=Vector3(4.12,1.54,.9)
    note="REPETICIÓN"
   else:
    view=Vector3(1.7,1.72,4.8).lerp(Vector3(3.85,2.,3.26),smoothstep(1.,2.6,t))
    note="DISPUTA"
  3:
   var shot=mini(2,int(sec/4.))
   idx=3+shot
   rate=.65
   t=(sec-shot*4.)*rate
   label="04    TIRO LIBRE    /    20 M"
   note="REMATE    %02d"%[shot+1]
 poses=runs[idx]
 var p=sample_pose(poses,t)
 for c in cones:c.visible=ch==1
 ball.visible=ch!=0
 pose(ball,p,1)
 for i in range(2):
  for j in range(14):
   var node=players[i][j]
   node.visible=i==0 or ch>=2
   pose(node,p,8+91*i+7*j if j<13 else 235+7*i)
 var center=Vector3.ZERO
 for n in range(-36,37,2):
  var f=at(t+n*.005)
  var a=Vector3(f[8],0,-f[9])
  var b=Vector3(f[1],0,-f[2])
  var d=Vector3(f[99],0,-f[100])
  var point=a
  if ch==1:point=a.lerp(b,.45)+Vector3(.4,0,0)
  if ch==2:point=a.lerp(d,.5*smoothstep(1.38,2.15,t)).lerp(b,.24)
  center+=point/37.
 if ch==1:note="%02d    TOQUES"%int(round(p[190]))
 if ch==2 and t>=2.34 and t<2.58:note="CARGA LATERAL"
 if ch==3:
  var flight=smoothstep(1.10,2.07,t)
  var sign_side=-1. if idx==3 else 1.
  var start=Vector3(13.6,2.14,1.45*sign_side)
  var finish=Vector3(29.2,2.8,.4*sign_side)
  if idx==5:
   start=Vector3(15.4,2.36,2.5)
   finish=Vector3(29.7,2.75,3.1)
  camera.position=start.lerp(finish,flight)
  camera.fov=38.+flight*3.
  var eye=Vector3(21.9,.87,0).lerp(Vector3(41.6,1.17,0),flight)
  camera.look_at(eye)
  if t>=1.94 and p[1]<41.2 and p[1]<at(t-.02)[1]:note="ATAJADA"
  if p[1]>42.11:note="GOL"
 else:
  camera.position=center+view
  camera.fov=35.
  camera.look_at(center+Vector3(0,height,0))
 timer.text=label
 detail.text=("Azul    %.1f km/h     ·     %.2f s     ·     ×%.2f"%[p[194]*3.6,t,rate]).replace(".",",")
 meter.size=Vector2(396*clampf(p[194]/7.,0.,1.),3)
 contact_bg.color=Color("dafa68")
 contact.modulate=Color(navy)
 contact.text=note
 clock+=delta
 if clock>=(38. if clip=="all" else [7.,13.,6.,12.][ch])-.00001:clock=0.
