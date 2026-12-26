extends Node3D
const white="fafff4"
const navy="101e38"


var runs=[]
var players=[]
var ball
var camera=Camera3D.new()
var clock=0.
var timer=Label.new()
var materials={}
var detail=Label.new()
var badge=ColorRect.new()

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

var paused=false
var compare=false
var sprint_only=false
var rate=1.
var azimuth=.35
var elevation=.06
var distance=4.4
var hint=Label.new()
var panel=ColorRect.new()
var worker=Thread.new()
var status=""
var run_label="APOYO"
var baseline=[]
var selected=0
var timeline=HSlider.new()
var dragging=false
var local_engine=false
var output=""
var py=""
var exe=""

func read_run(path):
 var data=[]
 var file=FileAccess.open(path,FileAccess.READ)
 if not file:return data
 while not file.eof_reached():
  var row=file.get_line()
  if row.length():
   var values=row.split_floats(",")
   if values.size()!=100:return []
   data.append(values)
 return data if data.size()==1600 else []

const TITLES=["Sprint","Zigzag entre postes","Frenada y vuelta","Regate 1 contra 1","Pase y control","Cabezazo","Conducción entre conos","Tiro libre con arquero","El loco","Partido · 5 contra 5"]
const FILES=["","postes","vuelta","duelo","pases","cabeza","conos","libre"]
const STRIDE=203
var mode=0
var menu=OptionButton.new()
var posts=[]
var recording=PackedFloat32Array()
var duration=8.

func setup_drills():
 menu.position=Vector2(453,30)
 menu.size=Vector2(372,56)
 menu.add_theme_font_size_override("font_size",21)
 menu.get_popup().add_theme_font_size_override("font_size",21)
 for state in ["normal","hover","pressed","focus"]:
  var style=StyleBoxFlat.new()
  style.bg_color=Color("102239f5") if state=="normal" else Color("205066")
  style.content_margin_left=16
  menu.add_theme_stylebox_override(state,style)
 menu.add_theme_color_override("font_color",Color("e1fe77"))
 menu.focus_mode=Control.FOCUS_NONE
 for i in range(TITLES.size()):menu.add_item("%02d   ·   %s"%[i+1,TITLES[i]])
 add_child(menu)
 menu.item_selected.connect(select_drill)
 for i in range(2):
  var button=Button.new()
  button.text=["‹","›"][i]
  button.position=Vector2(831+50*i,30)
  button.size=Vector2(46,56)
  button.focus_mode=Control.FOCUS_NONE
  button.add_theme_font_size_override("font_size",28)
  button.pressed.connect(advance.bind(i*2-1))
  add_child(button)
 for n in range(6):
  var pole=pivot(self,Vector3(2.48512+4.970245*n,0,0))
  posts.append(pole)
  shape(pole,Vector3(0,.04,0),Vector3(.135,.08,.155),navy,1)
  shape(pole,Vector3(0,.81,0),Vector3(.026,1.55,.026),"ffb117",1)
  for y in [1.19,1.36,1.53]:shape(pole,Vector3(0,y,0),Vector3(.028,.08,.028),white,1)
 for k in range(2):
  var option=OptionButton.new()
  option.position=Vector2(453+201*k,95)
  option.size=Vector2(194,44)
  option.add_theme_font_size_override("font_size",18)
  option.add_theme_stylebox_override("normal",menu.get_theme_stylebox("normal").duplicate())
  option.add_theme_color_override("font_color",Color("e1fe77" if k==0 else "ff9c88"))
  option.focus_mode=Control.FOCUS_NONE
  for value in range(2-k,6-k):
   var role="en posesión" if k==0 else ("loco" if value==1 else "locos")
   option.add_item("%d   %s"%[value,role],value)
  option.select(2 if k==0 else 0)
  option.item_selected.connect(resize_rondo)
  add_child(option)
  sizes.append(option)
 select_drill(0)

