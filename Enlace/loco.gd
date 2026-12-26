extends Node3D
# Live drill. Positions and tactics use the XZ plane, in metres.
const CENTER=Vector2(12,0)
const HOME=[Vector2(-4,-3),Vector2(4,-3),Vector2(4,3),Vector2(-4,3)]
const UP=Vector3.UP
const CHASE_SPEED=4.18
var ball=RigidBody3D.new()
var squad=[]
var red=4
var guards=[]
var attackers=4
var defender_count=1
var bounds=Vector2(5.94,4.94)
var pitch=false
var contain_until=0.
var restart_due=false
var entitled=-1
var lanes={}
var shot=false
var shot_owner=-1
var kickoff=0
var holder=-1
var responsible=0
var target=-1
var elapsed=0.
var changes=0
var passes=0
var streak=0
var last_touch=-1
var touched_at=-10.
var stable=0.
var previous=-1
var next_plan=0.
var host
var labels=[]
var focus=Vector3(12,.5,0)
var seed_angle=0.
var switch_time=-5.
var last_result=""
var sent=false
var click_count=0
var first_attempts=0
var first_completed=0
var first_flight=false
var third_man=0
var close_view=false
var direct=-1
var outlet=-1
var impact_time=0.
var impact=Vector2.ZERO
var normal=Vector2.ZERO
var hit_point=Vector2.ZERO
var clean=false
var flash_until=-1.
var duels=0
var feints=0
var cuts=0
var jockey_time=0.
var next_read=0.
var defense_goal=CENTER
var tactic=""
var intercepted=false
var shields=0
var releases_after_feint=0
var surfaces={"Interior":0,"Suela":0,"Exterior":0,"Otros":0}
var contact_name=""
var notice=""

class Player:
 var pos:Vector2
 var velocity=Vector2.ZERO
 var face:Vector2
 var home:Vector2
 var support:Vector2
 var boots=[]
 var phase=0.
 var turn=0.
 var lean=Vector2.ZERO
 var speed=0.
 var pressure=0.
 var side_step=0.
 var backward=0.
 var shield=0.
 var sell=0.
 var decoy=Vector2.ZERO
 var fake_start=-10.
 var fake_side=0.
 var crouch=0.
 var plant=0.
 var strike_weight=0.
 var waist_y=.865
 var trunk=Quaternion.IDENTITY
 var start_pose=true
 var arm_load=0.
 var yaw_bias=0.
 var head_pitch=0.
 var openings=[0.,0.]
 var braced=false
 var pivot=null
 var set_down=0.
 var pivot_yaw=0.
 var jolt=Vector2.ZERO
 var sole_until=-1.
 var sole_point=Vector2.ZERO
 var next_sole=0.
 var anchors=[null,null]
 var air=[-1.,-1.]
 var liftoff=[Vector2.ZERO,Vector2.ZERO]
 var stance_yaw=[0.,0.]
 var lifted=[false,false]
 var cadence=5.
 var look=0.
 var foot=0
 var aim=Vector2.RIGHT
 var kick_until=-1.
 var ready=0.
 var pick=-1
 var strike=Vector2.ZERO
 var power=0.
 var kit=[]
 var shorts=[]

func plane(p):
 return Vector2(p.x,p.z)

func at(p,h):
 return Vector3(p.x,h,p.y)

func body(node,pos,size,bounce):
 var collision=CollisionShape3D.new()
 var shape=BoxShape3D.new()
 shape.size=size
 collision.shape=shape
 node.add_child(collision)
 node.position=pos
 node.physics_material_override=PhysicsMaterial.new()
 node.physics_material_override.bounce=bounce
 node.physics_material_override.friction=.48
 add_child(node)
 return node

# Containment net for deflections that clear the kickboards.
func net(edge,size):
 var base=edge+UP*.22
 body(StaticBody3D.new(),base+UP*2.,Vector3(size.x,4.,size.z),.03)
 var wire=ImmediateMesh.new()
 var mat=StandardMaterial3D.new()
 mat.albedo_color=Color("12334833")
 mat.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
 mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
 wire.surface_begin(Mesh.PRIMITIVE_LINES,mat)
 var span=Vector3.RIGHT*13. if size.x>1 else Vector3.BACK*11.
 for j in range(11):
  var row=base+UP*.4*j
  wire.surface_add_vertex(row-span*.5)
  wire.surface_add_vertex(row+span*.5)
 for j in range(31):
  var point=base+span*(j/30.-.5)
  wire.surface_add_vertex(point)
  wire.surface_add_vertex(point+UP*4.)
 wire.surface_end()
 var mesh=MeshInstance3D.new()
 mesh.mesh=wire
 mesh.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
 add_child(mesh)

func setup_ground():
 body(StaticBody3D.new(),at(CENTER,-.1),Vector3(16,.2,14),0.).set_meta("grass",true)
 for axis in [Vector2.RIGHT,Vector2.DOWN]:
  for side in [-1,1]:
   var edge=at(CENTER+axis*side*(6.5 if axis.x else 5.5),.22)
   var size=Vector3(.1,.44,11.) if axis.x else Vector3(13.1,.44,.1)
   var outward=at(axis*side,0.)
   body(StaticBody3D.new(),edge+outward*.35,size+outward.abs()*.7,.42)
   # A sloped return strip keeps low balls reachable with the instep.
   var strip=body(StaticBody3D.new(),edge-outward*.28-UP*.225,Vector3(.61,.08,11. if axis.x else 13.),.22)
   strip.basis=Basis(UP,-(axis*side).angle())*Basis(Vector3.BACK,.49)
   host.shape(strip,Vector3.ZERO,Vector3(.61,.08,11. if axis.x else 13.),"33835d")
   net(edge,size)
   host.shape(self,edge,size,"1b3948")
   host.shape(self,edge+UP*.22,Vector3(size.x,.02,size.z),"dcff70")

