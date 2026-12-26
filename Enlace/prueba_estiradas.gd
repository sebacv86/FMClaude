extends SceneTree
const Rig=preload("res://articulaciones.gd")
func _initialize():call_deferred("run")

func run():
 var view=load("res://field.tscn").instantiate()
 root.add_child(view)
 for end in [-1,1]:
  for z in [-1.1,0.,1.1,3.]:
   view.select_drill(9)
   var g=view.game
   var i=4 if end<0 else 9
   # Controlled initial conditions, before the first physics tick.
   g.ball.position=Vector3(g.CENTER.x+end*14.,.111,z)
   g.ball.linear_velocity=Vector3(end*12.,0.,0.)
   var worst=0.
   var low=1.
   var previous=g.squad[i].pos
   var step=0.
   for n in range(235):
    await physics_frame
    g.draw_player(i)
    var nodes=view.players[i]
    worst=maxf(worst,Rig.error(nodes))
    if g.dives.has(i):low=minf(low,nodes[0].position.y)
    step=maxf(step,previous.distance_to(g.squad[i].pos))
    previous=g.squad[i].pos
   print(end," z ",z," dives ",g.dive_count," contacts ",g.dive_contacts," goals ",g.score," error ",worst," low ",low," step ",step)
   var lateral=absf(z)==1.1
   var valid=worst<.00002 and g.dives.is_empty()
   if lateral:
    valid=valid and g.dive_count==1 and g.dive_contacts>0 and low<.32 and step<.065
    valid=valid and view.players[i][0].position.y>.6 and g.score==[0,0]
   else:valid=valid and g.dive_count==0
   if not valid:
    printerr("Error de estirada o recuperación")
    quit(1)
    return
 # These plays start with a stationary ball and a live forward.
 var contacts=0
 var shots=0
 for n in range(6):
  var key=InputEventKey.new()
  key.pressed=true
  key.keycode=KEY_A
  view._input(key)
  var g=view.game
  assert(g.squad.size()==10 and g.ball.linear_velocity==Vector3.ZERO)
  for tick in range(480):
   await physics_frame
   for i in [4,9]:
    g.draw_player(i)
    assert(Rig.error(view.players[i])<.00002)
  shots+=g.shots[0]
  if g.dive_contacts>0:contacts+=1
  print("Ataque ",n+1," · remates ",g.shots," · estiradas ",g.dive_count," · contactos ",g.dive_contacts," · goles ",g.score)
 if contacts==0 or shots==0:
  quit(1)
  return
 print("Estiradas OK")
 quit()
