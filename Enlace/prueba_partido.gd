extends SceneTree
const Rig=preload("res://articulaciones.gd")

func _initialize():call_deferred("run")

func run():
 var scene=load("res://field.tscn").instantiate()
 root.add_child(scene)
 scene.select_drill(9)
 var g=scene.game
 assert(g.squad.size()==10 and g.HALF*2==Vector2(42,25))
 assert(g.keeper_parts.size()==2)
 var worst=0.
 var cluster=0
 var close_pairs=0
 var longest=0
 var contact=0
 for tick in range(14400):
  await physics_frame
  assert(g.ball.position.is_finite() and g.guards.size()==5)
  if tick%4!=0:continue
  var near=0
  var duel=false
  var b=g.plane(g.ball.position)
  for i in range(10):
   if g.dead_until<0:
    if g.squad[i].pos.distance_to(b)<2.:near+=1
    for j in range(i):
     var gap=g.squad[i].pos.distance_to(g.squad[j].pos)
     if i/5==j/5 and gap<2.:close_pairs+=1
     if gap<.68:duel=true
   assert((i in g.guards)==(i/5!=g.team))
   g.draw_player(i)
   worst=maxf(worst,Rig.error(scene.players[i]))
   assert(worst<.00002)
  if near>=3:cluster+=1
  contact=contact+1 if duel else 0
  longest=maxi(longest,contact)
 print("Tres cerca (s) ",cluster/30.," · pares del mismo equipo (s) ",close_pairs/30.," · contacto continuo (s) ",longest/30.," · estiradas ",g.dive_count)
 assert(g.runs>0 and cluster<30*12)
 print("120 s · pases ",g.passes," · remates ",g.shots," · goles ",g.score," · reinicios ",g.restarts," · error en mm ",worst*1000.)
 assert(g.passes>0 and g.restarts>0)
 for side in [-1,1]:
  var p=Vector3(g.CENTER.x+side*21.2,.5,0)
  var prev=p-Vector3(side*.2,0,0)
  assert(g.goal_line(p,prev))
  assert(not g.goal_line(p+Vector3.UP*2,prev+Vector3.UP*2))
  assert(not g.goal_line(p+Vector3.BACK*2,prev+Vector3.BACK*2))
  var defending=1 if side>0 else 0
  g.previous_ball=prev
  g.stoppage(p,g.plane(p))
  assert(g.spot==g.CENTER and g.restart_team==defending)
  g.resume_play()
  assert(g.kickoff/5==defending and g.team==defending)
  for i in range(10):
   assert((g.squad[i].pos.x-g.CENTER.x)*(1 if i<5 else -1)<0)
 print("Partido OK")
 quit()