func spawn_player(a,i):
 if attackers==4:
  a.home=CENTER+HOME[i%4]
 else:
  var angle=TAU*i/attackers+.55
  a.home=CENTER+Vector2(4.25*cos(angle),3.55*sin(angle))
 a.pos=a.home
 if i in guards:
  var r=.6 if defender_count==1 else 1.55
  a.pos=CENTER+Vector2(r,0).rotated(seed_angle+(i-attackers)*TAU/defender_count)
 a.face=a.pos.direction_to(CENTER)

func start(view,angle):
 host=view
 seed_angle=angle
 guards=range(attackers,attackers+defender_count)
 red=guards.front()
 setup_ground()
 for i in range(attackers+defender_count):
  var a=Player.new()
  squad.append(a)
  spawn_player(a,i)
  a.support=a.pos
  a.phase=i*1.3
  a.trunk=Quaternion(UP,-a.face.angle())
  for k in range(2):
   var boot=AnimatableBody3D.new()
   boot.sync_to_physics=false
   boot.set_meta("player",i)
   boot.set_meta("side",2*k-1)
   boot.collision_mask=0
   a.boots.append(body(boot,at(a.pos+a.face.orthogonal()*(k*2-1)*.15,.085),Vector3(.257,.146,.113),.06))
  for joint in host.players[i]:
   joint.visible=true
   for part in joint.get_children():
    if part is MeshInstance3D and part.material_override.albedo_color.to_html(false) in ["1649cd","ce1f34"]:
     a.kit.append(part)
    if part is MeshInstance3D and part.material_override.albedo_color.to_html(false) in ["112859","391831"]:
     a.shorts.append(part)
  var label=Label3D.new()
  label.text=str(i+1)
  label.billboard=BaseMaterial3D.BILLBOARD_ENABLED
  label.font_size=56
  label.outline_size=13
  label.pixel_size=.0075
  add_child(label)
  labels.append(label)
 uniform()
 new_ball(squad[kickoff].pos+squad[kickoff].face*.435)

func new_ball(point):
 var sphere=CollisionShape3D.new()
 sphere.shape=SphereShape3D.new()
 sphere.shape.radius=.11
 ball.add_child(sphere)
 ball.mass=.43
 ball.position=at(point,.111)
 ball.physics_material_override=PhysicsMaterial.new()
 ball.physics_material_override.friction=.52
 ball.physics_material_override.bounce=.12
 ball.angular_damp=.36
 ball.linear_damp=.14
 ball.continuous_cd=true
 ball.max_contacts_reported=12
 ball.contact_monitor=true
 ball.body_entered.connect(touch)
 add_child(ball)

func uniform(reset=false):
 for i in range(squad.size()):
  var away=(i==1) if reset else ((i>=5) if pitch else (i in guards))
  var color="ce1f34" if away else "1649cd"
  if pitch and not reset and i in [4,9]:color="ffb729" if i==4 else "00b89b"
  for part in squad[i].kit:part.material_override.albedo_color=Color(color)
  for part in squad[i].shorts:
   part.material_override.albedo_color=Color("391831" if away else "112859")
  labels[i].modulate=Color("ff725d" if away else "ffffff")

func recover(i):
 guards[guards.find(i)]=responsible
 red=responsible
 squad[i].home=squad[red].home
 uniform()

# Plan with the observed incoming velocity. Commit only when the boot
# actually contacts the ball, never when the swing starts.
func anticipate(b,v):
 if direct>=0:
  if elapsed>impact_time+.08 or last_touch!=responsible or target!=direct:
   direct=-1
  return
 if not sent or not clean or target<0 or first_flight or last_touch!=responsible:return
 var a=squad[target]
 var d=a.pos-b
 var speed=v.length()
 if ball.position.y>.18 or speed<2.8 or d.length()>2.1:return
 var toward=-v.normalized()
 var eta=(-d.dot(toward)-.39)/speed
 if eta<.12 or eta>.34 or a.face.dot(toward)<.55:return
 var point=b+v*eta
 if (a.pos+a.velocity*.07).distance_to(point)>.51:return
 var score=-INF
 for j in range(squad.size()):
  if j==target or j in guards:continue
  var q=squad[j].pos+squad[j].velocity.limit_length(1.6)*.28
  var dir=point.direction_to(q)
  var space=lane(point,q)
  var length=point.distance_to(q)
  if space<.85 or length<2.7 or length>9.8 or dir.dot(toward)<.40:continue
  var value=minf(space,2.8)+dir.dot(toward)-.15*absf(length-6.)
  if j==responsible:
   if a.pos.distance_to(squad[red].pos)>3.75:continue
   value-=1.6
  if value>score:
   score=value
   outlet=j
   a.aim=dir
   a.power=clampf(length*.72+2.8-.14*speed,4.,9.)
   normal=(dir*a.power-v*.48).normalized()
 if score==-INF:return
 direct=target
 impact_time=elapsed+eta
 impact=point
 a.foot=int(a.face.orthogonal().dot(point-a.pos)>0)

# Express the sphere centre relative to the contacting box, and classify
# the nearest face using the normal from that box to the sphere.
func surface_at(boot,center):
 var p=boot.to_local(center)
 var half=boot.get_child(0).shape.size*.5
 var n=(p-p.clamp(-half,half)).normalized()
 var medial=n.z*boot.get_meta("side")
 if n.y<-.68:return "Suela"
 if medial>.64:return "Interior"
 if medial<-.64:return "Exterior"
 return "Otros"

func touch(other):
 if not other.has_meta("player"):
  if not other.has_meta("grass"):
   first_flight=false
   clean=false
   direct=-1
  return
 var i=other.get_meta("player")
 var a=squad[i]
 if i!=last_touch:stable=0.
 contact_name=surface_at(other,ball.global_position)
 if i in guards and sent and last_touch==responsible and i!=last_touch:
  intercepted=plane(ball.linear_velocity).length()>1. or squad[responsible].pos.distance_to(plane(ball.position))>1.3
 if i==responsible and target>=0 and elapsed<a.kick_until and not sent:
  sent=true
  clean=true
 elif i==direct and clean and last_touch==responsible and other==a.boots[a.foot] and absf(elapsed-impact_time)<.05:
  first_attempts+=1
  hit_point=plane(ball.position)
  # The previous pass ended with a deliberate redirection.
  passes+=1
  streak+=1
  previous=responsible
  responsible=i
  target=outlet
  first_flight=true
  a.strike=impact
  a.kick_until=elapsed+.055
  notice="DE PRIMERA  ·  %d → %d"%[i+1,outlet+1]
  flash_until=elapsed+.7
  clean=false
 else:
  clean=false
  if first_flight and i!=target:first_flight=false
 direct=-1
 last_touch=i
 touched_at=elapsed
 click_count+=1

