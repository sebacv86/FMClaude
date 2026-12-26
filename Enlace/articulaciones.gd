extends RefCounted

# Maximum socket mismatch (metres), including unintended scale changes.
static func error(nodes):
 var worst=0.
 for n in nodes:
  if not n.transform.is_finite():return INF
  worst=maxf(worst,(n.scale-Vector3.ONE).length())
 var hip=nodes[0]
 var chest=nodes[7]
 worst=maxf(worst,(hip.position+chest.basis.y*.071).distance_to(nodes[13].position))
 worst=maxf(worst,(hip.position+chest.basis.y*.105).distance_to(chest.position))
 worst=maxf(worst,(chest.position+chest.basis.y*.455).distance_to(nodes[8].position))
 for k in range(2):
  var j=1+k*3
  var side=1-2*k
  worst=maxf(worst,(hip.position-hip.basis.z*side*.095).distance_to(nodes[j].position))
  for bone in [j,j+1,9+k*2]:
   var length=.294 if bone>=9 else .435
   var end=nodes[bone].position-nodes[bone].basis.y*length
   worst=maxf(worst,end.distance_to(nodes[bone+1].position))
  var shoulder=chest.position+chest.basis.y*.345-chest.basis.z*side*.215
  worst=maxf(worst,shoulder.distance_to(nodes[9+2*k].position))
 return worst
