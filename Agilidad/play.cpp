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
#include <string>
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
  BodyID parts[2][13];
  int bodyHit = -1;
  int touch = 0;
  bool caught = false;
  float depth = 0;
  void OnContactAdded(const Body &a, const Body &b, const ContactManifold &c,
                      ContactSettings &s) override {
    if (a.GetID() != ball && b.GetID() != ball)
      return;
    auto other = a.GetID() == ball ? b.GetID() : a.GetID();

    for (int i = 0; i < 2; i++)
      for (int j = 0; j < 13; j++)
        if (other == parts[i][j])
          bodyHit = i * 13 + j;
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
struct Capture {
  double cycle[2][100][11];
  bool load(const string &dir) {
    int i = 0;
    for (auto name : {"ritmo.txt", "rapida.txt"}) {
      ifstream input(dir + "/" + name);
      for (auto &row : cycle[i++])
        for (double &v : row)
          if (!(input >> v) || !isfinite(v))
            return false;
    }
    return true;
  }
  double value(double phase, double fast, int col) const {
    double q = (phase - floor(phase)) * 100;
    int j = min(99, int(q));
    auto sample = [&](int i) {
      return cycle[i][j][col] * (1 - (q - j)) +
             cycle[i][(j + 1) % 100][col] * (q - j);
    };
    return (1 - fast) * sample(0) + fast * sample(1);
  }
};
#include "apoyo.h"
#include "impulso.h"
#include "pisada.h"
struct Player {
  Matcher match;
  bool running = false, elastic = false;
  Suspension leg;
  bool linked = false, flowing = false;
  Chain muscles[2];
  bool cautious = false;
  const Capture *capture = nullptr;
  double blend = 0;
  bool bilateral = false;
  int kicking = 1;
  double spacing = 0, widthGoal = 0, pace = 2.95, preview = 1.5, trail = .60;
  bool profile = false, liveArms = false, dribble = false;
  double flex[2]{}, flexRate[2]{}, armForce[2]{};
  double adjust = 0, shuffle = 0;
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
    if ((cautious || match.adaptive) && closing > 0 && dist < 4.1) {
      Vec relative = v - other.v;
      double rate = dot(relative, n);
      double time =
          clamp(dot(r, relative) / max(.1, dot(relative, relative)), 0., .5);
      double miss = (r - relative * time).norm();
      double risk = (1 - smooth((miss - .30) / .30)) * smooth((rate - 2.) / 3.);
      if (match.adaptive) {
        risk = (1 - smooth((miss - .38) / .50)) * smooth((rate - 1.4) / 3.);
      }
      if (risk > 0) {
        double flank = dot(relative, tangent) >= 0 ? 1 : -1;
        if (match.adaptive && dodge && r.x > 0)
          flank = dodge;
        double steer = match.adaptive ? 2.35 : 1.7;
        wish = cap(wish + (tangent * (flank * steer) - n * 1.95) * risk, 6.8);
        closing = dot(wish - other.v, n);
      }
    }
    if (profile && dist < 3.4 && closing > 0 && dot(v, other.v) < 0) {
      // Share the closing-speed correction. Reserve one reaction step
      // before braking and move around the opponent toward the loose ball.
      double radial = max(0., dot(v - other.v, n));
      double safe =
          sqrt(1.4 * 1.4 + 2 * 10. * max(0., dist - .57 - .115 * radial));
      double excess = max(0., radial - safe);
      if (excess > 0) {
        double sign = dot(b - p, tangent) >= 0 ? 1 : -1;
        wish = cap(wish - n * min(3., excess * .85) +
                       tangent * (sign * min(1.3, .45 * excess)),
                   6.9);
      }
    }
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
  // Horizontal rotational degree of freedom of the shoulder girdle.
  // Moments in kg m², contact impulses in N s, angles in radians.
  bool articulated = false;
  static constexpr double inertia = 3.9;
  double twist = 0, spin = 0, brace = 0, flank = 0;
  double chestYaw() const { return angle + twist; }
  void anticipate(const Player &rival) {
    Vec rel = rival.p - p, closing = v - rival.v;
    Vec future = rel - cap(closing * .115, .46);
    double sideDist = rel.x * (-sin(angle)) + rel.y * cos(angle);
    double target = (1 - smooth((future.norm() - .53) / .93));
    brace += dt * (target - brace) * (target > brace ? 16 : 7);
    flank += dt * 12 * (clamp(sideDist / .38, -1., 1.) - flank);
    double neutral = -.22 * flank * brace - .058 * yawSpeed;
    spin += dt * (190 * (neutral - twist) - 21 * spin);
    twist += dt * spin;
    if (abs(twist) > .63) {
      twist = copysign(.63, twist);
      spin = 0;
    }
  }
  bool modern = true, drill = false;
  double braking = 0, cutting = 0, yawSpeed = 0;
  int gate = 0;
  Vec sight{};
  // A route, not a timeline. Anticipate the exit direction at each corner.
  void route() {
    static constexpr Vec marks[] = {{10, -4}, {10, 4}, {21, 4}};
    if (gate < 2 && (marks[gate] - p).norm() < .62)
      ++gate;
    Vec dest = marks[gate], offset = dest - p;
    double dist = offset.norm();
    Vec axis = unit(offset.angle());
    double corner = gate == 2 ? 0 : 2.25;
    double reserve = modern ? .14 * v.norm() : 0;
    double limit = sqrt(corner * corner + 2 * 6.1 * max(0., dist - reserve));
    Vec exitDir = gate == 2 ? axis : unit((marks[gate + 1] - dest).angle());
    double anticipation = gate == 2 ? 0 : 1 - smooth((dist - .55) / 2.3);
    sight = dest + exitDir * (anticipation * 3.5);
    goal = sight;
    wish = axis * min({6.65, limit, dist * 4.6});
    if (modern)
      wish = wish + exitDir * (anticipation * 1.95);
    done = gate == 2 && dist < .15;
    if (done)
      wish = {};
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
  double forces[2]{}, thrust = 0;
  // Running, Table 1, doi:10.1242/jeb.246437. Blend the straight-line
  // measurements out in tight manoeuvres, where the next step must be short.
  double straight() const {
    return smooth((v.norm() - 4.8) / 1.4) * (1 - braking) * (1 - abs(cutting)) *
           (1 - stagger);
  }
  double width() const {
    if (flowing)
      return .161 - .039 * smooth((v.norm() - 2.5) / 4.1) -
             .006 * smooth((v.norm() - 5.8) / 1.15);
    if (elastic)
      return .161 - .039 * smooth((v.norm() - 2.5) / 4.1);
    if (running)
      return .154 - .036 * smooth((v.norm() - 2.45) / 4.15);
    if (modern) {
      double base = clamp(.252 - .0208 * v.norm() + .018 * braking, .119, .265);
      double measured = .17 - .01 * clamp(v.norm() - 5., 0., 2.);
      return base + .66 * straight() * (measured - base);
    }
    return clamp(.255 - .023 * v.norm(), .112, .265);
  }
  // Ground clearance of the actual Jolt capsule, including toe or heel.
  static double sole(Ankle f) {
    return f.h - .029 * cos(f.pitch) - .0525 * sin(f.pitch) -
           .0835 * abs(sin(f.pitch)) - .054;
  }
  bool duel = false;
  double escape = 0;
  static constexpr double radius = 5.6, angleCut = .79, surge = 6.,
                          readTime = .48, cruise = 5.1;
  void changePace(Vec b, Vec u, const Player &other) {
    Vec delta = other.p - b;
    double range = delta.x;
    elapsed += .025;
    if (dodge && (range < -.65 || elapsed > 1.34))
      dodge = 0;
    if (!dodge && elapsed > 1.58 && range > .32 && range < radius &&
        abs(delta.y) < 2.75 && (p - b).norm() < 1.7) {
      dodge = delta.y + readTime * other.v.y > 0 ? -1 : 1;
      elapsed = 0;
    }
    double burst = smooth((elapsed - .055) / .12);
    fake = -dodge * sin(JPH_PI * clip(elapsed / .23));
    double cut = dodge * burst * smooth((range + .2) / .99) *
                 (1 - smooth((abs(delta.y) - 1.55) / 1.15));
    escape += clamp(angleCut * cut - escape, -.19, .19);
    pace = dodge ? 3.25 + (surge - 3.25) * burst : cruise;
    trail = .59;
    carry(b, u);
    // Move into the exit corridor once the ball starts travelling across.
    wish.y += fake * 1.05 + cut * 1.45;
    if (dodge && elapsed > .24)
      wish = cap(wish + unit(escape) * .48, 5.65);
  }
  void beatMarker(Vec b, Vec u, const Player &other) {
    Vec delta = other.p - b;
    double gap = (p - b).norm();
    double lead = delta.x;
    if (lead < -.4 || lead > 7.2)
      dodge = 0;
    if (!dodge && lead > .35 && lead < 4.1 && abs(delta.y) < 2.65 &&
        gap < 1.55) {
      dodge = delta.y + .65 * other.v.y > 0 ? -1 : 1;
      elapsed = 0;
    }
    elapsed += .025;
    fake = -dodge * sin(JPH_PI * clip(elapsed / .22));
    double angleGoal = dodge * (.94 + .20 * smooth((3. - lead) / 2.)) *
                       smooth((elapsed - .02) / .10);
    if (abs(delta.y) > 2.55 || lead < .55)
      angleGoal = 0;
    escape += clamp(angleGoal - escape, -.25, .25);
    pace = dodge ? 5.35 : 4.1;
    carry(b, u);
    wish.y += fake * .78;
    done = b.x > 27;
    if (done)
      wish = {};
  }
  Vec course(Vec b) const {
    if (duel)
      return unit(escape);
    double x = b.x + preview;
    double y = widthGoal * (x < spacing ? smooth(x / spacing)
                                        : cos(JPH_PI * (x / spacing - 1)));
    if (x > spacing * 5)
      y *= 1 - smooth(x / spacing - 5);
    return unit(Vec{preview, y - b.y}.angle());
  }
  void carry(Vec b, Vec u) {
    Vec next = predict(b, u, .2);
    Vec dir = course(next);
    Vec spot = next - dir * trail;
    goal = next + dir * 2.;
    wish = cap((spot - p) * 5., 4.8);
    done = !duel && b.x > spacing * 5 + 1.2;
    if (done)
      wish = {};
  }
  void move(Vec b, Vec u, double t, const Ankle *feet) {
    forces[0] = forces[1] = thrust = load = 0;
    if (fall >= 0) {
      v = v * exp(-dt * 2.6);
      p = p + v * dt;
      return;
    }
    // Alternate support and flight, with a finite rise time for muscle force.
    // Smoothstep loads normalized to unit stride mean for a fixed cadence.
    // Force commands cannot produce traction while both boots are airborne.
    if (profile) {
      // Shorten the next stride before the ball reaches kicking range.
      Vec intercept = predict(b, u, .22) - p - v * .22;
      double nearBall = drill ? 0 : 1 - smooth((intercept.norm() - .55) / 1.25);
      double turn = clip(abs(cutting) * .85 + braking * .75);
      double target = max(turn, nearBall * (1 - smooth((v.norm() - 3.) / 2.)));
      adjust += dt * 13 * (target - adjust);
      shuffle +=
          dt * 9 *
          ((marking ? nearBall : 0.) * (1 - smooth((v.norm() - 1.6) / 2.2)) -
           shuffle);
    }
    double half = width();
    for (int i = 0; i < 2; i++) {
      double r = abs(remainder(phase - i * .5, 1.));
      double pressure = 1 - smooth((r / half - .52) / .48);
      double contact = 1 - smooth(max(0., sole(feet[i])) / .004);
      // End propulsion before an accelerating hip outruns the stance leg.
      // The same unloaded foot is then free to recover into the next stride.
      if (profile)
        pressure *= 1 - smooth(((feet[i].p - p).norm() - .51) / .04);
      forces[i] = pressure * contact / (4 * half * .76);
      load += pressure * contact;
    }
    if (elastic) {
      leg.request = clamp((wish.x - v.x) * .57, -1., 1.);
      if (linked)
        for (int i = 0; i < 2; i++) {
          auto &m = muscles[i];
          m.update(phase - .5 * i, forces[i], leg.lean, v.norm(), i);
          forces[i] *= .981 + .019 * m.quad + .023 * m.calf;
        }
      leg.advance(forces, v.norm(), braking);
    }
    load = min(1., load);
    Vec desired = wish * (1. - .48 * stagger) + cap(error * 4, 1.75);
    Vec command =
        cap((desired - v) * 13., desired.norm() < v.norm() ? 9.3 : 8.2);
    if (elastic)
      command =
          cap((desired - v) * 6.2, desired.norm() < v.norm() ? 6.6 : 5.95);
    accel = accel + cap(command - accel, dt * (elastic ? 49 : 96));
    if (modern) {
      auto f = unit(angle), l = side(angle);
      braking +=
          dt * 11 *
          (clip(-(accel.x * f.x + accel.y * f.y) / 8) * smooth(v.norm() / 2.) -
           braking);
      cutting +=
          dt * 12 *
          (clamp((accel.x * l.x + accel.y * l.y) / 8, -1., 1.) - cutting);
    }
    double normal = forces[0] + forces[1];
    Vec traction = cap(accel, .92 * 9.81) * normal;
    // Outside foot carries more lateral load. Preserve the friction cone.
    if (modern) {
      Vec lateral = side(angle);
      double cross = traction.x * lateral.x + traction.y * lateral.y;
      double outside = cross > 0 ? forces[1] : forces[0];
      double share = normal > 0 ? outside / normal : 0;
      traction = cap(traction + lateral * (cross * .46 * (share - .5)),
                     normal * .92 * 9.81);
    }
    thrust = traction.norm();
    Vec dv = traction * dt;
    v = v + dv;
    p = p + v * dt;
    bias += dt * 12 * (fake - bias);
    pressure += dt * 10 * (protect - pressure);
    double aim = v.norm() > .8 ? v.angle() : (goal - p).angle();
    if (marking && v.norm() < 1.7 && (b - p).norm() > 1.)
      aim = (b - p).angle();
    aim += .22 * bias - .16 * pressure;
    if (modern) {
      if (wish.norm() > 1.)
        aim += .37 * clamp(wrap(wish.angle() - aim), -1.45, 1.45);
      if (profile && !drill) {
        double look =
            clamp(wrap((predict(b, u, .12) - p).angle() - aim), -1.32, 1.32);
        aim += (.14 * adjust + .54 * shuffle) * look;
      }
      if (done)
        aim = angle;
      double target = clamp(wrap(aim - angle) * 10., -5.2, 5.2);
      yawSpeed += clamp((target - yawSpeed) * dt * 17., -dt * 35, dt * 35);
      angle += dt * yawSpeed;
    } else
      angle += clamp(wrap(aim - angle) * dt * 10, -4.7 * dt, 4.7 * dt);
    strength += dt * 9 * (clip(v.norm() / .9 + (done ? 0 : .45)) - strength);
    if (!armed)
      rate +=
          dt * 10 * (1.32 + .103 * min(5., v.norm()) + stagger * .34 - rate);
    if (modern && !armed)
      rate +=
          dt * 10 *
          (.16 * braking + .12 * abs(cutting) + .045 * smooth(v.norm() / 6));
    if (modern && !armed) {
      double measured =
          1.55 + .17 * clip(v.norm() - 5.) + .18 * clip(v.norm() - 6.);
      rate += dt * 10 * straight() * (measured - 1.88);
    }
    if (profile && !armed)
      rate +=
          dt * 10 * adjust * (.285 + .10 * shuffle) * smooth(v.norm() / .95);
    if (running)
      rate += dt * 22 * (1.32 + .086 * v.norm() - rate);
    if (elastic) {
      double targetHz = 1.29 + .080 * v.norm() + .095 * braking;
      rate += dt * 25 * (targetHz - rate);
    }
    if (linked)
      rate += dt * 11 *
              (.04 * (muscles[0].calf + muscles[1].calf) - .012 +
               .019 * cos(2 * JPH_PI * phase));
    phase += dt * rate;
    if (drill)
      return;
    if (bilateral) {
      // Strike on the swing opposite the weight-bearing leg.
      if (armed && t > touchTime + .104)
        armed = false;
      int beat = int(phase * 2 + .5);
      double time = (.5 * beat - phase) / rate;
      if (!armed && beat > lastCycle && time > 0 && time < .116) {
        lastCycle = beat;
        int leg = 1 - beat % 2;
        Vec future = predict(b, u, time);
        Vec incoming = cap(u, max(0., u.norm() - time * 2.1));
        Vec aim = dribble ? course(future) : unit((goal - future).angle());
        Vec change =
            aim * (dribble ? pace : min(5.1, 2.6 + v.norm() * .7)) - incoming;
        double normal = change.angle();
        double toe = angle + clamp(wrap(normal - angle) * .54, -.82, .82);
        Vec at = future - unit(normal) * .164 - unit(toe) * .136;
        Vec hip = p + v * time + side(angle) * (leg ? -.095 : .095);
        if (!done && (at - hip).norm() < .47 && change.norm() > .38 &&
            abs(wrap(normal - toe)) < 1.4) {
          armed = true;
          kicking = leg;
          touchTime = t + time;
          bootAt = at;
          bootV = incoming + change * .74;
          bootAngle = toe;
        }
      }
      return;
    }
    int cycle = int(phase + .25);
    double until = (cycle - phase) / rate;
    if (cycle > lastCycle && until < .13) {
      lastCycle = cycle;
      Vec future = predict(b, u, until);
      Vec to = goal - future;
      double dist = to.norm();
      double speed = min({5.65, 2.44 + v.norm() * .96, sqrt(4.25 * dist)});
      if (dribble)
        speed = min(speed, 3.85);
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
  double plantedYaw[2]{};
  bool down[2] = {};
  bool hadContact[2]{};
  Ankle runFoot(int i) {
    double a = remainder(phase - .5 * i, 1.), half = width();
    double speed = v.norm(), sprint = smooth((speed - 2.45) / 4.15);
    double stride = speed / rate, effort = smooth(speed / 2.7);
    Vec forward = unit(angle), flank = side(angle) * (i ? -1. : 1.);
    double flow = flowing ? smooth((speed - 3.25) / 3.05) : 0.;
    double anticipation = elastic ? -.036 * leg.lean : 0;
    anticipation -= .027 * flow;
    Vec neutral =
        p + flank * (.102 - .044 * effort + (elastic ? .016 * braking : 0)) +
        forward * anticipation;
    double pitch, lift = 0;
    Vec pos;
    if (abs(a) <= half) {
      if (!down[i])
        plant[i] =
            neutral + forward * (-stride * a - (.015 + .049 * sprint) * effort);
      down[i] = hadContact[i] = true;
      pitch = effort * (.72 + .31 * sprint) * smooth((a / half - .23) / .77);
      if (flow > 0)
        pitch += flow * (1.03 * smooth((a / half - .335) / .665) - pitch);
      pos = plant[i] + forward * (.136 * (1 - cos(pitch)) + .029 * sin(pitch));
    } else {
      down[i] = false;
      double u = ((a < 0 ? a + 1 : a) - half) / (1 - 2 * half);
      Arc arc = flightCurve(u, stride, effort, sprint, half);
      if (elastic) {
        // Keep ankle speed continuous when the toe leaves a planted footprint.
        Vec start = plant[i] +
                    forward * (.136 * (1 - cos((.72 + .31 * sprint) * effort)) +
                               .029 * sin((.72 + .31 * sprint) * effort));
        double join = smooth(u / .095);
        // Recover the heel sooner to avoid snapping into deep flexion.
        arc.x +=
            .073 * sprint * smooth(u / .13) * (1 - smooth((u - .13) / .22));
        // Delay early heel lift and ease into peak recovery at speed.
        double rise = smooth(u / .23) * (1 - smooth((u - .32) / .36));
        arc.lift *= 1 - (.29 + .13 * sprint) * rise;
        arc.pitch -= (.13 + .12 * sprint) * rise;
        if (linked) {
          const auto &m = muscles[i];
          double envelope = smooth(u / .15) * (1 - smooth((u - .68) / .32));
          double sideBias = i == 0 ? -1. : 1.;
          // Spread terminal swing over the final third of flight.
          double gather =
              smooth((u - .60) / .25) * (1 - smooth((u - .85) / .15));
          arc.lift -=
              sprint * (.047 * gather + .048 * smooth((u - .28) / .20) *
                                            (1 - smooth((u - .48) / .26)));
          arc.x -= sprint * .038 * gather;
          arc.lift *= 1 - .16 * (1 - sprint) * rise;
          arc.lift += .015 * (1 - sprint) * effort * smooth((u - .53) / .19) *
                      (1 - smooth((u - .72) / .17));
          // Carry heel recovery into the thigh drive. The hamstrings slow
          // extension before the plant. All offsets vanish at both contacts.
          arc.x += envelope * (.026 * sprint * m.flexor -
                               .048 * sprint * m.ham + .007 * sideBias);
          arc.lift +=
              envelope *
              (.004 * m.calf - .042 * sprint * m.flexor + .005 * sideBias) *
              effort;
          arc.lift = max(0., arc.lift);
          arc.pitch +=
              envelope * (.078 * m.calf - .11 * m.flexor + .12 * m.ham);
        }
        if (hadContact[i]) {
          Vec ideal = neutral + forward * arc.x;
          Vec diff = start - ideal;
          arc.x += (1 - join) * (diff.x * forward.x + diff.y * forward.y);
        }
      }
      if (flow > 0 && hadContact[i]) {
        double toe = (.72 + .31 * sprint) * (1 - flow) + 1.03 * flow;
        Vec diff = plant[i] - neutral;
        double travel = stride * (1 - 2 * half);
        double rear = diff.x * forward.x + diff.y * forward.y + travel * u +
                      .136 * (1 - cos(toe)) + .029 * sin(toe);
        double front = stride * half - (.015 + .049 * sprint);
        Arc next = recover(u, travel, rear, front, toe, muscles[i], i);
        arc.x += flow * (next.x - arc.x);
        arc.pitch += flow * (next.pitch - arc.pitch);
        arc.lift += flow * (next.lift * (.68 + .32 * flow) - arc.lift);
      }
      double active = .15 + .85 * effort;
      double blend = smooth(u / .17) * (1 - smooth((u - .78) / .22));
      pitch = arc.pitch * (effort + (.15 * (1 - effort) * blend));
      lift = arc.lift * active;
      pos = neutral + forward * (arc.x * (1 - (1 - active) * blend)) +
            flank * (.034 * blend * active);
    }
    Ankle foot{pos, 0, angle, pitch};
    foot.h = lift - sole(foot);
    return foot;
  }
  Ankle ankle(int i, double t) {
    if (running)
      return runFoot(i);
    double s = i ? -1 : 1;
    double a = remainder(phase - (i ? .5 : 0), 1.);
    double r = abs(a), speed = v.norm();
    // Normalized swing time from toe-off to contralateral support and landing.
    double half = width(), fast = smooth(speed / 6.);
    double u = clip(((a < 0 ? a + 1 : a) - half) / (1 - 2 * half));
    double recovery = smooth(u / .28) * (1 - smooth((u - .28) / .37));
    double drive = smooth((u - .28) / .38) * (1 - smooth((u - .66) / .34));
    double flight = smooth(u / .23) * (1 - smooth((u - .68) / .32));
    double tilt = strength * ((.52 + .63 * fast) * recovery - .105 * drive);
    double z = .083 +
               strength * ((.10 + .33 * fast) * recovery +
                           (.054 + .12 * fast) * drive + .045 * flight) +
               .088 * stagger * flight;
    if (modern) {
      // Smooth toe-off, heel fold, thigh drive, then retract before landing.
      double fold = sin(JPH_PI * pow(u, .70));
      double late = smooth((u - .49) / .37);
      double clearance = pow(max(0., fold), 1.6) * (1 - .65 * late);
      z = .083 + strength * (.11 + .306 * fast) * clearance +
          .08 * flight * stagger;
      z += .092 * fast * drive * (1 - smooth((u - .79) / .21));
      tilt = strength * ((.57 + .64 * fast) * clearance - .14 * drive);
    }
    double yaw = angle;
    Vec lateral = side(angle) * ((.133 - .027 * fast + .05 * stagger) * s);
    if (modern) {
      double outside = clip(-s * cutting);
      lateral = side(angle) * s *
                (.128 - .047 * fast + .042 * braking + .13 * outside +
                 .061 * stagger);
      recovery = 1 - smooth((u - .22) / .4);
      drive = smooth((u - .37) / .43) * (1 - .33 * smooth((u - .7) / .28));
    }
    if (profile)
      lateral =
          lateral +
          side(angle) * (s * (.036 * adjust + .036 * shuffle + .023 * brace));
    Vec base = p + lateral +
               unit(angle) * ((.11 + .33 * fast) * (drive - recovery)) +
               cap(error, .17) * flight;
    // Commit the landing in world space, including orientation. A short
    // forefoot pivot raises the heel before releasing the previous footprint.
    if (r < half + .14) {
      if (!down[i]) {
        double lead = clamp(-a / rate, 0., .20);
        plant[i] = p + lateral - v * (a / rate) + cap(error, .11) +
                   cap(accel * (.35 * lead * lead), .055);
        if (modern) {
          // Step out to catch the COM. A disturbed player widens the next step.
          plant[i] = plant[i] +
                     unit(angle) *
                         (.06 * braking - .061 * max(0., 1. - braking) * fast) +
                     cap(error, .09) * .64 - side(angle) * (.037 * cutting);
        }
        if (profile) {
          // Plant toward the projected support at midstance, not along
          // the trunk axis. Leave space for the ball-side leg.
          Vec correction = cap((wish - v) * .042, .085);
          plant[i] = plant[i] + correction * adjust;
        }
        plantedYaw[i] =
            angle +
            (modern ? clamp(yawSpeed * .105 + .09 * cutting, -.44, .44) : 0.);
        if (profile)
          plantedYaw[i] += adjust * (.105 * s + .15 * cutting);
      }
      down[i] = true;
      double stay = 1 - smooth((r - half) / .14);
      if (modern && a < 0)
        stay = 1 - smooth((r - half - .025) / .115);
      if (modern && a > 0)
        stay = 1 - smooth((r - half) / .10);
      double toe =
          (.10 + (modern ? .49 : .23) * fast) * strength *
          smooth((a / half - (modern ? .46 : .58)) / (modern ? .66 : .48));
      tilt += toe * stay;
      Vec anchor = plant[i] + unit(plantedYaw[i]) *
                                  (.136 * (1 - cos(toe)) + .029 * sin(toe));
      base = base + (anchor - base) * stay;
      yaw += wrap(plantedYaw[i] - yaw) * stay;
    } else
      down[i] = false;
    if (modern && down[i] && a < -half - .027 && error.norm() > .12) {
      Vec catchStep = cap(error, .20);
      plant[i] =
          plant[i] +
          cap((p + lateral - v * (a / rate) + catchStep) - plant[i], dt * 1.6);
    }
    if (articulated) {
      // Start folding before toe-off. Lengthen the swing transition in
      // both directions to keep knee velocity finite near full extension.
      double roll =
          smooth((a / half - .30) / .85) * (1 - smooth((a - half) / .28));
      double terminal = smooth((u - .50) / .24) * (1 - smooth((u - .74) / .26));
      double early = smooth(u / .39) * (1 - smooth((u - .40) / .55));
      double arc = .083 +
                   strength * ((.095 + .25 * fast) * early +
                               (.025 + .073 * fast) * terminal) +
                   .045 * stagger * flight;
      double lift = roll * strength * (.038 + .062 * fast);
      if (profile) {
        arc = .083 + (arc - .083) * (1 - .46 * adjust);
        lift *= 1 - .38 * adjust;
      }
      z = arc + lift * (1 - early);
      tilt = strength * (.76 * roll + (.65 + .42 * fast) * early * (1 - roll) -
                         .14 * terminal);
      if (a > 0 && a < half + .09 && down[i]) {
        Vec pivot = plant[i] + unit(plantedYaw[i]) *
                                   (.136 * (1 - cos(tilt)) + .029 * sin(tilt));
        base = base + (pivot - base) * (1 - smooth((a - half) / .077));
      }
    }
    // The reference can steer a freely swinging foot. Let the controller
    // own the planted pose and let the strike override any running target.
    if (capture && blend > 0) {
      double fastMix = smooth((speed - 4.25) / 2.45);
      double w = blend * smooth((r - half) / .145);
      double x = capture->value(a, fastMix, 0);
      double h = capture->value(a, fastMix, 1);
      Vec f = unit(angle);
      double along = (base.x - p.x) * f.x + (base.y - p.y) * f.y;
      base = base + f * (w * (.85 * x - along));
      z += w * (clamp(.915 + h, .098, .62) - z);
    }
    if (match.bank) {
      // Preserve toe pivot, stance and strike. Adapt the free swing only.
      double weight = .52 * smooth((r - half - .018) / .15) *
                      smooth(speed / 2.4) * (1 - .72 * adjust);
      auto &pose = match.pose.x;
      Vec f = unit(angle), rel = base - p;
      base = base +
             f * (weight * (.88 * pose[2 + 4 * i] - rel.x * f.x - rel.y * f.y));
      z += weight * (clamp(.89 + pose[3 + 4 * i], .095, .56) - z);
    }
    if (profile && down[i] && r <= half) {
      // Roll about the toe even when the torso turns above the loaded foot.
      base = plant[i] +
             unit(plantedYaw[i]) * (.136 * (1 - cos(tilt)) + .029 * sin(tilt));
      yaw = plantedYaw[i];
    }
    if (i == kicking && armed) {
      double tau = t - touchTime;
      double w = 1 - smooth((abs(tau) - .018) / .11);
      Vec strike = bootAt + bootV * tau;
      base = base + (strike - base) * w;
      z += (.139 - z) * w;
      yaw += wrap(bootAngle - yaw) * w;
      tilt *= 1 - w;
    }
    Vec rel = base - p - side(angle) * (.095 * s);
    base = p + side(angle) * (.095 * s) + cap(rel, .49);
    return {base,
            max(z, .054 + .029 * cos(tilt) + .0525 * sin(tilt) +
                       .0835 * abs(sin(tilt))),
            yaw, tilt};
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
// A yielding upper arm against the rival chest. A bounded spring and
// damper share the impulse with both centres of mass and shoulder girdles.
void guardContact(Player &p, Player &r) {
  for (int j = 0; j < 2; j++) {
    double s = j ? -1 : 1, &q = p.flex[j], &v = p.flexRate[j];
    Vec arm = side(p.chestYaw()) * (s * (.243 - q)) + unit(p.chestYaw()) * .115;
    Vec gap = p.p + arm - r.p;
    Vec n = unit(gap.angle());
    double depth = .277 - gap.norm();
    double approach = dot(r.v - p.v, n) - p.spin * dot(Vec{-arm.y, arm.x}, n);
    double force =
        depth > 0 ? clamp(3900 * depth + 62 * approach, 0., 320.) : 0.;
    p.armForce[j] = force;
    v += dt * (force - 2100 * q - 105 * v) / 3.4;
    q = clamp(q + dt * v, 0., .067);
    if (q == 0 || q == .067)
      v = 0;
    Vec impulse = n * (force * dt);
    p.v = p.v + impulse * (1. / 76);
    r.v = r.v - impulse * (1. / 76);
    p.spin += (arm.x * impulse.y - arm.y * impulse.x) / Player::inertia;
  }
}
void resolve(Player &a, Player &d, double prevA, double prevD, Contact &hit) {
  if (a.liveArms) {
    guardContact(a, d);
    guardContact(d, a);
  }
  if ((d.p - a.p).norm() > .78)
    return;
  for (int i : {0, 1, -1})
    for (int j : {0, 1, -1}) {
      Vec x = offset(a.chestYaw(), i), y = offset(d.chestYaw(), j);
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
      if (a.articulated) {
        auto moment = [](Vec r, Vec f) { return r.x * f.y - r.y * f.x; };
        double armA = moment(x, n), armD = moment(y, n);
        // The inverse effective mass includes both lever arms.
        normal *= 2 / (2 + 76 * (armA * armA + armD * armD) / Player::inertia);
        friction = clamp(friction, -.32 * normal, .32 * normal);
        change = n * normal + tangent * friction;
        a.spin -= 76 * moment(x, change) / Player::inertia;
        d.spin += 76 * moment(y, change) / Player::inertia;
      }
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
bool avoidBoots(Ankle &a, Ankle &b, double loadA, double loadB) {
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
  // Ground reaction resists lateral displacement of the supporting boot.
  if (loadA + loadB > 0)
    w = w * (1 + 90 * loadB) /
        (w * (1 + 90 * loadB) + (1 - w) * (1 + 90 * loadA));
  a.p = a.p + shift * w;
  b.p = b.p - shift * (1 - w);
  return true;
}
#include "ejercicios.h"
int run(int argc, char **argv) {
  if (argc > 1 &&
      (string(argv[1]) == "--pases" || string(argv[1]) == "--cabeza"))
    return exercise(string(argv[1]) == "--cabeza",
                    argc > 2 && string(argv[2]) == "sin-contacto");
  Capture reference;
  vector<Stride> bank;
  bool cautious = argc > 3 && string(argv[1]) == "--anticipa";
  bool flowing = argc > 3 && string(argv[1]) == "--apoyo";
  bool linked = flowing || (argc > 3 && string(argv[1]) == "--enlace");
  bool elastic = linked || (argc > 3 && string(argv[1]) == "--impulso");
  bool running = elastic || (argc > 3 && string(argv[1]) == "--zancada");
  bool adaptive = running || (argc > 3 && string(argv[1]) == "--cadencia");
  bool matching =
      adaptive || cautious || (argc > 3 && string(argv[1]) == "--pisada");
  if (matching) {
    ifstream input(argv[2]);
    Stride row;
    while (input >> row.x[0]) {
      for (int i = 1; i < 25; i++)
        if (!(input >> row.x[i]))
          return 6;
      bank.push_back(row);
    }
    if (bank.empty() || bank.size() % 100)
      return 6;
    --argc;
    ++argv;
  }
  bool both = matching || argc > 1 && string(argv[1]) == "--ambos";
  bool cancha = both || argc > 1 && string(argv[1]) == "--cancha";
  bool profile = cancha || argc > 1 && string(argv[1]) == "--perfil";
  bool captured = profile || argc > 1 && string(argv[1]) == "--capture";
  if (captured) {
    if (argc < 4 || !reference.load(argv[2]))
      return 6;
    argc -= 2;
    argv += 2;
  }
  bool contactMode = !captured && argc > 1 && string(argv[1]) == "--contact";
  if (contactMode) {
    --argc;
    ++argv;
  }
  World w;
  Player players[] = {Player({30, 0}), Player({-5, 0})};
  auto &a = players[0], &d = players[1];
  if (matching)
    a.match.bank = d.match.bank = &bank;
  a.match.adaptive = d.match.adaptive = adaptive;
  a.cautious = d.cautious = cautious;
  a.profile = d.profile = profile;
  a.liveArms = d.liveArms = cancha;
  contactMode |= captured;
  a.articulated = d.articulated = contactMode;
  if (captured)
    a.capture = d.capture = &reference;
  bool shot = cancha && string(argv[1]) == "libre",
       receive = both && string(argv[1]) == "recibe",
       cones = receive || (cancha && string(argv[1]) == "conos");
  if ((shot || cones) && argc < 4)
    return 6;
  double direction = shot ? atof(argv[2]) : 0,
         footHeight = shot ? atof(argv[3]) : .10;
  bool leftShot = both && shot && direction < 0;
  bool noContact =
      both && shot && argc > 4 && string(argv[4]) == "sin-contacto";
  double legSign = leftShot ? -1. : 1.;
  double strikeTime = 100;
  bool lane = argc > 1 && string(argv[1]) == "lane";
  if (running && !lane)
    return 6;
  a.running = running;
  a.elastic = elastic;
  a.linked = linked;
  a.flowing = flowing;
  double peak =
      linked && argc > 3 ? clamp(atof(argv[3]) / 3.6, 4.2, 6.95) : 6.65;
  bool series = running && argc > 2 && string(argv[2]) == "serie";
  bool jog = lane && argc > 2 && string(argv[2]) == "trote";
  d.p = {argc > 1 ? atof(argv[1]) : 9., argc > 2 ? atof(argv[2]) : 4.};
  d.marking = true;
  d.angle = (Vec{} - d.p).angle();
  d.phase = argc > 3 ? atof(argv[3]) : .33;
  bool drill =
      argc > 1 && (lane || string(argv[1]) == "route" ||
                   string(argv[1]) == "old" || string(argv[1]) == "steady");
  if (drill) {
    a.drill = d.drill = true;
    a.modern = string(argv[1]) != "old";
    a.p = {-1.23, -4};
    d.p = {-15, 12};
    d.done = true;
  }
  if (both && !drill && !shot && !cones)
    a.bilateral = d.bilateral = true;
  if (shot || cones) {
    a.dribble = cones;
    if (receive) {
      w.api.SetPosition(w.ball, Vec3(3, .52, .11), EActivation::Activate);
      w.api.SetLinearVelocity(w.ball, Vec3(-5, -.75, 0));
    }
    if (both && cones) {
      a.bilateral = true;
      a.spacing = atof(argv[2]);
      a.widthGoal = atof(argv[3]);
      if (a.spacing < 1)
        return 6;
    }
    d.p = {-15, 12};
    d.done = d.drill = true;
    if (shot) {
      a.p = {18., legSign * .15};
      a.phase = leftShot ? .525 : .025;
      a.drill = true;
      w.api.SetPosition(w.ball, Vec3(22, 0, .11), EActivation::Activate);
    }
  }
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
  if (argc > 4 && !cones && !noContact) {
    ifstream infile(argv[4]);
    Return r;
    while (infile >> r.frame >> r.side >> r.x >> r.y >> r.yaw)
      returns.push_back(r);
  }
  // MuJoCo capsule centers and orientations at 200 Hz. Jolt sweeps each
  // kinematic body between adjacent samples for ten physics substeps.
  struct Segment {
    float half, radius;
    Vec3 pos;
    Quat q;
  };
  vector<Segment> track[2];
  int first[2] = {-1, -1};
  if (argc > 5 && !cones) {
    ifstream f(argv[5]);
    if (!f)
      return 4;
    int frame, i;
    while (f >> frame >> i) {
      if (i < 0 || i > 1)
        return 4;
      if (first[i] < 0)
        first[i] = frame;
      if (frame != first[i] + int(track[i].size() / 13))
        return 4;
      for (int j = 0; j < 13; j++) {
        float h, r, x, y, z, qx, qy, qz, qw;
        if (!(f >> h >> r >> x >> y >> z >> qx >> qy >> qz >> qw))
          return 4;
        track[i].push_back(
            {h, r, Vec3(x, y, z), Quat(qx, qy, qz, qw).Normalized()});
      }
    }
  }
  ofstream impacts("impact.log");
  Contact hit;
  Vec seenBall[8]{}, seenVelocity[8]{};
  for (int k = 0; k < (shot    ? 5400
                       : cones ? 32000
                       : drill ? 16000
                               : 12500);
       k++) {
    double t = k * dt;
    Vec b = pos(&w), u = vel(&w);
    if (matching && k % 50 == 0) {
      seenBall[k / 50 % 8] = b;
      seenVelocity[k / 50 % 8] = u;
    }
    for (auto r : returns)
      if (k == r.frame * 10) {
        auto &p = players[r.side];
        if (p.fall < 0)
          return 3;
        Player next(p.target);
        next.capture = p.capture;
        next.articulated = p.articulated;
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
        if (shot) {
          if (!i) {
            p.goal = {42, 0};
            p.wish = {min(4.3, max(0., (23.15 - p.p.x) * 3)), 0};
            p.done = p.p.x > 23.05;
          }
          continue;
        }
        if (cones) {
          if (!i) {
            double spacing = atof(argv[2]), width = atof(argv[3]);
            if (p.gate < 5 && b.x > spacing * (1 + p.gate) - .76)
              ++p.gate;
            if (both) {
              p.carry(b, u);
              continue;
            }
            p.target = {spacing * (1 + p.gate),
                        p.gate == 5 ? 0. : width * (p.gate % 2 ? -1 : 1)};
            p.decide(b, u, other);
            if (p.gate < 5) {
              p.done = false;
              Vec f = unit((p.target - b).angle());
              p.goal = p.target + f * .68;
              Vec desired =
                  predict(b, u, .19) - f * .58 + side(f.angle()) * .13;
              p.wish = cap((desired - p.p) * 5., 4.7);
            }
          }
          continue;
        }
        if (drill) {
          if (i == 0 && lane) {
            p.sight = p.goal = {36, -4};
            if (flowing && argc > 2 && string(argv[2]) == "postes")
              p.wish = {4.42, 0};
            else if (flowing && argc > 2 && string(argv[2]) == "vuelta")
              p.wish = {6.7 * (1 - smooth((t - 2.48) / 1.21) +
                               smooth((t - 4.55) / 1.26)),
                        0};
            else if (series) {
              // Only speed requests. No imposed trajectory or pose.
              double pace = 3.05 + (peak - 3.05) * smooth((t - 2.05) / .68) -
                            (peak - 2.80) * smooth((t - 4.12) / .73) +
                            2.7 * smooth((t - 5.53) / .60) -
                            4.9 * smooth((t - 6.69) / .85);
              p.wish = {pace, 0};
            } else if (jog)
              p.wish = {3.1, 0};
            else if (adaptive) {
              double distance = 15 - p.p.x;
              double pace =
                  p.gate ? min(6.8, sqrt(1. + 10. * max(0., 30. - p.p.x)))
                         : min(6.6, sqrt(.25 + 10. * max(0., distance - 1.)));
              if (distance < .55 && p.v.norm() < 1.35)
                p.gate = 1;
              p.wish = {pace, 0};
            } else
              p.wish = cancha ? Vec{3.35 + 3.55 * smooth((p.p.x - 6.) / 5.), 0}
                              : Vec{4. + 2.65 * smooth((p.p.x - 7.) / 5.), 0};
          } else if (i == 0)
            p.route();
          continue;
        }
        if (matching && !i) {
          p.duel = p.dribble = true;
          if (adaptive)
            p.changePace(b, u, other);
          else
            p.beatMarker(b, u, other);
        } else if (matching) {
          // Delayed perception for pursuit. Proprioception and contact remain
          // live.
          int past = max(0, k / 50 - 7) % 8;
          p.decide(seenBall[past], seenVelocity[past], other);
        } else
          p.decide(b, u, other);
        p.avoid(other, b);
      }
    }
    double prevA = a.chestYaw(), prevD = d.chestYaw();
    if (a.articulated) {
      a.anticipate(d);
      d.anticipate(a);
    }
    for (int i = 0; i < 2; i++)
      players[i].move(b, u, t, old + 2 * i);
    if (captured)
      for (auto &p : players) {
        // For set pieces release the approach stride relative to the kick spot.
        Vec referencePoint = both && shot ? Vec{22, 0} : b;
        double clearance =
            drill ? 1. : smooth(((p.p - referencePoint).norm() - .55) / 1.2);
        double goal = smooth((p.v.norm() - 1.1) / 2.6) * (1 - .81 * p.braking) *
                      (1 - .68 * abs(p.cutting)) * (1 - p.stagger) *
                      (1 - p.brace) * clearance;
        p.blend += (goal - p.blend) * dt * 18;
      }
    if (matching)
      for (int j = 0; j < 2; j++) {
        auto &pl = players[j];
        pl.match.step(pl.p, pl.v, pl.wish, pl.angle, pl.phase, pl.yawSpeed,
                      old + 2 * j);
      }
    Vec incoming[2] = {a.v, d.v};
    // Reproducible lateral impulse, equivalent to 72 N s on an 80 kg runner.
    if (!lane && drill && k == 2500 && string(argv[1]) != "steady")
      a.v.y += .90;
    if (a.fall < 0 && d.fall < 0)
      resolve(a, d, prevA, prevD, hit);
    for (auto &p : players)
      p.blocked *= exp(-dt * 8);
    if (shot && strikeTime > 90 && a.p.x > 21.19)
      strikeTime = t + .135;
    Boot feet[4];
    Ankle proposal[4];
    for (int j = 0; j < 4; j++) {
      auto x = players[j / 2].ankle(j % 2, t);
      double tau = t - strikeTime;
      bool swing = shot && j == (leftShot ? 0 : 1) && tau > -.14 && tau < .29;
      if (swing) {
        // Accelerate the instep through the ball, then follow through.
        double mix =
            smooth((tau + .135) / .094) * (1 - smooth((tau - .082) / .19));
        Vec aim = unit(direction);
        Vec target =
            Vec{22, 0} + aim * (-.295 + 4.1 * tau + .36 * tanh(42 * tau));
        x.p = x.p + cap(target - a.p + Vec{0, .10 * legSign}, .53) * mix +
              (a.p - Vec{0, .10 * legSign} - x.p) * mix;
        x.h += (footHeight + .29 * smooth((-tau - .006) / .096) +
                .4 * smooth(tau / .11) - x.h) *
               mix;
        x.yaw += mix * wrap(direction - x.yaw);
        x.pitch *= 1 - mix;
      }
      if ((cones && both && j < 2) || (matching && a.duel)) {
        double gap = (old[j].p - b).norm();
        // Cushion the approach to keep the swinging foot from punting a close
        // ball.
        double closing = (matching && a.duel ? 3.65 : 2.68) +
                         smooth((gap - .33) / .33) * 9.8;
        x.p = old[j].p + cap(x.p - old[j].p, dt * closing);
      }
      x.p = old[j].p +
            cap(x.p - old[j].p, dt * (swing || (running && j < 2) ? 21 : 12));
      if (adaptive && !running && !swing) {
        auto &runner = players[j / 2];
        double free = smooth((b - runner.p).norm() - .6);
        double limit = 8.6 - 1.65 * free;
        x.p = old[j].p + cap(x.p - old[j].p, dt * limit);
      }
      double vz = running ? 7 : 4;
      x.h = old[j].h + clamp(x.h - old[j].h, -dt * vz, dt * vz);
      x.pitch = old[j].pitch + clamp(x.pitch - old[j].pitch, -dt * 22, dt * 22);
      x.yaw = old[j].yaw + clamp(wrap(x.yaw - old[j].yaw), -dt * 19, dt * 19);
      x.h -= min(0., Player::sole(x));
      if (profile && !swing) {
        // Limit relative motion of the loaded sole. Transfer out of the
        // old support smoothly as the normal reaction dies away.
        double grip = smooth(players[j / 2].forces[j % 2] / .22);
        auto toe = [](Ankle a) {
          return unit(a.yaw) * (.136 * cos(a.pitch) - .029 * sin(a.pitch));
        };
        Vec pinned = old[j].p + toe(old[j]) - toe(x);
        double slack = max(0., (pinned - players[j / 2].p).norm() - .55);
        x.p = x.p +
              cap(pinned - x.p, dt * 12) * (grip * (1 - smooth(slack / .075)));
      }
      proposal[j] = x;
    }
    Ankle planned[4];
    copy(proposal, proposal + 4, planned);
    for (int pass = 0; pass < 8; pass++) {
      bool active = false;
      for (int i = 0; i < 4; i++)
        for (int j = i + 1; j < 4; j++)
          if (players[i / 2].fall < 0 && players[j / 2].fall < 0)
            active |= avoidBoots(proposal[i], proposal[j],
                                 profile ? players[i / 2].forces[i % 2] : 0,
                                 profile ? players[j / 2].forces[j % 2] : 0);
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
        if (!(noContact && j < 2))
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
    if (k % 10 == 0)
      for (int i = 0; i < 2; i++) {
        int n = (k / 10 - first[i]) * 13;
        if (n < 0 || n >= int(track[i].size()))
          continue;
        for (int j = 0; j < 13; j++) {
          auto &id = w.parts[i][j];
          if (n + 13 == int(track[i].size())) {
            if (!id.IsInvalid()) {
              w.api.RemoveBody(id);
              w.api.DestroyBody(id);
              id = BodyID();
            }
            continue;
          }
          if (players[i].fall < 0 && (j == 3 || j == 6))
            continue;
          auto &f = track[i][n + j], &next = track[i][n + j + 13];
          if (id.IsInvalid())
            id = w.add(new CapsuleShape(f.half, f.radius), f.pos,
                       EMotionType::Kinematic, .32, .31, f.q);
          w.api.MoveKinematic(id, next.pos, next.q, 10 * dt);
        }
      }
    w.bodyHit = -1;
    w.tick();
    if (w.bodyHit >= 0)
      impacts << t << " " << 1 + w.bodyHit / 13 << " " << w.bodyHit % 13 << " "
              << u.x << " " << u.y << " " << vel(&w).x << " " << vel(&w).y
              << "\n";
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
      for (auto &p : players)
        log << ',' << p.forces[0] << ',' << p.forces[1] << ',' << p.thrust;
      log << ',' << a.braking << ',' << a.cutting << ',' << a.gate << ','
          << a.sight.x << ',' << a.sight.y;
      if (contactMode)
        for (auto &p : players)
          log << ',' << p.twist << ',' << p.spin << ',' << p.brace << ','
              << p.flank;
      if (captured)
        log << ',' << a.blend << ',' << d.blend;
      if (profile)
        log << ',' << a.adjust << ',' << d.adjust << ',' << d.shuffle;
      if (cancha)
        for (auto &p : players)
          for (int j = 0; j < 2; j++)
            log << ',' << p.flex[j] << ',' << p.armForce[j];
      if (matching)
        for (auto &pl : players) {
          log << ',' << pl.match.index / 100;
          for (double x : pl.match.pose.x)
            log << ',' << x;
        }
      if (elastic)
        log << ',' << a.leg.z << ',' << a.leg.vz << ',' << a.leg.shift << ','
            << a.leg.lean << ',' << a.leg.extension << ',' << a.leg.stored
            << ',' << a.wish.x << ',' << a.leg.supportTime;
      if (linked)
        for (const auto &m : a.muscles)
          log << ',' << m.quad << ',' << m.glute << ',' << m.calf << ','
              << m.flexor << ',' << m.ham;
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