func foot_gap(a,b):
 return minf(plane(a.boots[0].position).distance_to(b),plane(a.boots[1].position).distance_to(b))

func possession(b,v,dt):
 if holder>=0 and (squad[holder].pos.distance_to(b)>.79 or (last_touch!=holder and touched_at>elapsed-.08)):
  holder=-1
 if last_touch<0:return
 var a=squad[last_touch]
 if elapsed-touched_at>.65 or a.pos.distance_to(b)>.67 or (v-a.velocity).length()>1.85 or ball.position.y>.25 or elapsed<a.kick_until+.12:
  stable=0.
  return
 # A shared ball between two sets of boots is still contested.
 if last_touch in guards and squad[responsible].pos.distance_to(b)<.64:
  var old_gap=foot_gap(squad[responsible],b)
  if old_gap<.24 and old_gap<foot_gap(a,b)+.055:
   stable=0.
   return
 stable+=dt
 if stable<.16 or holder==last_touch:return
 # A controlled reception ends the current flight.
 holder=last_touch
 if contact_name!="":
  surfaces[contact_name]+=1
  if contact_name in ["Interior","Suela"] and flash_until<elapsed:
   notice="CONTROL  ·  "+contact_name.to_upper()
   flash_until=elapsed+.58
 if holder in guards:
  var old=holder
  recover(old)
  changes+=1
  if intercepted:cuts+=1
  next_read=0.
  streak=0
  previous=-1
  last_result="ROBO  %d → %d"%[old+1,red+1]
  switch_time=elapsed
 elif sent and holder!=responsible:
  if first_flight and holder==target and hit_point.distance_to(b)>1.6:
   first_completed+=1
   if previous!=holder:third_man+=1
  passes+=1
  streak+=1
  previous=responsible
 intercepted=false
 first_flight=false
 direct=-1
 sent=false
 responsible=holder
 target=-1
 a.pick=-1
 a.ready=elapsed+clampf(a.pos.distance_to(squad[red].pos)*.035,.09,.18)
 next_plan=0.
 a.braced=false
 a.fake_start=-10.
 if v.length()<1.75 and elapsed-switch_time>.85:consider_feint(a,b)

# Sell another real passing option only when a closing marker could bite.
func consider_feint(a,b):
 var marker=squad[red]
 var separation=marker.pos.distance_to(b)
 if separation<1.8 or separation>3.3 or marker.velocity.dot(marker.pos.direction_to(b))<.55:return
 var best=choose(holder,b)
 var exit_dir=b.direction_to(squad[best].pos)
 var value=-INF
 for j in range(squad.size()):
  if j in guards or j in [holder,best]:continue
  var option=b.direction_to(squad[j].pos)
  var angle=exit_dir.angle_to(option)
  if absf(angle)<.58 or absf(angle)>2.4:continue
  var score=option.dot(a.face)+option.dot(b.direction_to(marker.pos))
  if score>value:
   value=score
   a.decoy=option
   a.fake_side=signf(angle)
 if value<.35 or absf(exit_dir.angle_to(a.face))>1.55:return
 a.pick=best
 a.fake_start=elapsed
 a.ready=elapsed+.34
 feints+=1

func lane(b,q):
 # Estimate the smallest margin along the passing lane, including
 # the defender's momentum and the time available to close it.
 var margin=INF
 for guard in guards:
  margin=minf(margin,lane_margin(squad[guard],b,q))
 return margin

func lane_margin(rival,b,q):
 var margin=INF
 var travel=b.distance_to(q)/6.1
 for step in range(1,7):
  var u=step/6.
  var t=u*travel
  var predicted=rival.pos+rival.velocity*minf(t,.24)
  margin=minf(margin,predicted.distance_to(b.lerp(q,u))-maxf(t-.24,0.)*2.6)
 return margin

func plan(b):
 # Find a free passing lane in each support player's neighbourhood.
 for i in range(squad.size()):
  if i in guards or i==holder or i==target:continue
  var a=squad[i]
  var best=-INF
  for n in range(10):
   var q=a.home+Vector2(1.38,0).rotated(n*TAU/10.+seed_angle)
   var d=q.distance_to(b)
   var score=minf(3.,lane(b,q))+.28*minf(6.,q.distance_to(squad[red].pos))-.34*absf(d-6.)-.14*q.distance_to(a.pos)
   for j in range(squad.size()):
    if j not in guards and j!=i:score-=maxf(0.,3.-q.distance_to(squad[j].pos))
   if score>best:
    best=score
    a.support=q

func choose(i,b):
 var best=-INF
 var pick=-1
 for j in range(squad.size()):
  if j in guards or j==i:continue
  var q=squad[j].pos+squad[j].velocity.limit_length(1.2)*.18
  var d=q.distance_to(b)
  var score=minf(2.8,lane(b,q))*1.4+.22*q.distance_to(squad[red].pos)-.35*absf(d-6.3)
  score+=squad[i].face.dot(b.direction_to(q))*.8
  if j==previous:score-=.72
  if score>best:
   pick=j
   best=score
 return pick

func intercept(a,b,v,speed):
 for n in range(1,16):
  var t=n*.075
  var q=b+v*t*(1.-.13*t)
  if q.distance_to(a.pos)<speed*t+.44:return q
 return b+v*.36

