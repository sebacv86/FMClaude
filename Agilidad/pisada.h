// One row per phase sample: speed, yaw rate, two legs, torso, four arm axes.
struct Stride {
  double x[25];
};
struct Matcher {
  const vector<Stride> *bank = nullptr;
  bool adaptive = false;
  Stride pose{};
  int index = -1, offset = 0, cooldown = 0;
  void step(Vec p, Vec v, Vec wish, double angle, double phase, double yawSpeed,
            const Ankle *feet) {
    if (!bank)
      return;
    int phaseId = int(100 * phase + .5) % 100;
    Vec f = unit(angle);
    if (--cooldown <= 0) {
      cooldown = 100;
      double best = 1e9;
      double turn = clamp(
          .55 * yawSpeed +
              .45 * (wish.norm() > .6 ? wrap(wish.angle() - angle) * 3 : 0.),
          -2., 2.);
      int chosen = 0, shift = 0;
      for (int start = 0; start < (int)bank->size(); start += 100) {
        for (int d = -5; d <= 5; d++) {
          auto &r = (*bank)[start + (phaseId + d + 100) % 100].x;
          auto &ahead = (*bank)[start + (phaseId + d + 128) % 100].x;
          auto sq = [](double x) { return x * x; };
          double loss =
              .28 * sq(r[0] - v.norm()) + .16 * sq(ahead[0] - wish.norm()) +
              .77 * sq(.6 * r[1] + .4 * ahead[1] - turn) + .012 * d * d;
          if (adaptive) {
            // Compare acceleration across the whole stride, avoiding phase
            // wrap.
            double trend = (*bank)[start + 87].x[0] - (*bank)[start + 12].x[0];
            double request = clamp((wish.norm() - v.norm()) * .79, -2., 2.);
            loss += .49 * sq(trend - request);
            if (index >= 0 && start != index)
              loss += .42;
          }
          for (int j = 0; j < 2; j++) {
            Vec rel = feet[j].p - p;
            loss += 4 * sq(rel.x * f.x + rel.y * f.y - r[2 + j * 4]) +
                    3 * sq(feet[j].h - .90 - r[3 + j * 4]);
          }
          if (index >= 0 && start != index) {
            loss += .25;
            for (int k = 10; k < 25; k++)
              loss += .05 * sq(r[k] - pose.x[k]);
          }
          if (loss < best) {
            best = loss;
            chosen = start;
            shift = d;
          }
        }
      }
      index = chosen;
      offset = shift;
    }
    auto &r = (*bank)[index + (phaseId + offset + 100) % 100];
    for (int j = 0; j < 25; j++)
      pose.x[j] += dt * (adaptive ? 31 : 48) * (r.x[j] - pose.x[j]);
  }
};
