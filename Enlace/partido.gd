extends "res://loco.gd"

# A small-sided pitch. Goals are measured between the inner faces of the posts.
const HALF=Vector2(21.,12.5)
const FORM=[Vector2(-.435,0),Vector2(-6.,-7.),Vector2(-6.,7.),Vector2(-12.,0),Vector2(-19.6,0)]
var score=[0,0]
var shots=[0,0]
var saves=[0,0]
var restarts=0
var dead_until=-1.
var restart_team=0
var spot=CENTER
var event=""
var event_until=-1.
var keeper_parts={}
var team=0
var clock_label=Label.new()
var pending_shot=-1
var finishing=-1
var shot_point=Vector2.ZERO
var commit_until=0.
var drive=-1
var drive_point=Vector2.ZERO

func _init():
 pitch=true
 attackers=5
 defender_count=5
 bounds=HALF-Vector2(.12,.12)

func line(p,q,width=.075):
 var piece=host.shape(self,at((p+q)*.5,.004),Vector3(p.distance_to(q)+.014,.007,width),"f5ffe8")
 piece.rotation.y=-(q-p).angle()

func arc(c,r,begin,end):
 var p=c+Vector2.from_angle(begin)*r
 for n in range(1,49):
  var q=c+Vector2.from_angle(lerpf(begin,end,n/48.))*r
  line(p,q)
  p=q

func post(p,size):
 body(StaticBody3D.new(),p,size,.54)
 host.shape(self,p,size,"f5ffe8")

func setup_ground():
 body(StaticBody3D.new(),at(CENTER,-.1),Vector3(70,.2,48),0.).set_meta("grass",true)
 host.shape(self,at(CENTER,-.16),Vector3(180.,.12,140.),"173c41")
 for end in [-1,1]:
  for j in range(-8,9):
   var border=CENTER+Vector2(26.*end,j*2.)
   host.shape(self,at(border,.46),Vector3(.2,.92,1.985),["143750","184760"][j%2])
   host.shape(self,at(border,.93),Vector3(.23,.04,2.),"bce268")
  for row in range(3):
   var bank=CENTER+Vector2(0,(16.5+row*1.3)*end)
   host.shape(self,at(bank,.32+row*.27),Vector3(52.,.64+row*.54,1.26),["153344","1b4352"][row%2])
 for n in range(-10,10):
  host.shape(self,at(CENTER+Vector2((n+.5)*3,0),-.05),Vector3(3.,.1,44),["217447","287e4c"][n%2])
 for side in [-1,1]:
  line(CENTER+Vector2(-21,12.5*side),CENTER+Vector2(21,12.5*side))
  var g=CENTER+Vector2(21*side,0)
  line(g+Vector2(0,-12.5),g+Vector2(0,12.5))
  line(g-Vector2(6*side,1.5),g-Vector2(6*side,-1.5))
  for s in [-1,1]:
   var base=g+Vector2(0,1.5*s)
   arc(base,6,PI/2*s,PI/2*s+PI/2*side*s)
   post(at(g+Vector2(0,1.54*s),1.),Vector3(.08,2.,.08))
   body(StaticBody3D.new(),at(g+Vector2(.65*side,1.55*s),1.),Vector3(1.30,2.,.05),.08)
   for j in range(13):
    host.shape(self,at(base+Vector2(.65*side,0),j/6.),Vector3(1.30,.012,.012),"dfefea")
  post(at(g,2.04),Vector3(.08,.08,3.16))
  body(StaticBody3D.new(),at(g+Vector2(1.3*side,0),1.),Vector3(.05,2.,3.15),.04)
  body(StaticBody3D.new(),at(g+Vector2(.65*side,0),2.05),Vector3(1.3,.05,3.16),.04)
  for j in range(20):
   var offset=Vector2(1.3*side,(j-9.5)*.16)
   host.shape(self,at(g+offset,1.),Vector3(.014,2.,.014),"dfefea")
   host.shape(self,at(g+offset-Vector2(.65*side,0),2.),Vector3(1.3,.014,.014),"dfefea")
  for j in range(13):
   host.shape(self,at(g+Vector2(1.3*side,0),j/6.),Vector3(.014,.014,3.05),"dfefea")
  for d in [6.,10.]:
   host.shape(self,at(g-Vector2(side*d,0),.009),Vector3(.1,.012,.1),"ffffff",1)
  for n in range(18):
   var edge=CENTER+Vector2((n-8.5)*3,side*15.)
   host.shape(self,at(edge,.32),Vector3(2.99,.64,.16),["123351","174964"][n%2])
   host.shape(self,at(edge,.65),Vector3(3.,.035,.17),"d9fa67")
 line(CENTER+Vector2(0,-12.5),CENTER+Vector2(0,12.5))
 arc(CENTER,3.,0.,TAU)
 host.shape(self,at(CENTER,.009),Vector3(.11,.012,.11),"ffffff",1)