# The marker reads visible body orientation and ball travel at 10 Hz.
# Do not read the next pass target, the decoy flag or the planned impact.
func read_play(b,v):
 var guard=squad[red]
 var gap=guard.pos.distance_to(b)
 var path=v.normalized()
 var speed=v.length()
 tactic="Presión"
 defense_goal=b+v.limit_length(2.)*.14
 if speed>1.85 and holder<0:
  var stop=1.1
  # Estimate the receiving line from the positions of moving teammates.
  for i in range(squad.size()):
   if i in guards:continue
   var delta=squad[i].pos-b
   var along=delta.dot(path)
   if along<.55 or absf(delta.cross(path))>1.15:continue
   stop=minf(stop,along/speed)
  for n in range(1,16):
   var t=n*.07
   if t>stop:break
   var q=b+v*t*(1.-.13*t)
   var offset=q-guard.pos
   var closing=guard.velocity.dot(offset.normalized())
   var ramp=clampf((CHASE_SPEED-closing)/13.,0.,t)
   var reach=closing*ramp+6.5*ramp*ramp+CHASE_SPEED*(t-ramp)
   if offset.length()<reach+.48:
    defense_goal=q+path*.36
    tactic="Corte"
    return
  var arrival=b+v*stop*(1.-.16*stop)
  defense_goal=arrival+arrival.direction_to(CENTER)*.42
  tactic="Anticipación"
  return
 if holder<0 or gap<.95:return
 var carrier=squad[holder]
 var cue=carrier.face.rotated(carrier.look*.48)
 var best=-INF
 var block=cue
 for i in range(squad.size()):
  if i==holder or i in guards:continue
  var dir=b.direction_to(squad[i].pos+squad[i].velocity*.25)
  var score=dir.dot(cue)+.42*dir.dot(b.direction_to(guard.pos))
  if score>best:
   block=dir
   best=score
 var covered=(carrier.pos-b).dot(b.direction_to(guard.pos))>.19
 var width=clampf(gap*.19,.25,.88)
 if covered:
  tactic="Contención"
  width=maxf(.52,width)
 defense_goal=b+block*width

# One presses. The others close different passing lanes and protect the centre.
func assign_markers(b):
 if guards.size()==1:return
 var closest=red
 var cost=INF
 for i in guards:
  var d=squad[i].pos.distance_to(b)-(.62 if i==red else 0.)
  if d<cost:
   closest=i
   cost=d
 red=closest
 lanes.clear()
 var used=[]
 for i in guards:
  if i==red:continue
  var best=INF
  var mark=-1
  var goal=CENTER
  for j in range(squad.size()):
   if j in guards or j==holder or j in used:continue
   var p=b.lerp(squad[j].pos,.64)
   var score=squad[i].pos.distance_to(p)
   if score<best:
    best=score
    goal=p
    mark=j
  used.append(mark)
  squad[i].support=goal
  lanes[i]=mark

# Two insteps can pin the ball against the inclined kickboard. Withdraw
# the feet and let gravity bring it off the slope before challenging again.
var pinned_time=0.
var retreat_until=-1.
var retreats=0
func read_board(b,v,dt):
 var edge=(b-CENTER).abs()
 if holder<0 and (edge.x>6.08 or edge.y>5.08) and v.length()<.32 and elapsed>retreat_until:
  pinned_time+=dt
  if pinned_time>.42:
   retreat_until=elapsed+.52
   retreats+=1
   pinned_time=0.
 else:pinned_time=0.

func _physics_process(dt):
 elapsed+=dt
 var b=plane(ball.position)
 var v=plane(ball.linear_velocity)
 possession(b,v,dt)
 if not pitch:read_board(b,v,dt)
 anticipate(b,v)
 if elapsed>=next_read:
  assign_markers(b)
  read_play(b,v)
  next_read=elapsed+.10
 if tactic=="Contención":jockey_time+=dt
 if elapsed>=next_plan:
  plan(b)
  next_plan=elapsed+.2
 resolve_shoulders(dt)
 var chaser=target
 if holder<0:
  var cost=INF
  for i in range(squad.size()):
   if i in guards:continue
   if pitch and i%5==4 and squad[i].pos.distance_to(b)>3.4:continue
   var d=squad[i].pos.distance_to(b+v*.48)
   if i==target and v.dot(squad[i].pos-b)>0:d-=4.
   if i==responsible and (target>=0 or shot) and elapsed<squad[i].kick_until+.46:d+=10.
   if d<cost:
    cost=d
    chaser=i
 for i in range(squad.size()):
  move_player(i,b,v,direct if direct>=0 else chaser,dt)

# Equal mass, low restitution, horizontal contact between torso proxies.
func resolve_shoulders(dt):
 for i in range(squad.size()):
  var a=squad[i]
  a.jolt*=exp(-dt*8.)
  for j in range(i):
   var other=squad[j]
   var d=a.pos-other.pos
   var axis=d.normalized()
   var width=.39+.09*(absf(a.face.cross(axis))+absf(other.face.cross(axis)))
   var approach=(other.velocity-a.velocity).dot(axis)
   if d.length()>width or approach<=0:continue
   var impulse=axis*approach*.55
   a.velocity+=impulse
   other.velocity-=impulse
   a.jolt+=impulse
   other.jolt-=impulse
   if pitch and approach>.6:
    # Turn the shoulders through oblique contact and take a recovery step.
    a.turn=clampf(a.turn+a.face.cross(impulse)*1.4,-6.,6.)
    other.turn=clampf(other.turn-other.face.cross(impulse)*1.4,-6.,6.)
    a.anchors=[null,null]
    other.anchors=[null,null]
   if approach>.8:duels+=1

func plant_width(_i):return .067

func strike_ready(_i,_b):return true

func strike_target(i,b,pick):
 return squad[pick].pos+squad[pick].velocity.limit_length(1.2)*.22

func launch(i,pick,b,q):
 target=pick
 squad[i].power=clampf(b.distance_to(q)*.68+3.75,5.,10.5)

func protected_keeper():return false

func reset_press(b):return b

func spacing(_i,goal,_b,_support):return goal

