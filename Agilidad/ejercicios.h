// Isolated drills. Record actual Jolt poses, including a contact-free control.
struct Receiver {
  double x = 0, vx = 0, kick = -10, cushion = -10;
  double lift = 0;
  int hits = 0;
  void step(double t, double distance, double incoming, bool touched) {
    if (touched && t - cushion > .48 && t - kick > .55) {
      ++hits;
      cushion = t;
      kick = t + .77;
    }
    double target = .04;
    if (incoming > 1 && distance < 1.7 && t - cushion > .48) {
      // Start absorbing the ball with the foot before contact.
      target = .26 - .30 * smooth((.89 - distance) / .68);
    }
    double receive = t - cushion;
    if (receive < .77)
      target = -.04;
    double phase = t - kick;
    if (phase > -.33 && phase < .5) {
      target = (hits ? -.04 : .04) -
               (hits ? .155 : .235) * smooth((phase + .33) / .23) +
               .625 * smooth((phase + .10) / .154) -
               .39 * smooth((phase - .054) / .37);
    }
    // The striking boot rests on the turf between turns. Lift in
    // anticipation of the incoming ball and settle after follow-through.
    double ready =
        max(incoming > 1 ? smooth((2.7 - distance) / 1.3) : 0.,
            smooth((phase + .46) / .24) * (1 - smooth((phase - .18) / .31)));
    if (receive < .77)
      ready = 1;
    lift += clamp(ready - lift, -dt * 5, dt * 6);
    vx += dt * clamp(3900 * (target - x) - 94 * vx, -155., 155.);
    x += dt * vx;
  }
};
static int exercise(bool header, bool control) {
  World w;
  Receiver players[2];
  players[0].kick = .69;
  auto &api = w.api;
  if (header) {
    w.parts[0][8] = w.add(new SphereShape(.106), Vec3(0, 0, 1.69),
                          EMotionType::Kinematic, .58, .27);
  }
  api.SetPosition(w.ball, header ? Vec3(7, 0, 1.10) : Vec3(.46, 0, .11),
                  EActivation::Activate);
  if (header)
    api.SetLinearVelocity(w.ball, Vec3(-7, 0, 5.92));
  ofstream out("ejercicio.csv");
  out << setprecision(9);
  int hit = 0;
  for (int k = 0; k < (header ? 5200 : 13100); ++k) {
    double t = k * dt;
    auto s = w.read();
    if (header) {
      // The head collider follows the same rigid chain as the rendered body.
      double air = t - .68;
      double height = max(0., air * (3.10 - 4.905 * air));
      double crouch = smooth((t - .3) / .18) - smooth((t - .48) / .20);
      double nod = smooth((t - .79) / .23) - smooth((t - 1.02) / .34);
      double land = smooth((t - 1.312) / .14) - smooth((t - 1.452) / .32);
      double lean = -.12 + .42 * nod + .23 * (land + crouch);
      double neck = .2 * nod;
      double x = .04 * nod - .095 * (crouch + land);
      double z = .89 + height - .18 * crouch - .12 * land;
      Vec3 center(x + .56 * sin(lean) + .01 * cos(neck) + .124 * sin(neck),
                  0, z + .56 * cos(lean) - .01 * sin(neck) + .124 * cos(neck));
      if (control)
        center += Vec3(0, 2, 0);
      api.MoveKinematic(w.parts[0][8], center, Quat::sIdentity(), dt);
    } else {
      for (int i = 0; i < 2; ++i) {
        double sign = i ? -1 : 1;
        auto &p = players[i];
        p.step(t, sign * (s.p.GetX() - 6 * i), -sign * s.v.GetX(),
               w.touch == i + 1);
        Vec3 ankle(6 * i + sign * p.x, control ? 2 : 0, .083 + .056 * p.lift);
        Quat q = Quat::sRotation(Vec3::sAxisZ(), i ? JPH_PI : 0);
        auto id = w.foot[i];
        auto center = ankle + q * Vec3(.0525, 0, -.029);
        auto rot = q * Quat::sRotation(Vec3::sAxisZ(), -JPH_PI / 2);
        if (k == 0)
          api.SetPositionAndRotation(id, center, rot, EActivation::Activate);
        api.MoveKinematic(id, center, rot, dt);
      }
    }
    w.bodyHit = -1;
    w.tick();
    if (w.touch)
      hit = w.touch;
    if (w.bodyHit == 8)
      hit = 8;
    if (k % 10 == 9) {
      auto a = w.read();
      auto head = header ? api.GetPosition(w.parts[0][8]) : Vec3::sZero();
      out << t + dt << ',' << a.p.GetX() << ',' << a.p.GetY() << ','
          << a.p.GetZ() << ',' << a.q.GetW() << ',' << a.q.GetX() << ','
          << a.q.GetY() << ',' << a.q.GetZ() << ',' << a.v.GetX() << ','
          << a.v.GetZ() << ',' << hit << ',' << players[0].x << ','
          << players[1].x << ',' << head.GetX() << ',' << head.GetZ() << ','
          << players[0].lift << ',' << players[1].lift << '\n';
      hit = 0;
    }
  }
  return out ? 0 : 1;
}