var sizes=[]
var scenery=[]

func resize_rondo(_index):
 if mode==LIVE:select_drill(LIVE)

func advance(diff):
 select_drill(posmod(mode+diff,TITLES.size()))

const LIVE=8
const MATCH=9
var game
var rounds=0
var matches=0
var breaks=0

func select_drill(index,attack=-1):
 if index>0 and index<LIVE:
  var raw=FileAccess.get_file_as_bytes("res://"+FILES[index]+".bin")
  if raw.size()<STRIDE*8 or raw.size()%(STRIDE*4)!=0:
   menu.select(mode)
   push_error("Registro ausente o incompleto")
   return
  recording=raw.to_float32_array()
 if game:
  get_tree().paused=false
  Engine.time_scale=1.
  game.uniform(true)
  remove_child(game)
  game.queue_free()
  game=null
  for i in range(2,players.size()):
   for n in players[i]:n.visible=false
 for item in scenery:item.visible=index!=MATCH
 for option in sizes:option.visible=index==LIVE
 meter.visible=index<LIVE
 timeline.visible=index<LIVE
 mode=index
 menu.select(mode)
 duration=8. if mode in [0,LIVE,MATCH] else float(recording.size())/STRIDE*.01
 timeline.max_value=duration-.005
 paused=false
 clock=0.
 compare=false
 sprint_only=false
 rate=1.
 azimuth=[.35,-.48,.22,-.42,.12,.17,-.52,-1.30,0.,0.][mode]
 elevation=[.06,.72,.26,.49,.29,.13,.71,.25,.88,.92][mode]
 distance=[4.4,8.3,5.35,8.2,8.5,5.65,7.9,10.,22.5,43.][mode]
 for p in posts:p.visible=mode==1
 for c in cones:c.visible=mode==6
 for j in [10,12]:players[1][j].get_node("Glove").visible=mode==7
 ball.visible=mode>=3
 if mode>=LIVE:
  game=preload("res://loco.gd").new() if mode==LIVE else preload("res://partido.gd").new()
  if mode==LIVE:
   game.attackers=sizes[0].get_selected_id()
   game.defender_count=sizes[1].get_selected_id()
  if mode==MATCH:game.breakaway=attack
  game.process_mode=Node.PROCESS_MODE_PAUSABLE
  add_child(game)
  game.start(self,rounds*2.4 if mode==LIVE else matches)
  if mode==MATCH and attack<0:matches+=1
  if mode==LIVE:rounds+=1

func drill_frame(time):
 var frame=clampi(int(time*100.),0,int(recording.size()/STRIDE)-2)
 var p=recording.slice(frame*STRIDE,(frame+1)*STRIDE)
 var weight=clampf(time*100.-frame,0.,1.)
 for j in range(STRIDE):
  p[j]=lerpf(p[j],recording[(frame+1)*STRIDE+j],weight)
 return p

func follow(time):
 var k=clampi(roundi(time*100),0,int(recording.size()/STRIDE)-1)*STRIDE
 return Vector3(recording[k+7],0,-recording[k+8])

# Interpolating endpoint positions independently shortens rotating segments.
# Keep the sampled pelvis and orientations, then propagate rigid offsets.
func heading_pose(nodes):
 var hip=nodes[0]
 var chest=nodes[7]
 nodes[13].position=hip.position+chest.basis.y*.071
 chest.position=hip.position+chest.basis.y*.105
 nodes[8].position=chest.position+chest.basis.y*.455
 for k in range(2):
  var leg=1+k*3
  var arm=9+k*2
  var side=1-2*k
  nodes[leg].position=hip.position-hip.basis.z*side*.095
  nodes[leg+1].position=nodes[leg].position-nodes[leg].basis.y*.435
  nodes[leg+2].position=nodes[leg+1].position-nodes[leg+1].basis.y*.435
  nodes[arm].position=chest.position+chest.basis.y*.345-chest.basis.z*side*.215
  nodes[arm+1].position=nodes[arm].position-nodes[arm].basis.y*.294