func move_player(i,b,v,chaser,dt):
 var a=squad[i]
 var gap=a.pos.distance_to(b)
 var towards=a.pos.direction_to(b)
 var chase=i==red or (holder<0 and i==chaser) or (not pitch and i in guards and gap<1.18)
 if pitch and protected_keeper():chase=false
 var speed=(5.9 if chase else 3.7) if pitch else (CHASE_SPEED if chase else 2.15)
 var goal=a.support
 var facing=towards
 var kicking=elapsed<a.kick_until
 var trap=false
 var stage=elapsed-a.fake_start
 var fake=holder==i and stage<.34
 a.sell=move_toward(a.sell,sin(PI*stage/.34)*a.fake_side if fake else 0.,dt*10.)
 a.shield=move_toward(a.shield,0.,dt*2.)
 if i==direct:
  facing=normal
  goal=impact+v.normalized()*.395
  trap=true
 elif kicking:
  facing=a.aim
  goal=a.pos
 elif holder==i:
  if a.pick<0 or (not fake and elapsed<a.ready+.045 and lane(b,squad[a.pick].pos)<.78):
   a.pick=choose(i,b)
  var pick=a.pick
  var q=strike_target(i,b,pick)
  a.aim=b.direction_to(q)
  facing=a.aim
  goal=b-a.aim*.40
  if pitch:goal-=a.aim.orthogonal()*(2*a.foot-1)*plant_width(i)
  # Step between pressure and the ball, release the stance for the pass.
  var threat=squad[red].pos-b
  if fake:
   facing=a.aim.rotated(a.sell*.79)
   goal=b-facing*.38
  if threat.length()<1.8 and (elapsed<a.ready or towards.dot(a.aim)<.65) and (not pitch or elapsed<a.ready+.26):
   if not a.braced:
    a.braced=true
    shields+=1
   goal=goal.lerp(b+threat.normalized()*.37,.48)
   a.shield=move_toward(a.shield,signf(a.face.cross(threat)),dt*6.)
  var moving_pass=pitch and v.length()<3.6 and v.dot(a.aim)>0. and gap<.58
  if elapsed>a.ready and gap<.70 and a.face.dot(a.aim)>.95 and (towards.dot(a.aim)>.89 or elapsed>a.ready+.34) and (v.length()<2. or moving_pass) and strike_ready(i,b):
   if stage<1.:releases_after_feint+=1
   a.strike=b+v*.045 if moving_pass else b
   launch(i,pick,b,q)
   holder=-1
   stable=0.
   a.kick_until=elapsed+.10
   kicking=true
 elif chase:
  var meet=intercept(a,b,v,speed)
  if i==target and v.length()>.85 and v.dot(a.pos-b)>0:
   # Meet the path from the side instead of running straight into the pass.
   meet=b+(a.pos-b).project(v)
   meet-=v.normalized()*.38
  var approaching=v.dot(towards)<-.6
  var line=-v.normalized() if approaching else towards
  if gap<1.5 and approaching and i!=target:
   meet=b+v*clampf((gap-.43)/v.length(),0.,.24)
  goal=meet-line*.405
  if i==target and approaching and gap<1.5:
   # Brake before arrival so the cushion is not fighting the run.
   speed=minf(speed,1.25+1.45*maxf(0.,gap-.8))
  trap=gap<1.2
  if trap:facing=line
  if i==red:
   if gap>1.14:
    goal=defense_goal if gap>1.75 else meet-line*.32
    if gap>2.1:facing=(towards+a.pos.direction_to(goal)*.68).normalized()
   elif holder>=0:goal=b-towards*.28
  if i==red and elapsed-switch_time<.42:
   trap=false
   goal=a.pos-towards*.18
 elif i==target:
  goal=a.pos
 # Approach a rolling loose ball on the free side of a shoulder duel.
 if pitch and chase and holder<0 and not kicking and i!=direct and gap<1.9 and v.dot(towards)>.27 and elapsed-touched_at>.19:
  var path=v.normalized()
  var flank=path.orthogonal()
  var offset=(a.pos-b).dot(flank)
  var side=signf(offset) if absf(offset)>.04 else (1. if i in guards else -1.)
  # Run through the intercept, then brake alongside to receive on the inside.
  var lead=clampf(v.length()*.22,.08,.94)
  goal=b+flank*side*.29+path*(lead-.18)
  trap=gap<.72
  facing=towards
 if pitch and i==red and holder>=0 and gap<1.75:
  var carrier=squad[holder]
  var shield=carrier.pos-b
  if shield.dot(-towards)>.15:
   var wing=1. if shield.cross(-towards)>0. else -1.
   goal=b-towards.rotated(wing*.96)*.65
   speed=minf(speed,2.7)
   trap=false
  else:
   speed=minf(speed,1.7+2.2*maxf(0.,gap-.72))
 if i==red and elapsed<contain_until and v.length()<3.:
  goal=reset_press(b)
  trap=false
  speed=minf(speed,2.45)
 if restart_due and i in guards:
  goal=b-towards*3.2 if gap<3.4 or goal.distance_to(b)<3.2 else goal
  trap=false
 var support=not chase and not kicking and i!=holder
 if support:
  var travel=a.pos.direction_to(goal)
  # Stay open to the ball when shuffling, including backpedalling.
  var weight=.42 if travel.dot(towards)<-.35 else .76
  facing=(towards+travel*weight*smoothstep(.24,1.4,a.pos.distance_to(goal))).normalized()
 elif i==target and gap>1.3 and v.dot(towards)<-1.:
  var open_to=a.pos.direction_to(squad[choose(i,b)].pos)
  facing=(towards+.44*open_to).normalized()
 if pitch:
  if support or (chase and gap>2.):goal=spacing(i,goal,b,support)
 var boundary=b-CENTER
 if not pitch and (absf(boundary.x)>6.03 or absf(boundary.y)>5.03) and (chase or holder==i) and gap<.78:
  goal=b-(b-CENTER).normalized()*.34
 if elapsed<retreat_until and gap<1.25 and not kicking:
  goal=b-towards*1.24
  trap=false
  a.sole_until=-1.
  a.anchors=[null,null]
 var repel=Vector2.ZERO
 var nearest=10.
 for j in range(squad.size()):
  if j==i:continue
  var offset=a.pos-squad[j].pos
  nearest=minf(nearest,offset.length())
  repel+=offset.normalized()*maxf(0.,.66-offset.length())*14.
 goal=goal.clamp(CENTER-bounds,CENTER+bounds)
 if trap and gap<.8:
  var cap=1.1 if holder<0 else 1.7
  if pitch:cap+=clampf(v.dot(towards),0.,3.4)
  speed=minf(speed,cap)
 var wish=((goal-a.pos)*5.8+repel).limit_length(speed)
 var accel=(wish-a.velocity).limit_length(13.*dt)/dt
 a.lean=a.lean.lerp(accel,1.-exp(-dt*9.))
 a.pressure=lerpf(a.pressure,1.-smoothstep(.6,1.55,nearest),1.-exp(-dt*8.))
 a.velocity=a.velocity.move_toward(wish,dt*13.)
 a.pos+=a.velocity*dt
 var turn_goal=clampf(a.face.angle_to(facing)*9.,-6.4,6.4)
 a.turn=move_toward(a.turn,turn_goal,dt*55.)
 a.face=a.face.rotated(a.turn*dt)
 var gaze=towards
 if support and gap>2.:
  var check=smoothstep(.62,.96,sin(elapsed*2.85+i*2.4))
  gaze=towards.lerp(a.pos.direction_to(squad[red].pos),check*.82)
 elif i==direct:gaze=towards.lerp(a.aim,.32)
 elif fake:gaze=a.decoy
 elif holder==i:gaze=a.aim
 a.look=move_toward(a.look,clampf(a.face.angle_to(gaze),-.98,.98),dt*6.)
 var across=clampf(a.velocity.dot(a.face.orthogonal())/2.,-1.,1.)
 a.side_step=lerpf(a.side_step,across,1.-exp(-dt*9.))
 a.backward=lerpf(a.backward,clampf(-a.velocity.dot(a.face)*.58,0.,1.),1.-exp(-dt*9.))
 a.speed=lerpf(a.speed,a.velocity.length(),1.-exp(-dt*11.))
 var cadence=4.9+a.speed*1.85+1.6*absf(a.side_step)+1.1*a.backward
 if a.speed<.45:cadence=lerpf(1.2,cadence,smoothstep(.05,.45,a.speed))
 a.cadence=cadence
 a.phase=wrapf(a.phase+dt*cadence,0.,TAU)
 if i==target and i!=direct and chase and elapsed>a.next_sole and ball.position.y<.145 and v.length()>1. and v.length()<4.35 and a.face.dot(towards)>.88 and v.dot(towards)<-.93*v.length():
  var t=(gap-.36)/v.length()
  if t>.16 and t<.28 and a.velocity.length()<1.8:
   a.sole_until=elapsed+t+.095
   a.next_sole=elapsed+1.
   a.sole_point=b+v*t
 if i!=direct and not kicking and holder!=i and gap>.95 and elapsed>a.sole_until:
  a.foot=int(a.face.orthogonal().dot(towards)>0)
 if not kicking and i!=holder and i!=direct:a.pivot=null
 for k in range(2):
  step_boot(a,k,b,v,trap,kicking,i==holder,i==direct,dt)
 # Transfer weight towards the support leg before advancing the other foot.
 var active=trap or kicking or holder==i or i==direct
 var ready=1.-smoothstep(.8,2.2,gap) if chase or active else .0
 var side=2*a.foot-1
 var release=1.-smoothstep(.0,.22,elapsed-a.kick_until)
 var load=side*maxf(ready,release) if active or release>0. else 0.
 a.plant=lerpf(a.plant,load,1.-exp(-dt*14.))
 a.strike_weight=lerpf(a.strike_weight,side*release,1.-exp(-dt*18.))
 a.crouch=lerpf(a.crouch,maxf(ready,.7*a.pressure),1.-exp(-dt*10.))
 var recoil=clampf(a.face.cross(a.jolt)*.63,-.95,.95) if pitch else 0.
 a.arm_load=lerpf(a.arm_load,a.shield+.85*a.sell+.48*a.plant+recoil,1.-exp(-dt*9.))
 a.head_pitch=lerpf(a.head_pitch,.27*ready*(1.-.65*absf(a.sell)),1.-exp(-dt*10.))
 a.yaw_bias=lerpf(a.yaw_bias,.11*a.side_step-.15*a.sell+.1*a.plant,1.-exp(-dt*10.))
 update_posture(a,i,dt)

