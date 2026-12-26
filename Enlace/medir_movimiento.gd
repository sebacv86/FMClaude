extends SceneTree
# Measures how the outfield players move in the live 5 v 5.
# Prints numbers only. It asserts nothing and changes nothing.
# Run: godot --headless --path Enlace --fixed-fps 30 --script res://medir_movimiento.gd

const GROUND=.092
const BINS=[1.,3.,5.,99.]
const NAMES=["0-1","1-3","3-5","5+"]

func _initialize():call_deferred("run")

func bin(speed):
 for n in range(BINS.size()):
  if speed<BINS[n]:return n
 return BINS.size()-1

func run():
 var scene=load("res://field.tscn").instantiate()
 root.add_child(scene)
 scene.select_drill(9)
 var g=scene.game
 var dt=1./Engine.physics_ticks_per_second
 var last={}
 var last_v={}
 var down={}
 var slide=[0.,0.,0.,0.]
 var slid=[0.,0.,0.,0.]
 var grounded=[0,0,0,0]
 var ticks=[0,0,0,0]
 var both=[0,0,0,0]
 var none=[0,0,0,0]
 var stretched=[0,0,0,0]
 var steps=[0,0,0,0]
 var step_sum=[0.,0.,0.,0.]
 var accel_peak=0.
 var accel_sum=0.
 var samples=0
 var top=0.
 var spin=[0.,0.,0.,0.]
 for tick in range(7200):
  await physics_frame
  if g.dead_until>=0:
   last.clear()
   last_v.clear()
   continue
  for i in range(10):
   if i%5==4:continue
   var a=g.squad[i]
   var n=bin(a.velocity.length())
   ticks[n]+=1
   top=maxf(top,a.velocity.length())
   spin[n]+=absf(a.turn)
   if last_v.has(i):
    var acc=(a.velocity-last_v[i]).length()/dt
    accel_peak=maxf(accel_peak,acc)
    accel_sum+=acc
    samples+=1
   last_v[i]=a.velocity
   var on=0
   for k in range(2):
    var key=i*2+k
    var boot=a.boots[k]
    var p=g.plane(boot.position)
    var low=boot.position.y<GROUND
    if low:
     on+=1
     grounded[n]+=1
     if last.has(key) and last[key][1]:
      var d=p.distance_to(last[key][0])
      slide[n]+=d/dt
      slid[n]+=d
     var socket=a.pos+a.face.orthogonal()*(2*k-1)*.095
     var ankle=p-Vector2.from_angle(-boot.rotation.y)*.05
     if ankle.distance_to(socket)>.405:stretched[n]+=1
     if not (last.has(key) and last[key][1]):
      # Touchdown: distance from the other boot's last touchdown.
      if down.has(i*2+1-k):
       steps[n]+=1
       step_sum[n]+=p.distance_to(down[i*2+1-k])
      down[key]=p
    last[key]=[p,low]
   if on==2:both[n]+=1
   if on==0:none[n]+=1
 print("Body speed (m/s)      | ",NAMES)
 var row=func(name,values):print(name," | ",values)
 var share=[]
 var mean_slide=[]
 var reach=[]
 var two=[]
 var air=[]
 var length=[]
 var turn=[]
 for n in range(4):
  share.append(snapped(100.*ticks[n]/maxf(1,ticks[0]+ticks[1]+ticks[2]+ticks[3]),.1))
  mean_slide.append(snapped(slide[n]/maxf(1,grounded[n]),.01))
  reach.append(snapped(100.*stretched[n]/maxf(1,grounded[n]),.1))
  two.append(snapped(100.*both[n]/maxf(1,ticks[n]),.1))
  air.append(snapped(100.*none[n]/maxf(1,ticks[n]),.1))
  length.append(snapped(step_sum[n]/maxf(1,steps[n]),.01))
  turn.append(snapped(spin[n]/maxf(1,ticks[n]),.01))
 row.call("Time share (%)        ",share)
 row.call("Grounded boot slide m/s",mean_slide)
 row.call("Leg at full reach (%) ",reach)
 row.call("Both boots down (%)   ",two)
 row.call("No boot down (%)      ",air)
 row.call("Step length (m)       ",length)
 row.call("Mean turn rate (rad/s)",turn)
 print("Top speed ",snapped(top,.01)," m/s · mean accel ",snapped(accel_sum/maxf(1,samples),.01)," · peak accel ",snapped(accel_peak,.01)," m/s2")
 quit()
