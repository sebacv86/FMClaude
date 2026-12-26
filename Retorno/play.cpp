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
struct World : ContactListener {
  Layers layers;
  TempAllocatorImpl tmp{4 << 20};
  JobSystemSingleThreaded jobs{256};
  PhysicsSystem sys;
  BodyInterface &api = sys.GetBodyInterface();
  BodyID ball, foot[4], net;
  int touch = 0;
  bool caught = false;
  float depth = 0;
  void OnContactAdded(const Body &a, const Body &b, const ContactManifold &c,
                      ContactSettings &s) override {
    if (a.GetID() != ball && b.GetID() != ball)
      return;
    auto other = a.GetID() == ball ? b.GetID() : a.GetID();

    if (other == net)
      caught = true;
    for (int i = 0; i < 4; i++)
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
    for (int i = 0; i < 4; i++)
      foot[i] = add(new CapsuleShape(.0835, .054), Vec3(0, 0, 3),
                    EMotionType::Kinematic, .48, .033);
  }
  State read() {
    return {api.GetPosition(ball), api.GetLinearVelocity(ball),
            api.GetAngularVelocity(ball), api.GetRotation(ball)};
  }
  void tick() {
    touch = 0;
    for (auto id : {ball}) {
      if (id.IsInvalid())
        continue;
      auto v = api.GetLinearVelocity(id);
      api.AddForce(id, v * (-.0055f * v.Length()));
      auto w = api.GetAngularVelocity(id);
      if (api.GetPosition(id).GetZ() < .1102f && abs(v.GetZ()) < .15) {
        Vec3 spin(w.GetX(), w.GetY(), 0);
        api.AddTorque(id,
                      spin * (-min(6.0f, .147f / max(.001f, spin.Length()))));
      }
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
double wrap(double a) { return remainder(a, 2 * 3.141592653589793); }
Vec side(double a) { return {-sin(a), cos(a)}; }
Vec cap(Vec a, double m) { return a.norm() > m ? a * (m / a.norm()) : a; }
double clip(double a) { return clamp(a, 0., 1.); }
double smooth(double a) {
  a = clip(a);
  return a * a * (3 - 2 * a);
}
Vec predict(Vec b, Vec v, double horizon) {
  double s = v.norm(), a = 2.04 + .014 * s * s;
  double t = min(horizon, s / a);
  return b + v * (t - .5 * t * t * a / max(.001, s));
}
struct Ankle {
  Vec p;
  double h, yaw, pitch;
};
struct Player {
  Vec target, goal, p = {-1.23, .14}, v = {}, wish = {};
  double angle = 0, phase = .19, rate = 1.46, strength = 0;
  bool chasing = false, done = false, armed = false;
  double touchTime = 0, bootAngle = 0;
  Vec bootAt{}, bootV{};
  int lastCycle = 0;
  Player(Vec target) : target(target), goal(target) {
    angle = target.angle();
    p = unit(angle) * (-1.23) + side(angle) * .14;
  }
  double dodge = 0, elapsed = 4, fake = 0, protect = 0, pressure = 0, bias = 0;
  bool marking = false;
  void decide(Vec b, Vec u, const Player &other) {
    Vec heading = unit((target - b).angle()), lateral = side(heading.angle());
    Vec obstacle = other.p - b;
    double ahead = obstacle.x * heading.x + obstacle.y * heading.y;
    double across = obstacle.x * lateral.x + obstacle.y * lateral.y;
    double gap = (p - b).norm();
    Vec rel = other.p - p;
    double lane = rel.x * lateral.x + rel.y * lateral.y;
    elapsed += .025;
    if (elapsed > 1.38 && !marking && ahead > .95 && ahead < 3.9 &&
        gap < 1.36 && abs(across) < 1.75) {
      dodge = across > 0 ? -1 : 1;
      elapsed = 0;
    }
    if (elapsed > 1.04)
      dodge = 0;
    // Sell the opposite direction with the hips before the outside touch.
    fake = -dodge * sin(3.141593 * clip(elapsed / .34));
    double cut = dodge * smooth((elapsed - .17) / .16) *
                 (1 - smooth((elapsed - .72) / .32));
    protect = 0;
    if (!marking && gap < 1.55 && rel.norm() < 1.65 && abs(lane) > .23 &&
        ahead < .64) {
      protect = copysign(smooth((1.65 - rel.norm()) / .82), lane);
    }
    goal = abs(cut) > .01
               ? b + heading * 3.9 + lateral * (cut * 3.65)
               : (abs(protect) > .01
                      ? b + heading * 3.9 - lateral * (protect * 1.38)
                      : target);
    Vec f = unit((goal - b).angle());
    double remaining = (target - b).norm();
    chasing = gap > 1.25;
    done = remaining < .8 && u.norm() < .36;
    Vec spot = predict(b, u, .18) - f * .632 + side(f.angle()) * .135;
    wish = cap((spot - p) * 4.7, 6.7);
    if (done)
      wish = {};
    if (chasing && gap > 1.25) {
      Vec intercept =
          predict(b, u, min(.74, gap / 5.8)) - f * .68 + side(f.angle()) * .135;
      wish = cap((intercept - p) * 3.6, 6.9);
    }
    if ((goal - predict(b, u, 4)).norm() < .64)
      wish = cap((predict(b, u, 4) - f * .83 + side(f.angle()) * .14 - p) * 2.4,
                 4.);
    if (!marking) {
      wish = cap(wish + lateral * (1.65 * fake + .84 * protect), 6.8);
    } else if (gap > 1.03 || (other.p - b).norm() < gap) {
      // Approach side-on, then match the runner before reaching in.
      Vec line = predict(b, u, min(.53, gap / 6.4));
      double lead = p.x - b.x;
      if (lead > 1.1) {
        line.y += sin(other.angle) * .78 + other.v.y * .12;
        line.x += .48;
        wish = cap((line - p) * 2.4, 5.55);
      } else {
        line = predict(b, u, .28);
        line.x -= .42;
        wish = cap((line - p) * 4.0, 6.8);
      }
    }
  }
  // Brake and go around the other player before torso contact.
  void avoid(const Player &other, Vec b) {
    Vec r = other.p - p;
    double dist = r.norm();
    Vec n = unit(r.angle()), tangent = side(r.angle());
    auto dot = [](Vec a, Vec b) { return a.x * b.x + a.y * b.y; };
    double closing = dot(wish - other.v, n);
    if (dist < 2.45 && closing > 0) {
      double approach = dot(wish, n);
      double excess = approach - max(0., (dist - .49) * 3.6 + .65);
      if (excess > 0) {
        wish = wish - n * excess;
        double sign = dot(b - p, tangent) >= 0 ? 1 : -1;
        wish = cap(wish + tangent * (sign * min(2.1, excess * .66)), 6.9);
      }
    }
  }
  Vec accel{}, error{}, shock{};
  double stagger = 0, fall = -1, load = 1, blocked = 0;
  void balance(Vec impact, double t) {
    if (fall >= 0)
      return;
    // Extra capture distance after a velocity disturbance at hip height.
    error = error * exp(-dt * (1.8 + load * 4.4)) + impact * sqrt(.91 / 9.81);
    double reach = .36 + .15 * load - .045 * min(1., v.norm() / 6.);
    if (error.norm() > .14 || blocked > .045) {
      stagger = max(stagger, min(1., error.norm() / reach + blocked * 4.));
      shock = error;
    } else
      stagger *= exp(-dt * 3.6);
    if (error.norm() > reach || (blocked > .115 && error.norm() > .17)) {
      fall = t;
      armed = false;
      shock = error;
    }
  }
  void move(Vec b, Vec u, double t) {
    if (fall >= 0) {
      v = v * exp(-dt * 2.6);
      p = p + v * dt;
      return;
    }
    // Alternate support and flight, with a finite rise time for muscle force.
    double width = clamp(.29 - .032 * v.norm(), .108, .225);
    double phaseDist = abs(remainder(phase, .5));
    load = 1 - smooth((phaseDist - width + .025) / .056);
    Vec desired = wish * (1. - .48 * stagger) + cap(error * 4, 1.75);
    Vec command =
        cap((desired - v) * 13., desired.norm() < v.norm() ? 9.3 : 8.2);
    accel = accel + cap(command - accel, dt * 96);
    Vec dv = accel * (dt * load * min(1.62, .25 / width));
    v = v + dv;
    p = p + v * dt;
    bias += dt * 12 * (fake - bias);
    pressure += dt * 10 * (protect - pressure);
    double aim = v.norm() > .8 ? v.angle() : (goal - p).angle();
    if (marking && v.norm() < 1.7 && (b - p).norm() > 1.)
      aim = (b - p).angle();
    aim += .22 * bias - .16 * pressure;
    angle += clamp(wrap(aim - angle) * dt * 10, -4.7 * dt, 4.7 * dt);
    strength += dt * 9 * (clip(v.norm() / .9 + (done ? 0 : .45)) - strength);
    if (!armed)
      rate +=
          dt * 10 * (1.32 + .103 * min(5., v.norm()) + stagger * .34 - rate);
    phase += dt * rate;
    int cycle = int(phase + .25);
    double until = (cycle - phase) / rate;
    if (cycle > lastCycle && until < .13) {
      lastCycle = cycle;
      Vec future = predict(b, u, until);
      Vec to = goal - future;
      double dist = to.norm();
      double speed = min({5.65, 2.44 + v.norm() * .96, sqrt(4.25 * dist)});
      Vec incoming = cap(u, max(0., u.norm() - until * 2.1));
      Vec delta = unit(to.angle()) * speed - incoming;
      double a = delta.angle();
      bootAngle = angle + clamp(wrap(a - angle) * .42, -.62, .62);
      bootAt = future - unit(a) * .164 - unit(bootAngle) * .136;
      bootV = incoming + delta * .79;
      Vec reach = bootAt - (p + v * until - side(angle) * .095);
      if (stagger < .36 && !done && dist > .48 && delta.norm() > .18 &&
          reach.norm() < .475 && abs(wrap(a - bootAngle)) < 1.47 &&
          (goal - predict(b, u, 5)).norm() > .52) {
        armed = true;
        touchTime = t + until;
      }
    }
    if (armed && t > touchTime + .145)
      armed = false;
  }
  Vec plant[2]{};
  bool down[2] = {};
  Ankle ankle(int i, double t) {
    double s = i ? -1 : 1;
    double a = remainder(phase - (i ? .5 : 0), 1.);
    double r = abs(a), speed = v.norm();
    double lift = smooth((r - clamp(.29 - .032 * speed, .108, .225)) / .21),
           trailing = a > 0 ? 1. : 0.;
    double horiz = min(.39, r * speed / rate);
    double swing = (a > 0 ? -1 : 1) * horiz * (1 - smooth((r - .27) / .23));
    double high =
        lift * (.095 + speed * .044) *
        (.62 + (.12 + trailing * .44) * (1 - smooth((r - .35) / .15)));
    double tilt = lift * (a > 0 ? .83 : .05) * (1 - smooth((r - .34) / .16));
    // Cycle the heel towards the hip in early recovery, then drive the knee.
    double fast = smooth((speed - 5.56) / 1.15);
    double wind = smooth((r - .14) / .18) * (1 - smooth((r - .34) / .16));
    high += fast * wind * (a > 0 ? .095 : .035);
    tilt += fast * wind * (a > 0 ? .21 : -.06);
    swing += fast * wind * (a > 0 ? -.045 : .047);
    Vec base = p + side(angle) * (.135 * s) + unit(angle) * swing;
    base = base + cap(error, .17) * lift;
    double z = .083 + strength * high + .095 * stagger * lift, yaw = angle;
    if (i && armed) {
      double tau = t - touchTime;
      double w = 1 - smooth((abs(tau) - .018) / .11);
      Vec strike = bootAt + bootV * tau;
      base = base + (strike - base) * w;
      z += (.139 - z) * w;
      yaw += wrap(bootAngle - yaw) * w;
      tilt *= 1 - w;
    }
    // Stay planted in world coordinates while the center of mass passes the
    // foot.
    double support = clamp(.29 - .032 * speed, .108, .225);
    if (r < support + .055) {
      if (!down[i])
        plant[i] = p + side(angle) * ((.135 + .046 * stagger) * s) -
                   v * (a / rate) + cap(error, .11);
      down[i] = true;
      base = base + (plant[i] - base) * (1 - smooth((r - support) / .055));
    } else
      down[i] = false;
    Vec rel = base - p - side(angle) * (.095 * s);
    base = p + side(angle) * (.095 * s) + cap(rel, .49);
    return {base, max(z, .083 * cos(tilt) + .19 * sin(tilt)), yaw, tilt};
  }
};
Boot transform(Ankle a, Ankle old) {
  double h = .5 * a.yaw, k = .5 * a.pitch, rate = wrap(a.yaw - old.yaw) / dt;
  return {{a.p.x, a.p.y, a.h, cos(h) * cos(k), -sin(h) * sin(k),
           cos(h) * sin(k), sin(h) * cos(k)},
          {(a.p.x - old.p.x) / dt, (a.p.y - old.p.y) / dt, (a.h - old.h) / dt,
           -rate * sin(a.pitch), (a.pitch - old.pitch) / dt,
           rate * cos(a.pitch)}};
}
// Horizontal collision model. Three disks per player at chest height.
// Account for rotation of each shoulder when measuring closing velocity.
struct Contact {
  double impulse = 0, shoulder = 0;
};
double dot(Vec a, Vec b) { return a.x * b.x + a.y * b.y; }
Vec offset(double yaw, int i) { return side(yaw) * (.193 * i); }
void resolve(Player &a, Player &d, double prevA, double prevD, Contact &hit) {
  if ((d.p - a.p).norm() > .78)
    return;
  for (int i : {0, 1, -1})
    for (int j : {0, 1, -1}) {
      Vec x = offset(a.angle, i), y = offset(d.angle, j);
      Vec r = d.p + y - a.p - x;
      double overlap = (i ? .108 : .207) + (j ? .108 : .207) - r.norm();
      if (overlap <= 0)
        continue;
      Vec n = unit(r.angle()), tangent = side(r.angle());
      Vec fix = n * (.5 * overlap);
      a.p = a.p - fix;
      d.p = d.p + fix;
      Vec relative =
          a.v - d.v +
          ((x - offset(prevA, i)) - (y - offset(prevD, j))) * (1 / dt);
      double normal = max(0., dot(relative, n)) * .505;
      double friction =
          clamp(.5 * dot(relative, tangent), -.32 * normal, .32 * normal);
      Vec change = n * normal + tangent * friction;
      a.v = a.v - change;
      d.v = d.v + change;
      hit.impulse += normal * 76;
      if (i && j)
        hit.shoulder += normal * 76;
    }
}
// Project the proposed boots apart before passing their poses to Jolt.
// Nine samples along each capsule axis include both tips. The extra
// clearance covers the gap between samples and reduces sliding at contact.
bool avoidBoots(Ankle &a, Ankle &b) {
  if ((a.p - b.p).norm() > .48)
    return false;
  auto sample = [](Ankle x, int i) {
    double t = -.031 + .167 * i / 8;
    Vec r = x.p + unit(x.yaw) * (t * cos(x.pitch) - .029 * sin(x.pitch));
    return Vec3(r.x, r.y, x.h - t * sin(x.pitch) - .029 * cos(x.pitch));
  };
  Vec3 pts[9];
  for (int i = 0; i < 9; i++)
    pts[i] = sample(b, i);
  Vec3 delta = Vec3::sZero();
  double best = .122 * .122;
  for (int i = 0; i < 9; i++) {
    auto q = sample(a, i);
    for (auto y : pts) {
      auto d = q - y;
      if (d.LengthSq() < best) {
        best = d.LengthSq();
        delta = d;
      }
    }
  }
  if (best >= .122 * .122)
    return false;
  Vec diff = {delta.GetX(), delta.GetY()};
  Vec n = unit(diff.angle());
  double push =
      sqrt(max(0., .122 * .122 - delta.GetZ() * delta.GetZ())) - diff.norm();
  Vec shift = n * min(.004, max(0., push));
  double w = clamp(.5 + 3 * (a.h - b.h), .2, .8);
  a.p = a.p + shift * w;
  b.p = b.p - shift * (1 - w);
  return true;
}
int run(int argc, char **argv) {
  World w;
  Player players[] = {Player({30, 0}), Player({-5, 0})};
  auto &a = players[0], &d = players[1];
  d.p = {argc > 1 ? atof(argv[1]) : 9., argc > 2 ? atof(argv[2]) : 4.};
  d.marking = true;
  d.angle = (Vec{} - d.p).angle();
  d.phase = argc > 3 ? atof(argv[3]) : .33;
  ofstream log("live.csv");
  log << setprecision(9);
  int last = -200, hits = 0, team = 0;
  Ankle old[4];
  for (int j = 0; j < 4; j++)
    old[j] = players[j / 2].ankle(j % 2, 0);
  // Optional return states computed from the landing in the articulated pass.
  struct Return {
    int frame, side;
    double x, y, yaw;
  };
  vector<Return> returns;
  if (argc > 4) {
    ifstream infile(argv[4]);
    Return r;
    while (infile >> r.frame >> r.side >> r.x >> r.y >> r.yaw)
      returns.push_back(r);
  }
  Contact hit;
  for (int k = 0; k < 34000; k++) {
    double t = k * dt;
    Vec b = pos(&w), u = vel(&w);
    for (auto r : returns)
      if (k == r.frame * 10) {
        auto &p = players[r.side];
        if (p.fall < 0)
          return 3;
        Player next(p.target);
        next.marking = p.marking;
        next.angle = r.yaw;
        next.p = {r.x, r.y};
        next.phase = .245;
        next.rate = 1.25;
        next.strength = 0;
        p = next;
        for (int j = 0; j < 2; j++) {
          int leg = 2 * r.side + j;
          old[leg] = p.ankle(j, t);
          w.apply(leg, transform(old[leg], old[leg]));
          w.api.AddBody(w.foot[leg], EActivation::Activate);
        }
      }
    for (int i = 0; i < 2; i++) {
      auto &p = players[i], &other = players[1 - i];
      if (k % 50 == 0) {
        if (p.fall >= 0)
          continue;
        p.decide(b, u, other);
        p.avoid(other, b);
      }
    }
    double prevA = a.angle, prevD = d.angle;
    for (auto &p : players)
      p.move(b, u, t);
    Vec incoming[2] = {a.v, d.v};
    if (a.fall < 0 && d.fall < 0)
      resolve(a, d, prevA, prevD, hit);
    for (auto &p : players)
      p.blocked *= exp(-dt * 8);
    Boot feet[4];
    Ankle proposal[4];
    for (int j = 0; j < 4; j++) {
      auto x = players[j / 2].ankle(j % 2, t);
      x.p = old[j].p + cap(x.p - old[j].p, dt * 12);
      x.h = old[j].h + clamp(x.h - old[j].h, -dt * 4, dt * 4);
      x.pitch = old[j].pitch + clamp(x.pitch - old[j].pitch, -dt * 22, dt * 22);
      x.yaw = old[j].yaw + clamp(wrap(x.yaw - old[j].yaw), -dt * 19, dt * 19);
      proposal[j] = x;
    }
    Ankle planned[4];
    copy(proposal, proposal + 4, planned);
    for (int pass = 0; pass < 8; pass++) {
      bool active = false;
      for (int i = 0; i < 4; i++)
        for (int j = i + 1; j < 4; j++)
          if (players[i / 2].fall < 0 && players[j / 2].fall < 0)
            active |= avoidBoots(proposal[i], proposal[j]);
      if (!active)
        break;
      for (int j = 0; j < 4; j++)
        proposal[j].p = old[j].p + cap(proposal[j].p - old[j].p, dt * 12);
    }
    for (int j = 0; j < 4; j++) {
      auto x = proposal[j];
      feet[j] = transform(x, old[j]);
      old[j] = x;
      auto &p = players[j / 2];
      if (p.fall < 0) {
        w.apply(j, feet[j]);
        if (x.h < .21 && (a.p - d.p).norm() < 1.15)
          p.blocked += (x.p - planned[j].p).norm() * .25;
      }
    }
    for (int i = 0; i < 2; i++) {
      auto &p = players[i];
      p.balance(p.v - incoming[i], t);
      if (p.fall == t)
        for (int j = 0; j < 2; j++)
          w.api.RemoveBody(w.foot[2 * i + j]);
    }
    w.tick();
    if (w.touch) {
      int who = (w.touch + 1) / 2;
      if (k - last > 100 || team != who) {
        hits++;
        team = who;
        cout << t << " " << team << " " << b.x << " " << b.y << " " << u.x
             << " " << u.y << " " << vel(&w).x << " " << vel(&w).y << " "
             << w.touch << "\n";
      }
      last = k;
    }
    if (k % 10 == 0) {
      auto st = w.read();
      log << t << ',' << st.p.GetX() << ',' << st.p.GetY() << ',' << st.p.GetZ()
          << ',' << st.q.GetW() << ',' << st.q.GetX() << ',' << st.q.GetY()
          << ',' << st.q.GetZ();
      for (int i = 0; i < 2; i++) {
        auto &p = players[i];
        log << ',' << p.p.x << ',' << p.p.y << ',' << p.angle << ',' << p.phase
            << ',' << p.strength << ',' << p.v.norm() << ',' << hits << ','
            << team << ',' << p.dodge << ',' << vel(&w).norm();
        for (int j = 2 * i; j < 2 * i + 2; j++)
          for (double v : feet[j].p)
            log << ',' << v;
      }
      log << ',' << a.bias << ',' << a.pressure << ',' << hit.impulse << ','
          << hit.shoulder;
      for (auto &p : players)
        log << ',' << p.stagger << ',' << p.fall << ',' << p.shock.x << ','
            << p.shock.y << ',' << p.load << ',' << p.blocked << ',' << p.v.x
            << ',' << p.v.y;
      log << '\n';
      hit = {};
    }
  }
  return 0;
}
int main(int argc, char **argv) {
  RegisterDefaultAllocator();
  Factory::sInstance = new Factory();
  RegisterTypes();
  int status = run(argc, argv);
  UnregisterTypes();
  delete Factory::sInstance;
  return status;
}