func show_exercise():
 var p=drill_frame(clock)
 var pair=mode in [3,4,7]
 if ball.visible:pose(ball,p,0)
 for i in range(2):
  for j in range(14):
   var node=players[i][j]
   node.visible=i==0 or pair
   if node.visible:pose(node,p,7+98*i+7*j)
 var focus=Vector3.ZERO
 for k in range(-8,9):focus+=follow(clock+k*.015)/17.
 var radius=distance
 var target=ball.position
 var interval=minf(duration-.01,clock+.05)-maxf(0.,clock-.05)
 var speed=follow(clock+.05).distance_to(follow(clock-.05))*3.6/interval
 var note=("%.1f km/h"%speed).replace(".",",")
 if mode==3:
  var rival=players[1][0].position
  rival.y=0
  var separation=rival-focus
  focus+=separation.limit_length(5.)*.42
  radius+=minf(4.,separation.length()*.55)
  note="1  CONTRA  1"
 if mode==4:
  focus=Vector3(3.,0.,0.)
  note="PREPARACIÓN" if clock<.695 else ("CONTROL" if abs(drill_frame(clock+.025)[0]-drill_frame(clock-.025)[0])<.06 else "PASE")
 if mode==5:
  heading_pose(players[0])
  focus.x=target.x*.33
  focus.y=.30+.21*clampf(target.y-1.8,0.,1.1)
  radius+=maxf(0.,target.x-1.4)*.61+maxf(0.,target.y-1.85)*.8
  note="CENTRO" if clock<.98 else "CABECEO"
 if mode==6:
  focus.x=lerpf(focus.x,target.x,.38)
  focus.z=lerpf(focus.z,target.z,.38)
  note="5  CONOS"
 if mode==7:
  var progress=smoothstep(1.12,2.10,clock)
  focus=Vector3(22.,.45,0.).lerp(Vector3(41.5,.36,0.),progress)
  radius*=1.13-.25*progress
  note="TIRO LIBRE" if clock<1.98 else "ATAJADA"
 focus.y+=.92
 camera.position=focus+radius*Vector3(sin(azimuth)*cos(elevation),sin(elevation),cos(azimuth)*cos(elevation))
 camera.fov=36.
 camera.look_at(focus)
 timer.text="FMGPT   /   ENTRENAMIENTO"
 detail.text=("%.2f de %.2f s    ·    %s"%[clock,duration,"Pausa" if paused else "×"+str(rate)]).replace(".",",")
 contact.text=note
 meter.size=Vector2(396*clock/duration,3)
 hint.text="Q / E   Ejercicio       Espacio   Pausa       ← →   Paso       1 2 3   Ritmo       R   Reiniciar       Ratón   Girar / zoom       H   Ayuda"