var breakaway=-1
func spawn_player(a,i):
 a.home=FORM[i%5]
 if i%5 in [1,2]:
  a.home+=Vector2(1.6*sin(seed_angle*1.79+i),1.4*cos(seed_angle*2.13+i))*minf(1.,seed_angle)
 a.pos=CENTER+a.home*(1 if i<5 else -1)
 if i==5:a.pos.x+=3.1
 a.face=Vector2.RIGHT if i<5 else Vector2.LEFT

 if breakaway>=0 and i%5!=4:
  var width=[1.8,-2.6,.65,-3.8,3.1,-1.45,0.][breakaway%7]
  var depth=[12.,10.,13.,11.,14.,12.5,10.][breakaway%7]
  var stations=[Vector2(depth,width),Vector2(7,-7),Vector2(6,7),Vector2(-2,0),Vector2.ZERO,Vector2(2,0),Vector2(11,-6),Vector2(10,6),Vector2(depth-3.,width)]
  if breakaway%7==6:stations[8]=Vector2(7.,-2.6)
  a.pos=CENTER+stations[i]
  if i==0:a.face=a.pos.direction_to(CENTER+Vector2(21,-signf(width)))

func start(view,angle):
 super.start(view,angle)
 if breakaway>=0:
  breakaway=-1
  focus=ball.position
  host.distance=18.
  host.elevation=.56
  host.azimuth=-.65
  announce("ATAQUE")
 for i in [4,9]:
  keeper_parts[i]=[]
  for j in [10,12]:
   var glove=host.shape(self,Vector3.ZERO,Vector3(.088,.154,.095),"eaff86")
   glove.name="Guante%d_%d"%[i,j]
  for j in [7,2,5,10,12]:
   var segment=AnimatableBody3D.new()
   segment.sync_to_physics=false
   segment.collision_mask=0
   segment.set_meta("keeper",i)
   var size=Vector3(.25,.40,.4) if j==7 else Vector3(.115,.41,.115)
   keeper_parts[i].append(body(segment,at(squad[i].pos,1.),size,.16))
  sync_keeper(i)
 clock_label.position=Vector2(38,115)
 clock_label.add_theme_font_size_override("font_size",20)
 clock_label.add_theme_constant_override("outline_size",5)
 add_child(clock_label)

func sync_keeper(i):
 draw_player(i)
 var n=0
 for j in [7,2,5,10,12]:
  var bone=host.players[i][j]
  if j in [10,12]:
   get_node("Guante%d_%d"%[i,j]).transform=Transform3D(bone.basis,bone.position-bone.basis.y*.35)
  var offset=.24 if j==7 else -.22
  if j in [10,12]:
   var arm=keeper_parts[i][n]
   var length=.26 if scoops.has(i) else .41
   if not is_equal_approx(arm.get_child(0).shape.size.y,length):
    arm.get_child(0).shape.size=Vector3(.115,length,.115)
   if scoops.has(i):offset=-.13
  keeper_parts[i][n].transform=Transform3D(bone.basis,bone.position+bone.basis.y*offset)
  n+=1

