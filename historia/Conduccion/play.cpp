#include <Jolt/Jolt.h>

#include <Jolt/Core/Factory.h>
#include <Jolt/Core/JobSystemSingleThreaded.h>
#include <Jolt/Core/TempAllocator.h>
#include <Jolt/Physics/Body/BodyCreationSettings.h>
#include <Jolt/Physics/Collision/Shape/BoxShape.h>
#include <Jolt/Physics/Collision/Shape/CapsuleShape.h>
#include <Jolt/Physics/Collision/Shape/SphereShape.h>
#include <Jolt/Physics/PhysicsSystem.h>
#include <Jolt/RegisterTypes.h>
#include <algorithm>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <vector>
using namespace std;
const double dt = .0005;
struct Vec {
  double x, y;
  Vec operator+(Vec a) const { return {x + a.x, y + a.y}; }
  Vec operator-(Vec a) const { return {x - a.x, y - a.y}; }
  Vec operator*(double t) const { return {x * t, y * t}; }
  double norm() const { return hypot(x, y); }
  double angle() const { return atan2(y, x); }
};
Vec unit(double a) { return {cos(a), sin(a)}; }
struct Boot {
  double p[7], v[6];
};
using namespace JPH;
struct Layers : BroadPhaseLayerInterface,
                ObjectVsBroadPhaseLayerFilter,
                ObjectLayerPairFilter {
  uint GetNumBroadPhaseLayers() const override { return 1; }
  BroadPhaseLayer GetBroadPhaseLayer(ObjectLayer) const override {
    return BroadPhaseLayer(0);
  }
  bool ShouldCollide(ObjectLayer, ObjectLayer) const override { return true; }
  bool ShouldCollide(ObjectLayer, BroadPhaseLayer) const override {
    return true;
  }
};
struct State {
  Vec3 p, v, w;
  Quat q;
};
struct Kick {
  int step;
  Vec p;
  double yaw;
  Vec vel;
  double z;
};
struct World : ContactListener {
  Layers layers;
  TempAllocatorImpl tmp{4 << 20};
  JobSystemSingleThreaded jobs{256};
  PhysicsSystem sys;
  BodyInterface &api = sys.GetBodyInterface();
  BodyID ball, foot[2], net;
  int touch = 0;
  bool caught = false;
  float depth = 0;
  void OnContactAdded(const Body &a, const Body &b, const ContactManifold &c,
                      ContactSettings &s) override {
    auto other = a.GetID() == ball ? b.GetID() : a.GetID();
    if (other == net)
      caught = true;
    for (int i = 0; i < 2; i++)
      if (other == foot[i]) {
        touch = i + 1;
        depth = max(depth, c.mPenetrationDepth);
      }
  }
  void OnContactPersisted(const Body &a, const Body &b,
                          const ContactManifold &c,
                          ContactSettings &s) override {
    OnContactAdded(a, b, c, s);
  }
  BodyID add(const Shape *shape, Vec3 p, EMotionType mode, float bounce,
             float friction, Quat rotation = Quat::sIdentity()) {
    BodyCreationSettings s(shape, p, rotation, mode, 0);
    s.mFriction = friction;
    s.mRestitution = bounce;
    s.mAllowSleeping = false;
    s.mLinearDamping = 0;
    s.mAngularDamping = .06f;
    if (mode == EMotionType::Dynamic) {
      s.mOverrideMassProperties =
          EOverrideMassProperties::MassAndInertiaProvided;
      s.mMassPropertiesOverride.mMass = .43f;
      s.mMassPropertiesOverride.mInertia =
          Mat44::sScale(Vec3::sReplicate(.00347f));
    }
    return api.CreateAndAddBody(s, mode == EMotionType::Static
                                       ? EActivation::DontActivate
                                       : EActivation::Activate);
  }
  World() {
    sys.Init(128, 0, 256, 256, layers, layers, layers);
    sys.SetContactListener(this);
    sys.SetGravity(Vec3(0, 0, -9.81));
    auto s = sys.GetPhysicsSettings();
    s.mSpeculativeContactDistance = .00008;
    s.mPenetrationSlop = .00005;
    s.mMinVelocityForRestitution = .24;
    s.mConstraintWarmStart = false;
    s.mUseBodyPairContactCache = false;
    s.mMaxInFlightBodyPairs = 256;
    sys.SetPhysicsSettings(s);
    auto st = EMotionType::Static;
    add(new BoxShape(Vec3(55, 32, .5)), Vec3(15, 0, -.5), st, .56, .68);
    for (int i : {-1, 1})
      add(new CapsuleShape(1.25, .06), Vec3(42, i * 3.72, 1.25), st, .72, .4,
          Quat::sRotation(Vec3::sAxisX(), JPH_PI / 2));
    add(new CapsuleShape(3.72, .06), Vec3(42, 0, 2.50), st, .72, .4);
    net = add(new BoxShape(Vec3(.05, 3.73, 1.26)), Vec3(43.95, 0, 1.26), st,
              .045, .69);
    for (int i : {-1, 1})
      add(new BoxShape(Vec3(.935, .04, 1.24)), Vec3(42.975, i * 3.72, 1.24), st,
          .05, .8);
    ball =
        add(new SphereShape(.11), Vec3(0, 0, .11), EMotionType::Dynamic, 0, .6);
    for (int i = 0; i < 2; i++)
      foot[i] = add(new CapsuleShape(.0835, .054), Vec3(0, 0, 3),
                    EMotionType::Kinematic, .48, .033);
  }
  State read() {
    return {api.GetPosition(ball), api.GetLinearVelocity(ball),
            api.GetAngularVelocity(ball), api.GetRotation(ball)};
  }
  // Trial snapshots are used exclusively when designing the foot swings.
  void resetTrial(State v) {
    api.SetPositionAndRotation(ball, v.p, v.q, EActivation::Activate);
    api.SetLinearAndAngularVelocity(ball, v.v, v.w);
  }
  void tick() {
    touch = 0;
    auto v = api.GetLinearVelocity(ball);
    api.AddForce(ball, v * (-.0055f * v.Length()));
    auto w = api.GetAngularVelocity(ball);
    if (api.GetPosition(ball).GetZ() < .1102f && abs(v.GetZ()) < .15) {
      Vec3 spin(w.GetX(), w.GetY(), 0);
      api.AddTorque(ball,
                    spin * (-min(6.0f, .147f / max(.001f, spin.Length()))));
    }
    if (sys.Update(dt, 1, &tmp, &jobs) != EPhysicsUpdateError::None)
      abort();
  }
  void apply(int leg, const Boot &f) {
    Quat q(f.p[4], f.p[5], f.p[6], f.p[3]);
    Vec3 r = q * Vec3(.0525, 0, -.029), w = q * Vec3(f.v[3], f.v[4], f.v[5]);
    api.SetPositionAndRotation(foot[leg], Vec3(f.p[0], f.p[1], f.p[2]) + r,
                               q * Quat::sRotation(Vec3::sAxisZ(), -JPH_PI / 2),
                               EActivation::Activate);
    api.SetLinearAndAngularVelocity(
        foot[leg], Vec3(f.v[0], f.v[1], f.v[2]) + w.Cross(r), w);
  }
};
Vec pos(World *d) {
  auto v = d->read();
  return {v.p.GetX(), v.p.GetY()};
}
Vec vel(World *d) {
  auto v = d->read();
  return {v.v.GetX(), v.v.GetY()};
}
const Boot off = {{0, 0, 4, 1, 0, 0, 0}, {0}};
void empty(World *d, int n) {
  d->apply(0, off);
  d->apply(1, off);
  for (int k = 0; k < n; k++)
    d->tick();
}
void design() {
  ifstream f("course.txt");
  double t;
  Vec point;
  vector<int> steps;
  vector<Vec> path;
  while (f >> t >> point.x >> point.y) {
    steps.push_back(lround(t / dt));
    path.push_back(point);
  }
  ofstream out("touches.txt");
  out << setprecision(16);
  auto d = new World, e = new World;
  empty(d, steps[0] - 30);
  for (int i = 0; i < steps.size(); i++) {
    bool shot = i + 1 == steps.size();
    int n = shot ? 1100 : steps[i + 1] - steps[i];
    e->resetTrial(d->read());
    empty(e, 30);
    Vec origin = pos(e), vin = vel(e);
    Vec aim = shot ? Vec{42, 1.75} : path[i + 1];
    Vec forward = (aim - origin) * (1 / (dt * n));
    Vec want = forward + unit(forward.angle()) * (shot ? 1. : .82 * dt * n);
    Vec delta = (want - vin) * .75;
    double height = shot ? .057 : .11;
    double yaw = forward.angle();
    for (int it = 0; it < 18; it++) {
      Vec normal = unit(delta.angle());
      double bootYaw =
          yaw +
          clamp(remainder(delta.angle() - yaw, 6.283185) * .31, -.55, .55);
      double sep = sqrt(.164 * .164 - pow(height - .11, 2));
      Vec p = origin - normal * sep - unit(bootYaw) * .136;
      Vec v = vin + delta;
      e->resetTrial(d->read());
      for (int k = -30; k < 38; k++) {
        Vec a = p + v * (k * dt);
        Boot b = {
            {a.x, a.y, height + .029, cos(bootYaw / 2), 0, 0, sin(bootYaw / 2)},
            {v.x, v.y, 0, 0, 0, 0}};
        e->apply(1, b);
        e->apply(0, off);
        e->tick();
      }
      empty(e, n - 68);
      Vec err = aim - pos(e);
      if (it == 17 || (!shot && err.norm() < .003)) {
        cout << i << " " << origin.x << "," << origin.y
             << "  h=" << e->read().p.GetZ() << " err=" << err.norm()
             << " v=" << v.norm() << " angle=" << delta.angle() - yaw << "\n";
        out << steps[i] << " " << origin.x << " " << origin.y << " " << p.x
            << " " << p.y << " " << height + .029 << " " << v.x << " " << v.y
            << " " << bootYaw << "\n";
        d->resetTrial(e->read());
        break;
      }
      delta = delta + err * (.65 / (dt * n));
    }
  }
  delete e;
  delete d;
}
void replay(int mode) {
  World d;
  ifstream poses("boots.bin", ios::binary);
  Boot boots[2];
  ofstream log(mode == 2   ? "release.csv"
               : mode == 1 ? "control.csv"
                           : "ball.csv");
  log << setprecision(11);
  int prev = -100;
  int k = 0;
  while (poses.read((char *)boots, sizeof boots)) {
    for (int i = 0; i < 2; i++)
      d.apply(i, (mode == 1 || (mode == 2 && k >= 7500)) ? off : boots[i]);
    d.tick();
    auto [p, v, w, q] = d.read();
    if (d.touch) {
      if (k - prev > 16)
        cout << "touch " << k * dt << " " << d.touch << " " << p.GetX() << " "
             << p.GetY() << "\n";
      prev = k;
    }
    log << ++k * dt << ',' << p.GetX() << ',' << p.GetY() << ',' << p.GetZ()
        << ',' << q.GetW() << ',' << q.GetX() << ',' << q.GetY() << ','
        << q.GetZ();
    for (auto a : {v, w})
      log << ',' << a.GetX() << ',' << a.GetY() << ',' << a.GetZ();
    log << ',' << d.touch << ',' << d.caught << '\n';
  }
  cout << "depth mm " << d.depth * 1000 << " net " << d.caught << "\n";
}
int main(int argc, char **argv) {
  RegisterDefaultAllocator();
  Factory::sInstance = new Factory();
  RegisterTypes();
  if (argc == 1)
    design();
  else
    replay(argc > 2 ? atoi(argv[2]) : 0);
  UnregisterTypes();
  delete Factory::sInstance;
}