func _ready():
 process_mode=Node.PROCESS_MODE_ALWAYS
 baseline=read_run("res://serie_run.csv")
 runs=[baseline,read_run("res://antes_run.csv")]
 var root=ProjectSettings.globalize_path("res://").path_join("..").simplify_path()
 py=root.path_join("python/python.exe")
 exe=root.path_join("motor/play.exe")
 if not FileAccess.file_exists(py):
  py=root.path_join(".venv/Scripts/python.exe")
  exe=root.path_join("build/enlace/play.exe")
 if OS.get_name()=="Linux":
  py=root.path_join(".venv/bin/python")
  exe=root.path_join("build/enlace/play")
 if OS.has_environment("FMGPT_PYTHON"):
  py=OS.get_environment("FMGPT_PYTHON")
 local_engine=FileAccess.file_exists(py) and FileAccess.file_exists(exe)
 output=ProjectSettings.globalize_path("user://run-"+str(OS.get_process_id()))
 DirAccess.make_dir_recursive_absolute(output)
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
 var start_scenery=get_child_count()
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
 for i in range(start_scenery,get_child_count()):scenery.append(get_child(i))
 person(0)
 person(1)
 for i in range(8):person(0)
 for i in range(2,players.size()):
  for n in players[i]:n.visible=false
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

 for n in range(1,6):
  var point=Vector3(3.75*n,0,0)
  var c=pivot(self,point)
  cones.append(c)
  shape(c,Vector3(0,.012,0),Vector3(.245,.023,.245),"f35b18")
  shape(c,Vector3(0,.13,0),Vector3(.024,.24,.105),"ff681c",1)
  shape(c,Vector3(0,.143,0),Vector3(.055,.05,.072),"fff5cd",1)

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
 panel.color=Color("102239ec")
 panel.position=Vector2(32,649)
 panel.size=Vector2(1216,53)
 add_child(panel)
 panel.add_child(timeline)
 timeline.position=Vector2(0,-21)
 timeline.size=Vector2(1216,18)
 timeline.focus_mode=Control.FOCUS_NONE
 timeline.min_value=0
 timeline.max_value=7.995
 timeline.step=.005
 timeline.value_changed.connect(seek)
 panel.add_child(hint)
 hint.position=Vector2(18,13)
 hint.add_theme_font_size_override("font_size",18)
 contact_bg.color=Color("dafa68")
 contact.modulate=Color(navy)
 setup_drills()
 if "--loco" in OS.get_cmdline_user_args():select_drill(LIVE)
 if "--partido" in OS.get_cmdline_user_args():select_drill(MATCH)

func pose(node,p,j):
 node.position=Vector3(p[j],p[j+2],-p[j+1])
 node.quaternion=Quaternion(p[j+4],p[j+6],-p[j+5],p[j+3]).normalized()

func sample_pose(data,t):
 var k=clampi(int(t*200),0,data.size()-2)
 var p=data[k].duplicate()
 for j in range(p.size()):p[j]=lerpf(p[j],data[k+1][j],clampf(t*200-k,0.,1.))
 return p


func seek(time):
 paused=true
 clock=time
 if clock<2.65 or clock>=4.35:sprint_only=false

func recalculate(speed):
 if worker.is_started():return
 if not local_engine:
  status="Falta el motor local. Usá el paquete Windows."
  return
 selected=speed
 status="Calculando %d km/h en tu PC…"%speed
 var args=[ProjectSettings.globalize_path("res://generar.py"),exe,output,str(speed)]
 if worker.start(simulate.bind(py,args))!=OK:status="No se pudo iniciar el cálculo"

func simulate(binary,args):
 var log_lines=[]
 var code=OS.execute(binary,args,log_lines,true)
 if code!=0:printerr(log_lines)
 return code

func _exit_tree():
 if worker.is_started():worker.wait_to_finish()