func touch(other):
 if dead_until>0:return
 var player=other.get_meta("keeper",-1) if other.has_meta("keeper") else other.get_meta("player",-1)
 if dives.has(player):dive_contacts+=1
 if player>=0:
  if player==pending_shot and elapsed<squad[player].kick_until:
   shots[player/5]+=1
   pending_shot=-1
   announce("REMATE")
  if player==entitled and elapsed<squad[player].kick_until:restart_due=false
 if player>=0 and shot and pending_shot<0 and player!=shot_owner and player/5!=shot_owner/5:
  if player%5==4:
   saves[player/5]+=1
   announce("ATAJADA")
  shot=false
 if other.has_meta("keeper"):
  last_touch=player
  touched_at=elapsed
  stable=0.
  sent=false
  direct=-1
  contact_name=""
  return
 super.touch(other)

func set_team(side):
 runner=-1
 overlap=-1
 scanned.clear()
 run_until=0.
 press_lock=0.
 team=side
 guards=range(5,10) if side==0 else range(5)
 red=guards.front()
 shot=false
 intercepted=false
 next_read=0.
 next_plan=0.

func recover(i):
 set_team(i/5)
 assign_markers(plane(ball.position))

func possession(b,v,dt):
 if holder>=0 and elapsed-touched_at>.88:holder=-1
 if protected_keeper() or scoops.has(last_touch) or dives.has(last_touch):
  stable=0.
  return
 var old=holder
 super.possession(b,v,dt)
 if holder!=old:
  finishing=-1
  drive=-1
  if holder>=0 and not restart_due:
   var player=squad[holder]
   var rival=squad[red].pos-b
   if rival.length()<1.9 and not shooting(holder,b):
    var side=player.face.orthogonal()
    var free_foot=int(side.dot(rival)<0.)
    var gap=plane(player.boots[free_foot].position).distance_to(b)
    if gap<.38 and absf(side.dot(rival))>.22:
     player.foot=free_foot
     player.pivot=null
    if player.fake_start<elapsed-.35:
     player.ready=minf(player.ready,elapsed+.085)
 if holder>=0:
  shot=false
  pending_shot=-1

func assign_markers(b):
 var closest=-1
 var cost=INF
 for i in guards:
  var d=b.distance_to(squad[i].pos)
  if i%5==4 and (d>2.65 or dives.has(i) or read_since.has(i)):continue
  if i==red:d-=.65
  if d<cost:
   closest=i
   cost=d
 if closest!=red and elapsed>=press_lock:
  red=closest
  press_lock=elapsed+.34

# Balance the four field roles around the projected point of reception.
# Keep a runner's lane across planning ticks unless another is clearly cheaper.
var roles={}
var runner=-1
var run_until=0.
var press_lock=0.
var contest=0.
var contender=-1
var flank=1.

# Time the second effort. A blocked tackler drops off to protect the
# channel rather than pushing the carrier in the back indefinitely.
func read_play(b,v):
 super.read_play(b,v)
 var a=squad[red]
 if red!=contender or a.pos.distance_to(b)>1.42:
  contender=red
  contest=elapsed
  contain_until=0.
 elif elapsed-contest>1.05 and elapsed>contain_until and (holder>=0 or v.length()<3.):
  var home=CENTER+Vector2(21 if red>=5 else -21,0)
  flank=1. if b.direction_to(home).cross(a.pos-b)>0. else -1.
  contain_until=elapsed+.47
  contest=contain_until

var runs=0
var short_option=-1
var overlap=-1
var return_until=0.
var overlaps=0
var exits=0
var scanned={}

# Give the marked player a short angled outlet and preserve a deeper pivot.
func combinations(order,carrier,focus,front):
 short_option=-1
 var best=-INF
 var near=squad[red].pos.distance_to(focus)<3.
 for i in order:
  if i==carrier or i==runner or roles[i]==3:continue
  var q=squad[i].pos
  var score=clampf(lane(focus,q),-1.,2.)-.2*absf(q.distance_to(focus)-5.)
  if near and score>best:
   best=score
   short_option=i
 if short_option>=0:exits+=1
 if overlap>=0 and (elapsed>return_until or overlap in guards):overlap=-1
 # Scan the exit beyond a potential receiver. Retain this read for a
 # planning period so the pass choice does not oscillate every tick.
 scanned.clear()
 for j in order:
  var q=squad[j].pos+squad[j].velocity*.3
  var continuation=-1.
  for k in order:
   if k==j or k==carrier:continue
   var r=squad[k].pos+squad[k].velocity*.45
   if r.distance_to(q)>11.:continue
   var angle=1.-absf(q.direction_to(r).dot(q.direction_to(focus)))
   continuation=maxf(continuation,clampf(lane(q,r),-1.,1.)+.4*angle+.055*(r-q).dot(front))
  scanned[j]=continuation