func step_boot(a,k,b,v,trap,kicking,control,redirect,dt):
 var side=k*2-1
 var f=a.face
 var boot=a.boots[k]
 var swing=a.phase+PI*k
 var scale=minf(1.,a.speed*.65)
 var lateral=absf(a.side_step)
 var width=.148+.055*lateral+.032*a.pressure
 var stride=.094-.035*lateral-.023*a.backward
 var p=a.pos+f.orthogonal()*side*width+f*.048+a.velocity.limit_length(3.)*stride*sin(swing)
 var h=.084+maxf(0.,cos(swing))*.18*scale
 var angle=f.angle()
 var limit=7.2
 if k!=a.foot and (control or redirect or kicking):
  # Keep a loaded sole still until the hips have turned far enough
  # to require a new step. Lift before transferring load again.
  var step_target=a.pos+f.orthogonal()*side*.174+f*.055
  if a.pivot==null:
   a.pivot=plane(boot.position)
   a.pivot_yaw=-boot.rotation.y
   a.set_down=elapsed
  if elapsed>=a.set_down and (a.pos.distance_to(a.pivot)>.32 or (a.pivot-a.pos).dot(f.orthogonal())*side<.055 or absf(angle_difference(a.pivot_yaw,angle))>.85):
   a.pivot=step_target
   a.pivot_yaw=angle
   a.set_down=elapsed+.115
  p=a.pivot
  angle=a.pivot_yaw
  h=.084+.065*sin(PI*clampf((a.set_down-elapsed)/.115,0.,1.))
  a.anchors[k]=null
  a.air[k]=-1.
 elif k==a.foot and (trap or control or kicking):
  a.anchors[k]=null
  a.air[k]=-1.
  angle-=side*PI*.5
  h=.087
  if pitch and (control or kicking):angle=a.aim.angle()-side*PI*.5
  if redirect:
   angle=normal.angle()-side*PI*.5
   var remaining=impact_time-elapsed
   p=impact-normal*(.166+clampf(remaining*a.power,-.17,.105))
   limit=a.power if remaining<.045 else 4.2
  elif kicking:
   var power=a.power
   p=a.strike+a.aim*.12
   limit=power
  elif elapsed<a.sole_until and not control:
   # Raise before advancing, then let the sole meet the top of the ball.
   angle=f.angle()-.16*side
   h=.313-.026*smoothstep(.0,.09,.15-(a.sole_until-elapsed))
   p=a.sole_point
   if boot.position.y<.245:p=a.pos+f*.14
   limit=3.7
  elif control:
   p=b-a.aim*.245-f*.047*absf(a.sell)
   limit=2.4
  else:
   var incoming=v.dot(f)<-.55
   limit=2.8 if incoming else .68
   angle+=side*.21
   p=a.pos+f*(.23 if incoming else .265+clampf(elapsed-touched_at-1.,0.,.24))+f.orthogonal()*clampf((b-a.pos).dot(f.orthogonal()),-.27,.27)
   if incoming and b.distance_to(a.pos)<.61:
    p-=f*.085*smoothstep(.0,.23,.61-b.distance_to(a.pos))
 else:
  # Gait. A boot in stance stays where it landed, so it does not skate.
  # It lifts when its share of the cycle ends or the leg runs out of reach,
  # then flies in an arc to where the body will need it next.
  var x=wrapf(swing-PI,-PI,PI)
  var still=a.speed<.2
  var duty=minf(lerpf(.62,.3,smoothstep(.8,5.,a.speed)),.66*a.cadence/(TAU*maxf(a.speed,.01)))
  var hold=duty*TAU/a.cadence
  var base=a.pos+f.orthogonal()*side*width+f*.048
  var lead=(a.velocity*hold*.5).limit_length(.33)
  var inside=absf(x)<PI*duty
  if not inside:a.lifted[k]=false
  if a.anchors[k]!=null:
   var socket=a.pos+f.orthogonal()*side*.095
   var ankle=a.anchors[k]-Vector2.from_angle(a.stance_yaw[k])*.05
   var over=ankle.distance_to(socket)>.4
   var twist=absf(angle_difference(a.stance_yaw[k],angle))
   var free=a.anchors[1-k]!=null
   if still:
    if free and (over or twist>.5 or a.anchors[k].distance_to(base)>.11):a.anchors[k]=null
   elif not inside:a.anchors[k]=null
   elif over or twist>.9:
    a.anchors[k]=null
    a.lifted[k]=true
  if a.anchors[k]==null:
   if a.air[k]<0. or a.liftoff[k].distance_to(a.pos)>.9:
    a.air[k]=maxf(a.air[k],0.)
    a.liftoff[k]=plane(boot.position)
   var wait=.2*(1.-a.air[k]) if still else wrapf(-PI*duty-x,0.,TAU)/a.cadence
   a.air[k]=minf(1.,a.air[k]+dt*(1.-a.air[k])/maxf(wait,dt))
   var s=a.air[k]
   var land=base+lead+a.velocity*wait
   p=a.liftoff[k].lerp(land,s*s*(3.-2.*s))
   # The heel comes up early in the swing, higher the faster the run.
   h=.084+(.03+.12*scale+.2*smoothstep(3.,6.,a.speed))*sin(PI*pow(s,.75))
   limit=maxf(limit,3.*a.speed+3.)
   if (s>=1. if still else inside and not a.lifted[k]):
    a.anchors[k]=base+lead
    a.stance_yaw[k]=angle
    a.air[k]=-1.
  if a.anchors[k]!=null:
   p=a.anchors[k]
   angle=a.stance_yaw[k]
   h=.084
 if not redirect and not kicking and not control and plane(boot.position).distance_to(b)<.29:limit=minf(limit,.85)
 # Apply the reach constraint to the physical boot after cushioning.
 # The socket moves even while the foot is braking or planted.
 var proposed=boot.position.move_toward(at(p,h),limit*dt)
 var yaw=rotate_toward(boot.rotation.y,-angle,dt*15.)
 var toe=Vector2.from_angle(-yaw)*.05
 var socket=a.pos+f.orthogonal()*side*.095
 var ankle=socket+(plane(proposed)-toe-socket).limit_length(.41)
 boot.transform=Transform3D(Basis(UP,yaw),at(ankle+toe,proposed.y))