func _input(ev):
 if ev is InputEventMouseButton and ev.button_index==MOUSE_BUTTON_LEFT:
  dragging=ev.pressed and ev.position.y>(140 if mode==LIVE else 110) and (not panel.visible or ev.position.y<622)
 if ev is InputEventMouseMotion and dragging and ev.button_mask & MOUSE_BUTTON_MASK_LEFT:
  azimuth-=ev.relative.x*.008
  elevation=clampf(elevation+ev.relative.y*.006,.025,1.48)
 if ev is InputEventMouseButton and ev.pressed:
  if ev.button_index==MOUSE_BUTTON_WHEEL_UP:distance=maxf(2.15,distance-(.72 if game else .24))
  if ev.button_index==MOUSE_BUTTON_WHEEL_DOWN:distance=minf(62. if mode==MATCH else (32. if game else 14.),distance+(.72 if game else .24))
 if ev is InputEventKey and ev.pressed and not ev.echo:
  if ev.keycode in [KEY_Q,KEY_E]:
   advance(-1 if ev.keycode==KEY_Q else 1)
   return
  if mode!=0 and ev.keycode in [KEY_S,KEY_C,KEY_F1,KEY_F2,KEY_F3]:return
  if game and ev.keycode in [KEY_LEFT,KEY_RIGHT]:return
  if game and ev.keycode==KEY_T:
   game.close_view=not game.close_view
   return
  if mode==MATCH and ev.keycode==KEY_A:
   select_drill(MATCH,breaks)
   breaks+=1
   return
  if game and ev.keycode==KEY_R:
   select_drill(mode)
   return
  match ev.keycode:
   KEY_SPACE:paused=not paused
   KEY_LEFT,KEY_RIGHT:
    paused=true
    clock=clampf(clock+(.005 if ev.keycode==KEY_RIGHT else -.005),0.,duration-.005)
   KEY_1:rate=1.
   KEY_2:rate=.5
   KEY_3:rate=.25
   KEY_S:
    sprint_only=not sprint_only
    clock=2.65 if sprint_only else 0.
   KEY_C:
    compare=not compare
    if compare:
     azimuth=0.
     distance=4.45
   KEY_R:clock=2.65 if sprint_only else 0.
   KEY_H:panel.visible=not panel.visible
   KEY_V:
    azimuth=0. if azimuth>1. else PI/2.
    elevation=.06
   KEY_F1:recalculate(18)
   KEY_F2:recalculate(21)
   KEY_F3:recalculate(25)
   KEY_ESCAPE:get_tree().quit()
  if game:
   get_tree().paused=paused
   Engine.time_scale=rate

func _process(delta):
 if worker.is_started() and not worker.is_alive():
  var ok=worker.wait_to_finish()==0
  var data=read_run(output.path_join("serie_run.csv")) if ok else []
  var old=read_run(output.path_join("antes_run.csv")) if ok else []
  if data.size()==1600 and old.size()==1600:
   runs[1]=old
   runs[0]=data
   run_label="LOCAL   ·   %d km/h"%selected
   if mode==0:
    compare=false
    paused=false
    clock=2.65 if sprint_only else 0.
   status=""
  else:status="Falló el cálculo. Se conserva la toma."
 if game:
  game.render(delta)
  return
 if not paused:
  clock+=delta*rate
  if sprint_only:clock=wrapf(clock,2.65,4.35)
  else:clock=fmod(clock,duration)
 timeline.set_value_no_signal(clock)
 if mode!=0:
  show_exercise()
  return
 var p=sample_pose(runs[0],clock)
 var focus=Vector3(p[2],.91,4.)
 for i in range(2):
  var f=p if i==0 else sample_pose(runs[1],clock)
  for j in range(14):
   var node=players[i][j]
   node.visible=i==0 or compare
   pose(node,f,2+7*j)
   if compare:node.position.x+=p[2]-f[2]+(1.2 if i==0 else -1.2)
 camera.position=focus+distance*Vector3(sin(azimuth)*cos(elevation),sin(elevation),cos(azimuth)*cos(elevation))
 camera.fov=36.
 camera.look_at(focus)
 timer.text="ENLACE   /   APOYO" if compare else "FMGPT   /   "+run_label
 detail.text=status if status else ("%.3f s     ·     %s     ·     %s"%[clock,"Pausa" if paused else "×"+str(rate),"Sprint" if sprint_only else "Carrera completa"]).replace(".",",")
 contact.text=("Rojo %.1f  /  Azul %.1f"%[sample_pose(runs[1],clock)[1]*3.6,p[1]*3.6]).replace(".",",") if compare else ("%.1f km/h"%[p[1]*3.6]).replace(".",",")
 meter.size=Vector2(396*clock/8.,3)
 hint.text="Espacio  Pausa     ← →  Paso     1 2 3  Ritmo     S  Sprint     C  Comparar     V  Vista     Ratón  Girar / zoom     "+("F1 F2 F3  Simular 18 / 21 / 25" if local_engine else "R  Reiniciar")