func plan(b):
 var sign_x=1 if team==0 else -1
 var front=Vector2(sign_x,0)
 var focus=b+plane(ball.linear_velocity).limit_length(7.)*.25
 var depth=(focus-CENTER).dot(front)
 var base=CENTER+front*clampf(depth*.76,-12.,13.)
 var wide=clampf(7.5-absf(focus.y)*.08,6.,7.5)
 var shift=focus.y*.28
 # Split the two wide outlets early on regaining the ball deep.
 if depth< -6.:
  base+=front*1.5
  wide+=1.2
 var slots=[base+front*7.7+Vector2(0,shift),base+front*1.7+Vector2(0,shift-wide),base+front*1.7+Vector2(0,shift+wide),base-front*6.8+Vector2(0,shift)]
 var carrier=holder if holder>=0 else (target if target>=0 else responsible)
 var available=[0,1,2,3]
 var order=[]
 for n in range(4):
  var i=team*5+n
  if i==carrier:order.push_front(i)
  else:order.append(i)
 for i in order:
  var best=INF
  var chosen=-1
  for role in available:
   var d=slots[role].distance_to(squad[i].pos)
   if roles.get(i,-1)==role:d-=2.4
   if d<best:
    best=d
    chosen=role
  roles[i]=chosen
  available.erase(chosen)
 if elapsed>run_until and depth<13. and holder>=0:
  runner=-1
  var best=-INF
  for i in order:
   if i==carrier or roles[i]==3:continue
   var point=squad[i].pos+front*3.6
   var score=lane(b,point)+.24*absf(point.y-b.y)
   if score>best and (point-CENTER).dot(front)<18.:
    best=score
    runner=i
  if runner>=0:
   runs+=1
   run_until=elapsed+1.4
 combinations(order,carrier,focus,front)
 var reserved=[focus]
 for i in order:
  var a=squad[i]
  var slot=roles[i]
  var anchor=slots[slot]
  var burst=i==runner and elapsed<run_until and i!=carrier
  if burst:anchor+=front*3.6
  if i==short_option:
   var wing=signf(a.pos.y-focus.y)
   anchor=anchor.lerp(focus-front*2.3+Vector2(0,wing*4.5),.65)
  elif i==overlap and carrier!=i:
   anchor=a.pos.lerp(focus+front*5.2+Vector2(0,signf(a.pos.y-focus.y)*3.),.76)
  elif slot==3 and i!=carrier:
   anchor.y=lerpf(anchor.y,-focus.y*.25,.48)
  var best=-INF
  for delta in [Vector2.ZERO,Vector2(2,1),Vector2(-2,-1),Vector2(0,2.6),Vector2(0,-2.6),Vector2(3,-2),Vector2(-3,2)]:
   var q=(anchor+delta).clamp(CENTER-Vector2(18.,10.6),CENTER+Vector2(18.,10.6))
   var score=clampf(lane(focus,q),-2.,1.8)-.16*absf(q.distance_to(focus)-7.5)
   score-=.16*delta.length()+.12*a.support.distance_to(q)
   for point in reserved:
    if point!=focus:score-=maxf(0.,focus.direction_to(point).dot(focus.direction_to(q))-.78)*5.
   if burst:score+=.36*front.dot(q-a.pos)
   for p in reserved:score-=2.*maxf(0.,4.7-q.distance_to(p))
   for j in range(team*5,team*5+4):
    if i!=j:score-=maxf(0.,3.6-q.distance_to(squad[j].pos+squad[j].velocity*.4))
   if score>best:
    a.support=q
    best=score
  if i!=carrier:reserved.append(a.support)
 # Allocate the most dangerous passing options first. Leave one player
 # to cover the middle when the press comes from the keeper.
 var cover=[]
 for i in guards:
  if i!=red and i%5!=4:cover.append(i)
 var goal=CENTER+front*21.
 order.sort_custom(func(i,j):return squad[i].pos.distance_to(goal)<squad[j].pos.distance_to(goal))
 for i in order:
  if i==carrier or cover.is_empty():continue
  var mark=squad[i].pos+squad[i].velocity*.36
  var q=mark.lerp(goal,.22).lerp(focus,.16)
  var best=INF
  var pick=-1
  for j in cover:
   var cost=squad[j].pos.distance_to(q)
   if lanes.get(j,-1)==i:cost-=2.
   if cost<best:
    pick=j
    best=cost
  lanes[pick]=i
  squad[pick].support=q
  cover.erase(pick)
 for j in cover:squad[j].support=focus.lerp(goal,.52)

