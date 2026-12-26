from pathlib import Path
def player(i,x,yaw):
    return f"""
    <body name="base{i}" pos="{x} 0 .955" euler="0 0 {yaw}">
      <geom type="capsule" fromto="0 .235 0 0 .235 -.83" size=".055"/>
      <geom type="box" pos=".04 .235 -.901" size=".14 .056 .052"/>
      <body name="thigh{i}">
        <joint name="hip{i}" axis="0 -1 0" range="-1.3 1.5"/>
        <geom type="capsule" fromto="0 0 0 0 0 -.43" size=".071" mass="8"/>
        <body name="shin{i}" pos="0 0 -.43">
          <joint name="knee{i}" axis="0 1 0" range="0 2.35"/>
          <geom type="capsule" fromto="0 0 0 0 0 -.43" size=".048" mass="3.5"/>
          <body name="boot{i}" pos="0 0 -.43">
            <joint name="ankle{i}" axis="0 -1 0" range="-.85 .65"/>
            <geom name="toe{i}" type="box" size=".139 .058 .056" pos=".052 0 -.018" mass="1.1" friction=".65"/>
          </body>
        </body>
      </body>
    </body>"""
xml="""<mujoco>
  <compiler angle="radian"/>
  <option timestep=".0005" integrator="implicitfast" cone="elliptic"/>
  <default>
    <geom solref=".005 .34" solimp=".94 .99 .001" friction=".65"/>
    <joint damping="3" armature=".02"/>
  </default>
  <worldbody>
    <geom type="plane" size="20 20 .1" condim="6" friction=".65 .003 .005"/>
    <body name="ball" pos="-2.65 0 .11">
      <freejoint/>
      <inertial pos="0 0 0" mass=".43" diaginertia=".00347 .00347 .00347"/>
      <geom name="leather" type="sphere" size=".11"/>
    </body>"""
xml+=player(0,-3,0)+player(1,3,3.141592653589793)
xml+="\n  </worldbody>\n  <actuator>"
for i in range(2):
    for j,k,d,f in [('hip',1100,82,270),('knee',690,33,185),('ankle',200,5,65)]:
        xml+=f'\n    <position joint="{j}{i}" kp="{k}" kv="{d}" forcerange="-{f} {f}"/>'
Path("pitch.xml").write_text(xml+"\n  </actuator>\n</mujoco>\n")