# Avoid the near-parallel shortcut in Quaternion(from, to) at full extension.
func leg_basis(line):
 var y=-line.normalized()
 var x=Vector3.RIGHT.slide(y).normalized()
 return Basis(x,y,x.cross(y))

func pelvis_basis(a,root,pace):
 return root*Basis(UP,-.105*sin(a.phase)*pace+a.yaw_bias)

func weight_shift(a,pace):
 return .021*pace*cos(a.phase)+.039*a.plant-.026*a.sell

# Smooth the upper body once per physics tick, independently of the rendering rate.
func update_posture(a,i,dt):
 var pace=minf(1.,a.speed/3.5)
 var root=Basis(UP,-a.face.angle())
 var brake=clampf(-a.lean.dot(a.face)/12.,0.,1.)
 var bank=clampf(-.17*a.sell+a.jolt.dot(a.face.orthogonal())*.095+a.lean.dot(a.face.orthogonal())*.016+.018*a.turn,-.26,.26)
 var breath=sin(elapsed*3.1+i*1.7)
 var pelvis=pelvis_basis(a,root,pace)
 var hip=at(a.pos,.866-.033*absf(a.sell)+.021*pace*cos(2*a.phase)-.035*brake-.054*a.crouch+.004*breath)
 hip+=root.z*weight_shift(a,pace)
 var cap=1.
 for k in range(2):
  var boot=a.boots[k]
  var ankle=boot.position-boot.basis.x*.05
  var offset=plane(ankle-hip+pelvis.z*(2*k-1)*.095)
  cap=minf(cap,ankle.y+sqrt(.863*.863-offset.length_squared()))
  var opening=clampf(root.x.signed_angle_to(boot.basis.x,UP),-1.5,1.5)
  a.openings[k]=lerpf(a.openings[k],opening,1.-exp(-dt*19.))
 var target_y=minf(hip.y,cap-.015)
 a.waist_y=minf(cap,lerpf(a.waist_y,target_y,1.-exp(-dt*22.)))
 var pitch=.13+.105*pace-.08*a.backward+.06*a.jolt.dot(a.face)+clampf(a.lean.dot(a.face)*.009,-.07,.11)+.012*breath+.075*a.crouch
 var twist=-.25*a.sell+.24*a.shield+.11*a.side_step-.19*a.look+.135*sin(a.phase-.23)*pace-.18*a.strike_weight-.023*a.turn
 var torso=root*Basis(Vector3.RIGHT,bank)*Basis(UP,twist)*Basis(Vector3.BACK,-pitch)
 var q=torso.get_rotation_quaternion()
 a.trunk=q if a.start_pose else a.trunk.slerp(q,1.-exp(-dt*16.)).normalized()
 a.start_pose=false