func reset_press(b):
 var home=CENTER+Vector2(21 if red>=5 else -21,0)
 return b+b.direction_to(home).rotated(flank*.44)*1.45

func spacing(i,goal,b,support):
 var a=squad[i]
 var adjustment=Vector2.ZERO
 var ahead=a.pos+a.velocity*.32
 for j in range((i/5)*5,(i/5)*5+5):
  if j==i:continue
  var offset=ahead-squad[j].pos-squad[j].velocity*.32
  adjustment+=offset.normalized()*maxf(0.,3.1-offset.length())
 if support:
  var away=a.pos-b
  var radius=2.85 if i in guards else 4.1
  if goal.distance_to(b)<radius:goal=b+away.normalized()*radius
  adjustment+=away.normalized()*maxf(0.,radius-away.length())
  return (goal-a.pos).limit_length(2.8)+a.pos+adjustment*1.5
 return goal+adjustment*.08

func choose(i,b):
 var best=-INF
 var pick=-1
 var direction=1. if i<5 else -1.
 for j in range(10):
  if j in guards or j==i:continue
  var q=lead(j,b)
  var d=q.distance_to(b)
  var progress=(q.x-b.x)*direction
  var safety=lane(b,q)
  var value=.43*progress+1.68*clampf(safety,-2.,2.)-.6*absf(d-7.)
  if safety<.25:value-=1.35
  value+=.6*scanned.get(j,0.)
  if j==overlap and elapsed<return_until and safety>.32:value+=1.65
  if squad[red].pos.distance_to(b)<1.95:
   value+=1.2*squad[i].face.dot(b.direction_to(q))-.25*maxf(0.,d-6.)
   if j==short_option and safety>.1:value+=1.25
  if progress>1. and absf(q.y)<4. and safety>.05:value+=1.1
  value+=squad[i].face.dot(b.direction_to(q))
  if d>12.:value-=(d-12.)*1.6
  if j==runner and elapsed<run_until and safety>.15:value+=1.4
  if d<3.:value-=3.
  if j%5==4:value-=3.
  if value>best:
   pick=j
   best=value
 return pick

func shooting(i,b):
 var goal=CENTER+Vector2(21 if i<5 else -21,0)
 if i%5==4 or goal.distance_to(b)>15.5 or absf(b.y)>8. or absf(goal.x-b.x)<.43*absf(b.y):return false
 # Prefer a cutback to shooting through the first defender.
 var path=b.direction_to(goal)
 for j in guards:
  if j%5==4:continue
  var d=squad[j].pos-b
  if d.dot(path)>.25 and d.dot(path)<2.3 and absf(d.cross(path))<.36:return false
 return true

func plant_width(i):
 # Hip offset plus the toe-to-ankle shift of the rotated boot.
 return .145 if finishing==i else .067

func strike_ready(i,b):
 if finishing!=i:return true
 var a=squad[i]
 var back=b-plane(a.boots[a.foot].position)
 return (back.dot(a.aim)>.15 and absf(back.cross(a.aim))<.065) or elapsed>commit_until-.18

