extends SceneTree
const Rig=preload("res://articulaciones.gd")
func _initialize():call_deferred("run")

func run():
 var view=load("res://field.tscn").instantiate()
 root.add_child(view)
 for end in [-1,1]:
  for z in [0.,.1,-.1,.2,-.2,.30]:
   view.select_drill(9)
   var g=view.game
   var i=4 if end<0 else 9
   # Initial velocity belongs to this test fixture only.
   g.ball.position=Vector3(12.+end*14.,.111,z)
   g.ball.linear_velocity=Vector3(end*12.,0.,0.)
   var highest=0.
   var worst=0.
   var penetration=0.
   var held=0
   for tick in range(390):
    await physics_frame
    g.draw_player(i)
    worst=maxf(worst,Rig.error(view.players[i]))
    highest=maxf(highest,g.ball.position.y)
    if g.scoops.has(i):
     if g.scoops[i].secured and g.ball.position.y>.65:held+=1
     for hand in g.scoops[i].pads:
      for pad in hand.get_children():
       if pad is CollisionShape3D:
        var p=pad.to_local(g.ball.position)
        var half=pad.shape.size*.5
        penetration=maxf(penetration,.11-(p-p.clamp(-half,half)).length())
   print(end," · z ",z," · embolsadas ",g.catches," · altura ",highest," · pasos arriba ",held," · penetración mm ",penetration*1000.," · unión mm ",worst*1000.)
   var valid=g.scoops.is_empty() and worst<.00002 and not g.ball.freeze
   if z==.30:valid=valid and g.catches==0
   else:valid=valid and g.catches==1 and held>30 and g.ball.position.y<.35 and penetration<.005
   if not valid:
    quit(1)
    return
 var aimed=0
 var error=0.
 for n in range(7):
  view.select_drill(9,n)
  var g=view.game
  var first=-1
  for tick in range(480):
   await physics_frame
   if g.shots[0]>0 and first<0:first=tick
   if n<6 and first>=0 and tick==first+5:
    var p=g.ball.position
    var v=g.ball.linear_velocity
    var z=p.z+(33.-p.x)*v.z/maxf(.01,v.x)
    if v.x>0 and absf(z)<1.39:aimed+=1
    error+=absf(z-g.shot_point.y)
    break
  if first<0:
   quit(1)
   return
  if n==6:print("Ataque central · embolsadas ",g.catches)
 print("Proyección entre palos ",aimed,"/6 · error lateral medio ",error/6.)
 if aimed<4:
  quit(1)
  return
 print("Recepción OK")
 quit()