func draw_player(i):
 var a=squad[i]
 var nodes=host.players[i]
 var pace=minf(1.,a.speed/3.5)
 var root=Basis(UP,-a.face.angle())
 var pelvis=pelvis_basis(a,root,pace)
 var hip=at(a.pos,a.waist_y)+root.z*weight_shift(a,pace)
 var chest=Basis(a.trunk)
 var bank=-chest.y.dot(root.z)
 var kick=a.strike_weight
 var breath=sin(elapsed*3.1+i*1.7)
 nodes[0].transform=Transform3D(pelvis,hip)
 nodes[13].transform=Transform3D(chest,hip+chest.y*.071)
 nodes[7].transform=Transform3D(chest,hip+chest.y*.105)
 var look=a.look
 nodes[8].transform=Transform3D(root*Basis(UP,-look)*Basis(Vector3.BACK,-.09-a.head_pitch),hip+chest.y*.56)
 labels[i].position=hip+UP*1.09
 for k in range(2):
  var side=2*k-1
  var boot=a.boots[k]
  var start=hip-nodes[0].basis.z*side*.095
  var ankle=boot.position-boot.basis.x*.05
  var line=ankle-start
  # External hip rotation opens the knee along with the medial face of the boot.
  var opening=a.openings[k]
  var bend=root.x.rotated(UP,opening*.58).slide(line.normalized()).normalized()
  var knee=start+line*.5+bend*sqrt(maxf(0.,.435*.435-line.length_squared()*.25))
  var j=4-k*3
  nodes[j].transform=Transform3D(leg_basis(knee-start),start)
  nodes[j+1].transform=Transform3D(leg_basis(ankle-knee),knee)
  nodes[j+2].transform=Transform3D(boot.basis,ankle)
  var shoulder=hip+chest.y*.45-chest.z*side*.215
  var swing=a.phase+k*PI-.27
  var reach=.235+.12*pace+.26*a.pressure+.26*maxf(0.,side*a.arm_load)+.23*absf(kick)
  var pump=.62*pace*(1.-.52*absf(a.side_step)-1.5*a.backward)*sin(swing)
  var counter=.27*side*kick+.14*side*a.arm_load+.045*breath
  var arm=chest*Basis(Vector3.RIGHT,side*reach+.48*bank)*Basis(Vector3.BACK,-.18-pump+counter)
  nodes[11-k*2].transform=Transform3D(arm,shoulder)
  nodes[12-k*2].transform=Transform3D(arm*Basis(Vector3.BACK,.74+.54*pace+.15*cos(swing)*pace),shoulder-arm.y*.294)

func render(delta):
 for i in range(squad.size()):draw_player(i)
 host.ball.transform=ball.transform
 var center=at(CENTER,.55)
 var zoom=clampf((23.-host.distance)/18.,.07,.95)
 var aim=center.lerp(ball.position,zoom)
 if close_view:aim=ball.position+UP*.45
 focus=focus.lerp(aim,1.-exp(-(18. if close_view else 6.)*delta))
 var pitch=host.elevation*(.4 if close_view else 1.)
 var yaw=host.azimuth
 var radius=host.distance*(.21 if close_view else 1.)
 host.camera.position=focus+maxf(1.75,radius)*Vector3(sin(yaw)*cos(pitch),sin(pitch),cos(yaw)*cos(pitch))
 host.camera.fov=45.
 host.camera.look_at(focus)
 host.timer.text="EL LOCO   /   "+("PAUSA" if host.paused else "De primera %d"%first_completed)
 host.detail.text="%02d:%02d    ·    Pases %d    ·    Cambios %d"%[int(elapsed)/60,int(elapsed)%60,passes,changes]
 host.contact.text=last_result if elapsed-switch_time<1.45 else "Presiona %d    ·    Racha %d"%[red+1,streak]
 if elapsed<flash_until and elapsed-switch_time>1.:host.contact.text=notice
 if holder>=0 and elapsed-squad[holder].fake_start<.34:host.contact.text="AMAGUE  ·  %d"%(holder+1)
 if tactic=="Corte" and elapsed>=flash_until and elapsed-switch_time>1.45:
  host.contact.text="CIERRA EL PASE  ·  %d"%(red+1)
 host.hint.text="Q / E   Ejercicio     Espacio   Pausa     1 2 3   Ritmo     T   Botines     R   Ronda     Ratón   Girar / zoom     H   Ayuda"