func strike_target(i,b,pick):
 if i==finishing and elapsed<commit_until:return shot_point
 if i==drive and elapsed<commit_until:return drive_point
 finishing=-1
 drive=-1
 if shooting(i,b):
  finishing=i
  var strike_axis=b.direction_to(CENTER+Vector2(21 if i<5 else -21,-signf(b.y)))
  var lateral=strike_axis.cross(b-squad[i].pos)
  if absf(lateral)>.005:
   squad[i].foot=int(lateral>0.)
   squad[i].pivot=null
  commit_until=elapsed+.65
  var goalie=squad[9 if i<5 else 4]
  var margin=clampf(.115+.018*absf(b.y)+.04*plane(ball.linear_velocity).length(),.12,.34)
  var far_side=-1. if goalie.pos.y+goalie.velocity.y*.12>0 else 1.
  shot_point=CENTER+Vector2(21 if i<5 else -21,far_side*(1.00-margin))
  return shot_point
 var q=lead(pick,b)
 var goal=CENTER+Vector2(21 if i<5 else -21,0)
 if not restart_due and i%5!=4 and goal.distance_to(q)>goal.distance_to(b)-1.5:
  # Touch into free space with the instep and chase the actual rebound.
  var forward=b.direction_to(goal)
  var point=b+forward*2.8
  if lane(b,point)>1.35 and squad[i].face.dot(forward)>.35:
   drive=i
   commit_until=elapsed+.55
   drive_point=point
   return point
 return q

func lead(j,b):
 var receiver=squad[j]
 var d=receiver.pos.distance_to(b)
 var delay=clampf(.12+d*.048,.2,.68)
 var q=receiver.pos+receiver.velocity.limit_length(2.7)*delay
 if lane(b,q)<0. and lane(b,receiver.pos)>.3:
  q=receiver.pos
 return q.clamp(CENTER-HALF+Vector2.ONE,CENTER+HALF-Vector2.ONE)

func launch(i,pick,b,q):
 restart_due=false
 shot=finishing==i
 if drive==i:
  pending_shot=-1
  target=-1
  squad[i].power=3.3
  return
 if shot:
  target=-1
  shot_owner=i
  pending_shot=i
  squad[i].power=13.5
 else:
  pending_shot=-1
  target=pick
  squad[i].power=clampf(.58*b.distance_to(q)+4.1,5.4,12.)
  # After a square pass the passer can overlap while the pivot covers.
  if roles.get(i,3)!=3 and absf(q.y-b.y)>3. and absf(b.x-CENTER.x)<15.:
   runner=i
   overlap=i
   overlaps+=1
   return_until=elapsed+1.9
   run_until=elapsed+1.05

const Scoop=preload("res://embolsar.gd")
var scoops={}
var catches=0
func collect(i):
 catches+=1
 set_team(i/5)
 responsible=i
 target=-1
 direct=-1
 holder=-1
 announce("EMBOLSÓ")

func release_gloves(i):
 scoops[i].close()
 scoops.erase(i)
 for j in [10,12]:get_node("Guante%d_%d"%[i,j]).show()

const Dive=preload("res://estirada.gd")
var dives={}
var dive_count=0
var read_since={}
var dive_contacts=0

func draw_player(i):
 if dives.has(i) or scoops.has(i):return
 super.draw_player(i)

func protected_keeper():
 return not scoops.is_empty() and scoops.values()[0].secured

func move_player(i,b,v,chaser,dt):
 if scoops.has(i):
  var gk=squad[i]
  gk.velocity=Vector2.ZERO
  if scoops[i].pose(self,dt):
   release_gloves(i)
   gk.face=Vector2.RIGHT if i==4 else Vector2.LEFT
   gk.speed=0.
   gk.turn=0.
   gk.start_pose=true
   gk.anchors=[null,null]
   gk.pivot=null
   update_posture(gk,i,dt)
  return
 if protected_keeper():
  if i in guards and squad[i].pos.distance_to(b)<3.:squad[i].support=b+b.direction_to(squad[i].pos)*3.5
  chaser=-1
 if not dives.has(i):
  super.move_player(i,b,v,chaser,dt)
  return
 var dive=dives[i]
 var a=squad[i]
 a.velocity=Vector2.ZERO
 dive.pose(elapsed,a,host.players[i])
 labels[i].position=host.players[i][0].position+UP*1.09
 if elapsed-dive.start>=Dive.TOTAL:
  dives.erase(i)
  a.face=Vector2.RIGHT if i==4 else Vector2.LEFT
  a.start_pose=true
  a.anchors=[null,null]
  a.pivot=null
  a.speed=0.
  a.turn=0.
  update_posture(a,i,dt)

