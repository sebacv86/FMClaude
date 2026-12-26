extends SceneTree
const Rig=preload("res://articulaciones.gd")

func _initialize():
 call_deferred("run_rounds")

func run_rounds():
 var scene=load("res://field.tscn").instantiate()
 root.add_child(scene)
 var long_run="--larga" in OS.get_cmdline_user_args()
 var completed=0
 var fakes=0
 var releases=0
 var shields=0
 var close_ticks=0
 var sudden=0
 var max_lift=0.
 var max_turn=0.
 var soles=0
 var inside=0
 var outside=0
 for k in range(1 if long_run else 5):
  scene.select_drill(8)
  var game=scene.game
  var best=0
  var last_event=0.
  var longest=0.
  var count=0
  var worst=0.
  var heights=[]
  var angles=[]
  for n in range(28800 if long_run else 7200):
   await physics_frame
   for i in range(5):
    game.draw_player(i)
    worst=maxf(worst,Rig.error(scene.players[i]))
    if n%4==0:
     var y=scene.players[i][0].position.y
     var angle=scene.players[i][7].quaternion
     if n==0:
      heights.append(y)
      angles.append(angle)
     var dy=absf(y-heights[i])
     var rotation=rad_to_deg(angle.angle_to(angles[i]))
     heights[i]=y
     angles[i]=angle
     max_lift=maxf(max_lift,dy)
     max_turn=maxf(max_turn,rotation)
     if dy>.045 or rotation>21.:sudden+=1
   if game.squad[game.red].pos.distance_to(game.plane(game.ball.position))<1.5:close_ticks+=1
   if worst>=.00002:
    printerr("Separación en metros ",worst," en ",game.elapsed)
    quit(1)
    return
   var p=game.ball.position
   if not p.is_finite() or p.y<0 or absf(p.x-12)>6.5 or absf(p.z)>5.5:
    printerr("Pelota fuera del recinto ",p," en ",game.elapsed)
    quit(1)
    return
   if count!=game.passes+game.changes:
    count=game.passes+game.changes
    last_event=game.elapsed
   longest=maxf(longest,game.elapsed-last_event)
   best=maxi(best,game.streak)
  print("Desviación máxima en mm ",worst*1000.)
  fakes+=game.feints
  releases+=game.releases_after_feint
  shields+=game.shields
  print("Amagues ",game.feints," protección ",game.shields," cortes con dominio ",game.cuts)
  completed+=game.first_completed
  soles+=game.surfaces["Suela"]
  inside+=game.surfaces["Interior"]
  outside+=game.surfaces["Exterior"]
  if game.first_completed>game.first_attempts or game.first_completed>game.passes:
   quit(1)
   return
  print(game.surfaces)
  print("Primera ",game.first_completed," de ",game.first_attempts," a un tercero ",game.third_man," disputas ",game.duels)
  print("Ronda %d · pases %d · cambios %d · mejor racha %d · intervalo máximo %.2f s"%[k+1,game.passes,game.changes,best,longest])
  if best<2 or game.changes<1 or longest>25.:
   quit(1)
   return
 print("Presión a menos de 1,5 m (s) ",close_ticks/120.," cambios bruscos ",sudden," altura máxima entre cuadros ",max_lift," giro máximo ",max_turn)
 if fakes==0 or releases==0 or shields==0 or max_turn>21. or max_lift>.06:
  printerr("Revisar la continuidad y las acciones bajo presión")
  quit(1)
  return
 if completed<1 or inside<=outside or soles==0:
  printerr("Revisar los pases de primera y las superficies de recepción")
  quit(1)
  return
 quit()
