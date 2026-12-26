extends SceneTree
const Rig=preload("res://articulaciones.gd")
var scene
func _initialize():
 call_deferred("check_viewer")

func press(key):
 var event=InputEventKey.new()
 event.pressed=true
 event.keycode=key
 scene._input(event)

func check_viewer():
 scene=load("res://field.tscn").instantiate()
 root.add_child(scene)
 await process_frame
 press(KEY_SPACE)
 press(KEY_S)
 press(KEY_RIGHT)
 assert(abs(scene.clock-2.655)<.0001)
 press(KEY_C)
 await process_frame
 assert(scene.players[1][0].visible)
 press(KEY_C)
 press(KEY_V)
 press(KEY_3)
 assert(scene.rate==.25 and scene.azimuth>1.)
 if not scene.local_engine and "--require-engine" in OS.get_cmdline_user_args():
  printerr("Motor ausente")
  quit(1)
  return
 if scene.local_engine:
  for speed in [18,21,25]:
   scene.recalculate(speed)
   while scene.worker.is_started():await process_frame
   press(KEY_C)
   assert(scene.compare and abs(scene.runs[1][720][1]*3.6-speed)<.45)
   var actual=scene.runs[0][720][1]*3.6
   print("Objetivo ",speed," km/h, medido ",actual)
   if scene.status!="" or abs(actual-speed)>.45:
    printerr("Error en la simulación ",scene.status)
    quit(1)
    return
  press(KEY_C)
  assert(abs(scene.runs[0][720][1]*3.6-25.)<.45)
 scene.timeline.value=1.25
 assert(scene.paused and not scene.sprint_only and abs(scene.clock-1.25)<.0001)
 for index in range(1,8):
  press(KEY_E)
  assert(scene.mode==index)
  scene.seek(scene.duration*.5)
  await process_frame
  await process_frame
  assert(scene.ball.visible==(index>=3))
  assert(scene.players[1][0].visible==(index in [3,4,7]))
  assert(scene.posts[0].visible==(index==1))
  assert(scene.cones[0].visible==(index==6))
  assert(scene.players[0][0].position.is_finite())
  assert(scene.camera.position.is_finite())
  if index==5:
   var worst=0.
   for frame in range(520):
    scene.clock=frame*.005
    scene.show_exercise()
    worst=maxf(worst,Rig.error(scene.players[0]))
   print("Cabezazo, desviación máxima en mm ",worst*1000.)
   assert(worst<.00002)
  scene.seek(scene.duration-.005)
  press(KEY_SPACE)
  scene._process(.05)
  assert(scene.clock<.06)
 press(KEY_E)
 assert(scene.mode==8 and scene.game and not scene.timeline.visible)
 var game=scene.game
 press(KEY_T)
 assert(game.close_view)
 press(KEY_T)
 assert(not game.close_view)
 for k in range(2):
  var a=game.squad[0]
  var foot=a.boots[k]
  # Probe all three faces of both boots without moving the game ball.
  var medial=Vector3.BACK*(k*2-1)
  assert(game.surface_at(foot,foot.to_global(medial*.166))=="Interior")
  assert(game.surface_at(foot,foot.to_global(-medial*.166))=="Exterior")
  assert(game.surface_at(foot,foot.to_global(Vector3.DOWN*.182))=="Suela")
 # Verify a first-time pass reaches a third player before starting a
 # separate pressing drill. A long successful streak is valid play.
 for tick in range(2400):
  await physics_frame
  if game.third_man>0:break
 assert(game.first_completed>=1 and game.third_man>=1 and game.passes>=2)
 press(KEY_R)
 game=scene.game
 var changes=0
 var first_red=game.red
 var passer=game.responsible
 for tick in range(2400):
  await physics_frame
  if tick%12==1:
   for i in range(5):
    game.draw_player(i)
    assert(Rig.error(scene.players[i])<.00002)
  if game.changes!=changes:
   assert(game.red==passer and game.holder==first_red)
   assert(game.stable>=.16 and game.last_touch==first_red)
   assert(game.squad[game.red].kit[0].material_override.albedo_color.to_html(false)=="ce1f34")
   changes=game.changes
   first_red=game.red
  passer=game.responsible
  if changes>0 and game.passes>=2:break
 assert(game.passes>=2 and changes>0)
 press(KEY_SPACE)
 var time=game.elapsed
 for i in range(5):await physics_frame
 assert(game.elapsed==time)
 press(KEY_3)
 press(KEY_R)
 assert(scene.game!=game and not paused and Engine.time_scale==1.)
 game=scene.game
 # One glancing contact cannot steal possession. Sustained control can.
 var rival=game.squad[game.red]
 game.touch(rival.boots[0])
 game.possession(rival.pos,Vector2.ZERO,.01)
 game.possession(rival.pos,Vector2(4.,0),.2)
 assert(game.changes==0 and game.red==4)
 for i in range(20):game.possession(rival.pos,Vector2.ZERO,.01)
 assert(game.changes==1 and game.red==0)
 press(KEY_E)
 assert(scene.mode==9)
 press(KEY_E)
 assert(scene.mode==0 and not scene.ball.visible and scene.timeline.visible)
 assert(not scene.players[4][0].visible)
 print("10 ejercicios OK")
 print("Visor OK")
 quit()