func keeper(i,b,v):
 if dives.has(i) or scoops.has(i):return
 var a=squad[i]
 var side=-1 if i==4 else 1
 var gap=21.-side*(b.x-CENTER.x)
 var step=clampf(2.6-gap*.09,.65,2.3)
 var z=b.y*clampf(3./maxf(1.,gap),.12,.68)
 var speed=side*v.x
 var eta=(a.pos.x-b.x)*side/maxf(.01,speed)
 if speed>3.5 and eta>0. and gap<16. and absf(b.y+v.y*gap/speed)<2.15:
  if not read_since.has(i):read_since[i]=elapsed
  if elapsed-read_since[i]>.08:
   z=b.y+v.y*eta
   var offset=z-a.pos.y
   if gap<6. and eta<.65 and eta>.36 and absf(offset)<.25 and ball.position.y<.24 and i!=holder and speed<14.:
    draw_player(i)
    scoops[i]=Scoop.new(self,i,offset-.57*v.y/speed)
    for j in [10,12]:get_node("Guante%d_%d"%[i,j]).hide()
    read_since.erase(i)
    return
   if eta<.53 and eta>.075 and absf(offset)>.36 and absf(offset)<2.55 and i!=holder:
    var h=maxf(.11,ball.position.y+ball.linear_velocity.y*eta-4.905*eta*eta)
    draw_player(i)
    dives[i]=Dive.new(elapsed,a,host.players[i],side,offset,h,eta-.045)
    dive_count+=1
    read_since.erase(i)
    return
 else:read_since.erase(i)
 a.support=CENTER+Vector2(side*(21.-step),clampf(z,-1.72,1.72))

func announce(text):
 event=text
 event_until=elapsed+1.1

func goal_line(point,previous_point):
 var side=signf(point.x-CENTER.x)
 var line_x=CENTER.x+side*(21.+.11)
 var dx=point.x-previous_point.x
 if absf(dx)<.00001:return false
 var t=clampf((line_x-previous_point.x)/dx,0.,1.)
 var crossing=previous_point.lerp(point,t)
 return absf(crossing.z)<1.39 and crossing.y<1.89

func stoppage(p,b):
 var side=signf(b.x-CENTER.x)
 var last=last_touch/5 if last_touch>=0 else team
 restart_team=1-last
 spot=b.clamp(CENTER-HALF+Vector2(.32,.32),CENTER+HALF-Vector2(.32,.32))
 if absf(b.x-CENTER.x)>21.11:
  var defending=1 if side>0 else 0
  if goal_line(p,previous_ball):
   score[1-defending]+=1
   announce("GOL")
   spot=CENTER
   restart_team=defending
  elif last==defending:
   spot=Vector2(CENTER.x+side*20.65,signf(b.y)*12.15)
   announce("CÓRNER")
  else:
   spot=Vector2(CENTER.x+side*18.,0)
   announce("SAQUE DE ARCO")
 else:announce("LATERAL")
 dead_until=elapsed+1.25
 event_until=dead_until
 restarts+=1

