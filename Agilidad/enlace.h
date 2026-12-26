// Reduced bilateral activation model. These dimensionless signals control
// motion, not anatomical muscle forces or measured EMG.
struct Chain {
  double quad = 0, glute = 0, calf = 0, flexor = 0, ham = 0;
  void update(double phase, double normal, double drive, double speed, int i) {
    double q = phase - floor(phase);
    auto pulse = [&](double peak, double width) {
      double r = remainder(q - peak, 1.) / width;
      return abs(r) < 1 ? .5 + .5 * cos(JPH_PI * r) : 0.;
    };
    double strength = (i == 0 ? .987 : 1.013);
    double load = clip(normal / 2.3);
    auto activate = [&](double &state, double target) {
      target = clip(target * strength);
      state += dt * (target - state) / (target > state ? .026 : .061);
    };
    double effort = smooth(speed / 2.7);
    activate(quad, .78 * load + .30 * effort * pulse(.926, .11));
    activate(glute,
             load * (.72 + .26 * drive) + .26 * effort * pulse(.96, .13));
    activate(calf, load * (.24 + .96 * pulse(.080, .14)));
    activate(flexor, effort * pulse(.287, .235) + .16 * calf);
    activate(ham, effort * (.90 * pulse(.821, .163) + .37 * pulse(.172, .12)));
  }
};
