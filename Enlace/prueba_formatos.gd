extends SceneTree
func _initialize():call_deferred("run")
func run():
 var scene=load("res://field.tscn").instantiate()
 root.add_child(scene)
 scene.select_drill(8)
 for attackers in range(2,6):
  for markers in range(1,5):
   scene.sizes[0].select(attackers-2)
   scene.sizes[1].select(markers-1)
   scene.sizes[1].item_selected.emit(markers-1)
   var g=scene.game
   var previous=g.guards.duplicate()
   var lost=g.responsible
   for tick in range(1200):
    await physics_frame
    assert(g.squad.size()==attackers+markers and g.guards.size()==markers)
    if previous!=g.guards:
     assert(lost in g.guards and g.holder in previous and g.holder not in g.guards)
     previous=g.guards.duplicate()
    lost=g.responsible
    assert(g.target not in g.guards)
   print(attackers,"v",markers," · ",g.passes," pases, ",g.changes," cambios")
 quit()