func resume_play():
 for i in scoops.keys():release_gloves(i)
 dives.clear()
 read_since.clear()
 set_team(restart_team)
 if spot==CENTER:
  for i in range(10):
   spawn_player(squad[i],i)
  if team==1:
   squad[5].pos=CENTER+Vector2(.435,0)
   squad[0].pos=CENTER-Vector2(3.54,0)
 var best=INF
 for i in range(10):
  var a=squad[i]
  var d=a.pos.distance_to(spot)
  if i not in guards and d<best and (i%5!=4 or event=="SAQUE DE ARCO"):
   best=d
   kickoff=i
 if event=="SAQUE DE ARCO":kickoff=team*5+4
 var dir=spot.direction_to(CENTER) if spot!=CENTER else Vector2.RIGHT*(1 if team==0 else -1)
 var behind=spot-dir*.435
 for bend in [0.,.85,-.85,1.45,-1.45]:
  var option=spot-dir.rotated(bend)*.435
  if option==option.clamp(CENTER-bounds,CENTER+bounds):
   behind=option
   break
 for i in range(10):
  var a=squad[i]
  if i==kickoff or a.pos.distance_to(spot)<(3. if i in guards else 1.3):
   a.pos=behind if i==kickoff else spot+dir.rotated(.64*(i%5-2))*3.3
   a.pos=a.pos.clamp(CENTER-bounds,CENTER+bounds)
   a.face=a.pos.direction_to(spot)
  a.velocity=Vector2.ZERO
  a.face=a.pos.direction_to(spot)
  a.turn=0.
  a.pick=-1
  a.start_pose=true
  a.fake_start=-10.
  a.look=0.
  a.jolt=Vector2.ZERO
  a.support=a.pos
  a.kick_until=-1.
  a.sole_until=-1.
  a.anchors=[null,null]
  a.pivot=null
  for k in range(2):
   a.boots[k].position=at(a.pos+a.face.orthogonal()*(k*2-1)*.15,.085)
  update_posture(a,i,1./120.)
 ball.queue_free()
 ball=RigidBody3D.new()
 new_ball(spot)
 holder=-1
 target=-1
 direct=-1
 last_touch=-1
 touched_at=-10.
 clean=false
 first_flight=false
 pending_shot=-1
 restart_due=true
 entitled=kickoff
 responsible=kickoff
 sent=false
 stable=0.
 dead_until=-1.

var previous_ball=Vector3(12,.11,0)
func _physics_process(dt):
 if restart_due and elapsed>event_until+1.6:restart_due=false
 if dead_until>=0:
  elapsed+=dt
  for i in dives.keys():
   move_player(i,plane(ball.position),Vector2.ZERO,-1,dt)
   sync_keeper(i)
  if elapsed>=dead_until:
   resume_play()
   previous_ball=ball.position
  return
 var b=plane(ball.position)
 if absf(b.x-CENTER.x)>21.11 or absf(b.y)>12.61:
  stoppage(ball.position,b)
  return
 previous_ball=ball.position
 for i in [4,9]:keeper(i,b,plane(ball.linear_velocity))
 super._physics_process(dt)
 for i in [4,9]:sync_keeper(i)

func render(delta):
 for i in range(10):draw_player(i)
 host.ball.transform=ball.transform
 var center=at(CENTER,.45)
 var goal=at(plane(ball.position).clamp(CENTER-HALF,CENTER+HALF),.6)
 var zoom=clampf((46.-host.distance)/32.,.06,.94)
 focus=focus.lerp(center.lerp(goal,.98 if close_view else zoom),1.-exp(-delta*6.))
 var pitch_angle=host.elevation*(.42 if close_view else 1.)
 var yaw=host.azimuth
 host.camera.position=focus+host.distance*(.16 if close_view else 1.)*Vector3(sin(yaw)*cos(pitch_angle),sin(pitch_angle),cos(yaw)*cos(pitch_angle))
 host.camera.fov=50.
 host.camera.look_at(focus)
 host.timer.text="AZUL    %d    —    %d    ROJO"%score
 host.detail.text="%02d:%02d    ·    5 contra 5    ·    42 × 25 m"%[int(elapsed)/60,int(elapsed)%60]
 host.contact.text=event if elapsed<event_until else ("PAUSA" if host.paused else "EN JUEGO")
 clock_label.text="Remates   %d  ·  %d"%shots
 host.hint.text="Q / E   Ejercicio    Espacio   Pausa    1 2 3   Ritmo    T   Cerca    A   Nuevo ataque    R   Reiniciar    Ratón   Zoom"
